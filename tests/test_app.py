import re

import pytest
from fastapi.testclient import TestClient

import app as web
from helper import llm
from helper.agents import Analysis, Answer, Verdict
from helper.retriever import Doc
from helper.ui import EXAMPLES, source_info

client = TestClient(web.app)
LOG = "KeyError: 'a'"


@pytest.fixture(autouse=True)
def password(monkeypatch):
    monkeypatch.setenv("APP_PASSWORD", "secret")
    monkeypatch.setattr(web, "WRONG_PASSWORD_DELAY", 0)


@pytest.fixture
def no_llm(monkeypatch):
    def boom():
        raise AssertionError("호출 금지")

    monkeypatch.setattr(llm, "_client", boom)


def solve(log=LOG, password="secret"):
    return client.post("/api/solve", json={"log": log, "password": password})


def test_page_and_examples_are_served():
    assert "에러 해결 도우미" in client.get("/").text
    assert len(client.get("/api/examples").json()) == len(EXAMPLES)


@pytest.mark.parametrize("wrong", ["", "nope", "비밀"])
def test_wrong_password_never_calls_llm(no_llm, wrong):
    assert solve(password=wrong).status_code == 401


def test_missing_server_password_closes_the_app(no_llm, monkeypatch):
    monkeypatch.delenv("APP_PASSWORD")
    assert solve(password="").status_code == 503


def test_too_long_log_is_rejected(no_llm):
    assert solve(log="x" * 20001).status_code == 413


def test_blank_log_returns_guidance(no_llm):
    assert solve(log="  ").json()["message"] == "에러 로그를 붙여넣어 주세요"


def test_solve_returns_answer_as_json(monkeypatch):
    def fake(system, user, schema):
        if schema is Analysis:
            return Analysis(error_type="builtins.KeyError", key_message="a", search_query="KeyError")
        if schema is Answer:
            return Answer(cause="원인", solution="해결", source_ids=["KeyError"])
        return Verdict(grounded=True, feedback="", better_query="")

    real_run = web.run
    monkeypatch.setattr(web, "run", lambda log, retriever: real_run(log, retriever, llm=fake))
    body = solve().json()
    assert body["cause"] == "원인" and body["error_type"] == "KeyError" and body["grounded"]
    assert body["sources"][0]["title"] == "KeyError" and body["steps"][0] == "analyze"


def test_llm_error_is_one_line(monkeypatch):
    def boom():
        raise TypeError("no credentials\nmore")

    monkeypatch.setattr(llm, "_client", boom)
    res = solve()
    assert res.status_code == 502 and "\n" not in res.json()["detail"]


def test_note_source_is_marked_as_own_note():
    assert source_info(Doc("note-key-error", "KeyError", "t", "u"))["is_note"]
    assert not source_info(Doc("KeyError", "KeyError", "t", "u"))["is_note"]


def test_example_labels_show_exception_name_and_korean():
    for label, log in EXAMPLES:
        name = log.splitlines()[-1].split(":")[0].split(".")[-1]
        assert name in label and re.search("[가-힣]", label)
