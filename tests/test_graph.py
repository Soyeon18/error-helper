from helper.agents import Analysis, Answer, Verdict
from helper.graph import run
from helper.retriever import Doc, Retriever

RETRIEVER = Retriever([Doc("KeyError", "KeyError", "mapping key not found", "u1"),
                       Doc("TypeError", "TypeError", "inappropriate type", "u2")])


def fake_llm(grounded, queries=None):
    def llm(system, user, schema):
        if schema is Analysis:
            return Analysis(error_type="KeyError", key_message="'a'", search_query="KeyError")
        if schema is Answer:
            return Answer(cause="c", solution="s", source_ids=["KeyError"])
        return Verdict(grounded=grounded, feedback="f", better_query="TypeError")
    return llm


def test_happy_path_steps():
    r = run("KeyError: 'a'", RETRIEVER, llm=fake_llm(grounded=True))
    assert r.steps == ["analyze", "search", "write", "verify"] and r.grounded
    assert r.message == "" and r.answer.source_ids == ["KeyError"]


def test_retries_search_twice_then_gives_up():
    r = run("KeyError: 'a'", RETRIEVER, llm=fake_llm(grounded=False))
    assert r.steps.count("search") == 3 and not r.grounded
    assert "근거 부족" in r.message


def test_retry_uses_better_query():
    r = run("KeyError: 'a'", RETRIEVER, llm=fake_llm(grounded=False))
    assert [d.id for d in r.docs] == ["TypeError"]


def test_raw_variant_searches_with_log():
    r = run("TypeError: inappropriate type", RETRIEVER, llm=fake_llm(grounded=False),
            use_analyzed_query=False)
    assert [d.id for d in r.docs] == ["TypeError"]


def test_blank_input_skips_llm():
    r = run("   ", RETRIEVER, llm=None)
    assert r.message == "에러 로그를 붙여넣어 주세요" and r.steps == []


def test_no_documents():
    r = run("KeyError", Retriever([Doc("a", "a", "zzz", "u")]), llm=fake_llm(grounded=True))
    assert r.answer is None and r.message == "관련 문서를 찾지 못했어요"


def test_empty_retry_search_keeps_previous_docs():
    base = fake_llm(grounded=False)

    def llm(system, user, schema):
        out = base(system, user, schema)
        return out.model_copy(update={"better_query": "zzzz"}) if schema is Verdict else out

    r = run("KeyError: 'a'", RETRIEVER, llm=llm)
    assert r.answer is not None and [d.id for d in r.docs] == ["KeyError"]
    assert "근거 부족" in r.message


def test_raw_variant_does_not_retry_same_query():
    r = run("TypeError: inappropriate type", RETRIEVER, llm=fake_llm(grounded=False),
            use_analyzed_query=False)
    assert r.steps.count("search") == 1
