from types import SimpleNamespace

import pytest

from helper import llm
from helper.agents import Analysis, Answer, analyze, write
from helper.retriever import Doc

ANALYSIS = Analysis(error_type="KeyError", key_message="'a'", search_query="KeyError")


def test_analyze_keeps_tail_of_long_log():
    seen = {}

    def fake(system, user, schema):
        seen["user"] = user
        return ANALYSIS

    analyze("x" * 50000 + "\nKeyError: 'a'", llm=fake)
    assert "KeyError: 'a'" in seen["user"] and len(seen["user"]) < 5000


def test_write_drops_unknown_sources():
    fake = lambda *a: Answer(cause="c", solution="s", source_ids=["KeyError", "made-up"])
    docs = [Doc("KeyError", "KeyError", "t", "u")]
    assert write("log", ANALYSIS, docs, llm=fake).source_ids == ["KeyError"]


def fake_client(parse):
    return SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(parse=parse)))


@pytest.mark.parametrize("response", [
    SimpleNamespace(stop_reason="refusal", parsed_output=None, usage=None),
    SimpleNamespace(stop_reason="max_tokens", parsed_output=None, usage=None),
])
def test_call_raises_llm_error_on_unusable_response(monkeypatch, response):
    monkeypatch.setattr(llm, "_client", lambda: fake_client(lambda **kw: response))
    with pytest.raises(llm.LLMError):
        llm.call("s", "u", Analysis)


def test_call_wraps_api_failure(monkeypatch):
    def boom(**kw):
        raise TypeError("Could not resolve authentication method")

    monkeypatch.setattr(llm, "_client", lambda: fake_client(boom))
    with pytest.raises(llm.LLMError, match="API 키"):
        llm.call("s", "u", Analysis)


@pytest.mark.parametrize("error, expected", [
    (TypeError("Could not resolve authentication method"), "API 키"),
    (ValueError("1 validation error for Analysis\n  Invalid JSON\n    url"), "1 validation error"),
])
def test_call_error_message_is_one_readable_line(monkeypatch, error, expected):
    def boom(**kw):
        raise error

    monkeypatch.setattr(llm, "_client", lambda: fake_client(boom))
    with pytest.raises(llm.LLMError) as e:
        llm.call("s", "u", Analysis)
    assert expected in str(e.value) and "\n" not in str(e.value)
