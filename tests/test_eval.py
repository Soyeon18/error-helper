import pytest

from eval.evaluate import evaluate_case, load_cases, run_variant, summarize
from helper.llm import LLMError
from helper.retriever import load_corpus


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
    assert len(cases) == 20 and len({c["id"] for c in cases}) == 20
    assert all(c["expected_doc_ids"] and set(c["expected_doc_ids"]) <= ids for c in cases)
