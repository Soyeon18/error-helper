from helper.retriever import Doc, Retriever

DOCS = [Doc("KeyError", "KeyError", "raised when a mapping key is not found", "u1"),
        Doc("TypeError", "TypeError", "operation applied to inappropriate type", "u2"),
        Doc("ValueError", "ValueError", "right type but inappropriate value", "u3")]


def test_search_ranks_matching_doc_first():
    assert Retriever(DOCS).search("KeyError mapping key")[0].id == "KeyError"


def test_search_without_overlap_returns_empty():
    assert Retriever(DOCS).search("zzzz") == []
