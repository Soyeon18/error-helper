from streamlit.testing.v1 import AppTest

from helper import llm


def submit(log):
    at = AppTest.from_file("../app.py", default_timeout=30).run()
    at.text_area[0].input(log)
    return at.button[0].click().run()


def test_blank_input_shows_guidance():
    at = submit("   ")
    assert at.warning[0].value == "에러 로그를 붙여넣어 주세요"


def test_llm_error_shows_one_line(monkeypatch):
    def boom():
        raise TypeError("no credentials")

    monkeypatch.setattr(llm, "_client", boom)
    at = submit("KeyError: 'a'")
    assert "no credentials" in at.error[0].value and not at.exception
