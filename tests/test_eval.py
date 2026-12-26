import pytest

from eval.evaluate import Judgement, evaluate_case, load_cases, report, run_variant, summarize
from helper.agents import Analysis, Answer, Verdict
from helper.llm import LLMError
from helper.retriever import Doc, Retriever, load_corpus


def test_summarize_counts_failures_as_misses():
    rows = [{"type_ok": True, "hit": True, "grounded": True, "seconds": 2.0, "error": None},
            {"type_ok": False, "hit": False, "grounded": False, "seconds": 0.0, "error": "x"}]
    s = summarize(rows)
    assert s["type_accuracy"] == 0.5 and s["hit_rate"] == 0.5
    assert s["avg_seconds"] == 2.0 and s["failures"] == 1


def failing_llm(*args):
    raise LLMError("no key")


def test_case_records_llm_error_instead_of_raising():
    case = {"id": "c1", "log": "KeyError: 'a'", "error_type": "KeyError", "expected_doc_ids": ["KeyError"]}
    row = evaluate_case(case, None, True, llm=failing_llm)
    assert row["error"] == "no key" and not row["hit"]


def test_variant_aborts_when_every_case_fails():
    case = {"id": "c1", "log": "KeyError: 'a'", "error_type": "KeyError", "expected_doc_ids": ["KeyError"]}
    with pytest.raises(SystemExit, match="no key"):
        run_variant([case], None, True, llm=failing_llm)


def test_cases_reference_existing_documents():
    cases, ids = load_cases(), {d.id for d in load_corpus()}
    assert len(cases) == 28 and len({c["id"] for c in cases}) == 28
    assert all(c["expected_doc_ids"] and set(c["expected_doc_ids"]) <= ids for c in cases)


def test_hit_is_scored_on_first_search_not_on_retries():
    retriever = Retriever([Doc("KeyError", "KeyError", "mapping key", "u"),
                           Doc("TypeError", "TypeError", "inappropriate type", "u")])

    def llm(system, user, schema):
        if schema is Analysis:
            return Analysis(error_type="KeyError", key_message="a", search_query="KeyError")
        if schema is Answer:
            return Answer(cause="c", solution="s", source_ids=[])
        if schema is Verdict:
            return Verdict(grounded=False, feedback="f", better_query="TypeError")
        return Judgement(grounded=False)

    case = {"id": "c1", "log": "KeyError: 'a'", "error_type": "KeyError", "expected_doc_ids": ["KeyError"]}
    assert evaluate_case(case, retriever, True, llm=llm)["hit"]


def test_report_shows_counts():
    s = {"type_accuracy": 0.9, "hit_rate": 0.9, "groundedness": 0.5, "avg_seconds": 1.0, "failures": 0}
    assert "90% (18/20)" in report(s, s, 20)


def test_error_type_ignores_module_path():
    def llm(system, user, schema):
        if schema is Analysis:
            return Analysis(error_type="langgraph.errors.GraphRecursionError", key_message="a", search_query="zzzz")
        raise AssertionError("검색 결과가 없으면 더 호출하지 않는다")

    case = {"id": "c", "log": "x", "error_type": "GraphRecursionError", "expected_doc_ids": ["x"]}
    retriever = Retriever([Doc("a", "a", "mapping", "u")])
    assert evaluate_case(case, retriever, True, llm=llm)["type_ok"]
