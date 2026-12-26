"""모든 Claude 호출이 지나는 곳. 여기서 LangSmith 트레이스를 남긴다."""
from functools import lru_cache
from typing import TypeVar

import anthropic
from dotenv import load_dotenv
from langsmith import get_current_run_tree, traceable
from pydantic import BaseModel

load_dotenv()

MODEL = "claude-opus-5-6"
T = TypeVar("T", bound=BaseModel)


class LLMError(Exception):
    pass


@lru_cache(maxsize=1)
def _client() -> anthropic.Anthropic:
    return anthropic.Anthropic()


@traceable(run_type="llm", metadata={"ls_provider": "anthropic", "ls_model_name": MODEL})
def call(system: str, user: str, schema: type[T]) -> T:
    try:
        response = _client().beta.messages.parse(
            model=MODEL,
            max_tokens=4000,
            output_config={"effort": "low"},
            output_format=schema,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            system=system,
            messages=[{"role": "user", "content": user}],
        )
    except Exception as e:  # 키 없음(TypeError), API 오류, 파싱 실패를 한 종류로 묶는다
        raise LLMError(_one_line(e)) from e
    _record_usage(response.usage)
    if response.stop_reason == "refusal":
        raise LLMError("Claude가 이 요청에 답하기를 거절했어요")
    if response.stop_reason != "end_turn" or response.parsed_output is None:
        raise LLMError(f"응답을 읽지 못했어요 (stop_reason={response.stop_reason})")
    return response.parsed_output


def _one_line(error: Exception) -> str:
    text = str(error)
    if "authentication method" in text:
        return "API 키가 없어요. .env 에 ANTHROPIC_API_KEY 를 넣거나 `ant auth login` 을 실행해 주세요"
    return f"Claude 호출 실패: {(text.splitlines() or [type(error).__name__])[0]}"


def _record_usage(usage) -> None:
    run = get_current_run_tree()
    if run is None or usage is None:
        return
    run.set(usage_metadata={
        "input_tokens": usage.input_tokens,
        "output_tokens": usage.output_tokens,
        "total_tokens": usage.input_tokens + usage.output_tokens,
    })
