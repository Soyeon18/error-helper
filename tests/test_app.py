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
    assert "no credentials" in at.error[0].value and "\n" not in at.error[0].value and not at.exception


def test_note_source_is_labelled_as_own_note():
    from helper.retriever import Doc
    from helper.ui import source_line

    assert "직접 정리한 해결 노트" in source_line(Doc("note-key-error", "KeyError", "t", "u"))
    assert source_line(Doc("KeyError", "KeyError", "t", "u")) == "- [KeyError](u)"


def test_clicking_example_fills_log_without_calling_llm(monkeypatch):
    from helper.ui import EXAMPLES

    monkeypatch.setattr(llm, "_client", lambda: (_ for _ in ()).throw(AssertionError("호출 금지")))
    at = AppTest.from_file("../app.py", default_timeout=30).run()
    at.button(key="example-0").click().run()
    assert at.text_area[0].value == EXAMPLES[0][1]
    assert not at.error and not at.exception


def test_example_labels_show_exception_name_and_korean():
    import re

    from helper.ui import EXAMPLES

    for label, log in EXAMPLES:
        name = log.splitlines()[-1].split(":")[0].split(".")[-1]
        assert name in label and re.search("[가-힣]", label)
