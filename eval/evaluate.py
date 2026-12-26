"""에러 사례를 두 가지 검색 방식으로 돌려 지표를 비교한다.

    uv run python -m eval.evaluate [--limit N]
"""
import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from pydantic import BaseModel

from helper.agents import format_docs, tail
from helper.graph import run
from helper.llm import LLMError, call
from helper.retriever import Retriever, load_corpus

CASES = Path("eval/cases.jsonl")
RESULTS = Path("eval/results")


class Judgement(BaseModel):
    grounded: bool


def load_cases() -> list[dict]:
    return [json.loads(line) for line in CASES.read_text(encoding="utf-8").splitlines() if line]


def judge(log, result, llm) -> bool:
    system = ("당신은 채점자입니다. 답변의 원인이 이 로그에 맞고, 원인과 해결책의 핵심 주장이 "
              "주어진 문서에 근거할 때만 grounded=true로 답하세요.")
    user = (f"<log>\n{tail(log)}\n</log>\n\n{format_docs(result.docs)}\n\n"
            f"원인: {result.answer.cause}\n해결책: {result.answer.solution}")
    return llm(system, user, Judgement).grounded


def first_search(log, result, retriever, use_analyzed_query):
    return retriever.search(result.analysis.search_query if use_analyzed_query else tail(log))


def evaluate_case(case: dict, retriever, use_analyzed_query: bool, llm=call) -> dict:
    row = {"id": case["id"], "type_ok": False, "hit": False, "grounded": False,
           "seconds": 0.0, "error": None}
    try:
        result = run(case["log"], retriever, llm=llm, use_analyzed_query=use_analyzed_query)
        row.update(
            type_ok=result.analysis.error_type.strip().split(".")[-1] == case["error_type"],
            # 재검색을 뺀 첫 검색만 채점해야 검색어 방식끼리 비교된다
            hit=bool({d.id for d in first_search(case["log"], result, retriever, use_analyzed_query)}
                     & set(case["expected_doc_ids"])),
            seconds=result.seconds,
            retries=max(result.steps.count("search") - 1, 0),
            doc_ids=[d.id for d in result.docs],
        )
        if result.answer:
            row["grounded"] = judge(case["log"], result, llm)
    except LLMError as e:
        row["error"] = str(e)
    return row


def run_variant(cases, retriever, use_analyzed_query: bool, llm=call) -> list[dict]:
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(lambda c: evaluate_case(c, retriever, use_analyzed_query, llm), cases))
    if all(r["error"] for r in rows):
        raise SystemExit(f"모든 사례가 실패해서 결과를 저장하지 않았어요: {rows[0]['error']}")
    return rows


def summarize(rows: list[dict]) -> dict:
    n = len(rows)
    ok = [r for r in rows if not r["error"]]
    return {
        "type_accuracy": sum(r["type_ok"] for r in rows) / n,
        "hit_rate": sum(r["hit"] for r in rows) / n,
        "groundedness": sum(r["grounded"] for r in rows) / n,
        "avg_seconds": sum(r["seconds"] for r in ok) / len(ok) if ok else 0.0,
        "failures": n - len(ok),
    }


def report(raw: dict, analyzed: dict, n: int) -> str:
    def row(label, key, fmt):
        return f"| {label} | {fmt.format(raw[key])} | {fmt.format(analyzed[key])} |"

    def rate(label, key):
        cells = [f"{s[key]:.0%} ({round(s[key] * n)}/{n})" for s in (raw, analyzed)]
        return f"| {label} | {cells[0]} | {cells[1]} |"

    return "\n".join([
        f"# 평가 결과 (사례 {n}개)", "",
        "| 지표 | 개선 전: 로그 원문 검색 | 개선 후: 분석 에이전트 검색어 |",
        "|---|---|---|",
        rate("원인 분류 정확도", "type_accuracy"),
        rate("첫 검색 적중률 (상위 3개)", "hit_rate"),
        rate("근거 충실도", "groundedness"),
        row("평균 응답 시간", "avg_seconds", "{:.1f}초"),
        row("실패 건수", "failures", "{}"), "",
        "원인 분류는 두 방식이 같은 분석 에이전트를 쓰므로 차이는 호출 편차예요.",
        "개선 전 방식은 같은 검색이 반복되므로 재시도하지 않아, 시간 차이에는 재시도 비용도 들어 있어요.", "",
    ])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int)
    cases = load_cases()[: parser.parse_args().limit]
    retriever = Retriever(load_corpus())
    RESULTS.mkdir(exist_ok=True)
    summaries = {}
    for name, analyzed in (("raw", False), ("analyzed", True)):
        rows = run_variant(cases, retriever, analyzed)
        summaries[name] = summarize(rows)
        (RESULTS / f"{name}.json").write_text(
            json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    text = report(summaries["raw"], summaries["analyzed"], len(cases))
    (RESULTS / "report.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
