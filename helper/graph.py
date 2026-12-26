"""분석 → 검색 → 작성 → 검증. 근거가 부족하면 검색으로 돌아간다."""
import operator
import time
from dataclasses import dataclass
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph

from helper.agents import Analysis, Answer, Verdict, analyze, tail, verify, write
from helper.llm import call
from helper.retriever import Doc, Retriever

MAX_RETRIES = 2


@dataclass
class Result:
    analysis: Analysis | None
    answer: Answer | None
    docs: list[Doc]
    grounded: bool
    steps: list[str]
    seconds: float
    message: str


class State(TypedDict, total=False):
    log: str
    analysis: Analysis
    docs: list[Doc]
    answer: Answer
    verdict: Verdict
    steps: Annotated[list[str], operator.add]


def build(retriever: Retriever, llm, use_analyzed_query: bool):
    def analyze_node(s: State):
        return {"analysis": analyze(s["log"], llm=llm), "steps": ["analyze"]}

    def search_node(s: State):
        if not use_analyzed_query:
            query = tail(s["log"])
        elif "verdict" in s:
            query = s["verdict"].better_query
        else:
            query = s["analysis"].search_query
        # 재검색 결과가 없으면 이전 문서를 유지한다
        return {"docs": retriever.search(query) or s.get("docs", []), "steps": ["search"]}

    def write_node(s: State):
        return {"answer": write(s["log"], s["analysis"], s["docs"], llm=llm), "steps": ["write"]}

    def verify_node(s: State):
        return {"verdict": verify(s["answer"], s["docs"], llm=llm), "steps": ["verify"]}

    def after_search(s: State):
        return "write" if s["docs"] else END

    def after_verify(s: State):
        # 로그 원문 검색은 재시도해도 같은 결과라 바로 끝낸다
        if not use_analyzed_query or s["verdict"].grounded or s["steps"].count("search") > MAX_RETRIES:
            return END
        return "search"

    g = StateGraph(State)
    g.add_node("analyze", analyze_node)
    g.add_node("search", search_node)
    g.add_node("write", write_node)
    g.add_node("verify", verify_node)
    g.add_edge(START, "analyze")
    g.add_edge("analyze", "search")
    g.add_conditional_edges("search", after_search, ["write", END])
    g.add_edge("write", "verify")
    g.add_conditional_edges("verify", after_verify, ["search", END])
    return g.compile()


def run(log: str, retriever: Retriever, llm=call, use_analyzed_query: bool = True) -> Result:
    if not log.strip():
        return Result(None, None, [], False, [], 0.0, "에러 로그를 붙여넣어 주세요")
    start = time.perf_counter()
    s = build(retriever, llm, use_analyzed_query).invoke({"log": log, "steps": []})
    seconds = time.perf_counter() - start
    grounded = "verdict" in s and s["verdict"].grounded
    answer = s.get("answer")
    if answer is None:
        message = "관련 문서를 찾지 못했어요"
    elif not grounded:
        message = "근거 부족: 문서로 충분히 확인하지 못한 답변이에요"
    else:
        message = ""
    return Result(s["analysis"], answer, s["docs"], grounded, s["steps"], seconds, message)
