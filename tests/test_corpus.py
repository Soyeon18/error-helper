from helper.retriever import Retriever, load_corpus
from scripts.build_corpus import LANGGRAPH_PAGES, clean_markdown


def test_clean_markdown_drops_site_header_and_link_syntax():
    raw = ('---\nagent:\n  instructions: x\n---\n> ## Documentation Index\n\n# NAME\n\n'
           'Your [`StateGraph`](https://e.com/s) failed.\n\n```python theme={"a":{"b":"c"}}\nx = 1\n```\n')
    assert clean_markdown(raw) == "Your `StateGraph` failed. ```python x = 1 ```"


def test_corpus_has_every_langgraph_error_page():
    ids = {d.id for d in load_corpus()}
    assert {f"langgraph-{name}" for name in LANGGRAPH_PAGES} <= ids


def test_recursion_log_finds_langgraph_doc():
    hits = Retriever(load_corpus()).search("GraphRecursionError recursion limit StateGraph")
    assert "langgraph-GRAPH_RECURSION_LIMIT" in [d.id for d in hits]
