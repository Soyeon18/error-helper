"""웹 서버. 로컬: uv run uvicorn app:app --port 8501, 배포: Vercel."""
import hmac
import os
import time
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from langchain_core.tracers.langchain import wait_for_all_tracers
from langsmith.run_trees import get_cached_client
from pydantic import BaseModel

from helper.graph import run
from helper.llm import LLMError
from helper.retriever import Retriever, load_corpus
from helper.ui import EXAMPLES, source_info

ROOT = Path(__file__).parent
MAX_REQUEST_CHARS = 20000
WRONG_PASSWORD_DELAY = 1.0  # 비밀번호 대입을 느리게 만든다

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


class SolveRequest(BaseModel):
    log: str
    password: str = ""


@lru_cache(maxsize=1)
def retriever() -> Retriever:
    return Retriever(load_corpus(str(ROOT / "data" / "corpus.jsonl")))


def check_password(given: str) -> None:
    expected = os.environ.get("APP_PASSWORD", "")
    if not expected:  # 설정이 없으면 열어두지 않고 닫는다
        raise HTTPException(503, "서버에 APP_PASSWORD 가 설정되지 않았어요")
    if not hmac.compare_digest(given.encode(), expected.encode()):
        time.sleep(WRONG_PASSWORD_DELAY)
        raise HTTPException(401, "비밀번호가 맞지 않아요")


def flush_traces() -> None:
    # 서버리스는 응답 뒤에 멈출 수 있어, 트레이스를 먼저 보낸다
    wait_for_all_tracers()
    get_cached_client().flush()


@app.get("/")
def index():
    return FileResponse(ROOT / "web" / "index.html")


@app.get("/api/examples")
def examples():
    return [{"label": label, "log": log} for label, log in EXAMPLES]


@app.post("/api/solve")
def solve(req: SolveRequest):
    check_password(req.password)
    if len(req.log) > MAX_REQUEST_CHARS:
        raise HTTPException(413, f"로그는 {MAX_REQUEST_CHARS}자까지 보낼 수 있어요")
    try:
        result = run(req.log, retriever())
    except LLMError as e:
        raise HTTPException(502, str(e))
    finally:
        flush_traces()
    answer = result.answer
    return {
        "message": result.message,
        "error_type": result.analysis.error_type.split(".")[-1] if result.analysis else None,
        "cause": answer.cause if answer else None,
        "solution": answer.solution if answer else None,
        "sources": [source_info(d) for d in result.docs if answer and d.id in answer.source_ids],
        "grounded": result.grounded,
        "steps": result.steps,
        "seconds": round(result.seconds, 1),
    }
