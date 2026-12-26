"""파이썬 공식 예외 문서와 data/notes 를 data/corpus.jsonl 로 합친다."""
import json
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

URL = "https://docs.python.org/3/library/exceptions.html"


class ExceptionSections(HTMLParser):
    """<dl class="py exception"> 하나를 문서 하나로 모은다."""

    def __init__(self):
        super().__init__()
        self.sections = {}
        self._stack = []  # dl 중첩: 예외 이름 또는 None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "dl":
            self._stack.append("" if "exception" in (attrs.get("class") or "") else None)
        elif tag == "dt" and self._stack and self._stack[-1] == "" and attrs.get("id"):
            self._stack[-1] = attrs["id"]
            self.sections[attrs["id"]] = []

    def handle_endtag(self, tag):
        if tag == "dl" and self._stack:
            self._stack.pop()

    def handle_data(self, data):
        name = next((n for n in reversed(self._stack) if n), None)
        if name:
            self.sections[name].append(data)


def official_docs():
    parser = ExceptionSections()
    with urllib.request.urlopen(URL, timeout=30) as res:
        parser.feed(res.read().decode("utf-8"))
    for name, parts in parser.sections.items():
        text = " ".join("".join(parts).replace("¶", "").split())
        yield {"id": name, "title": name, "text": text, "url": f"{URL}#{name}"}


def notes():
    for path in sorted(Path("data/notes").glob("*.md")):
        title, url, body = path.read_text(encoding="utf-8").split("\n", 2)
        yield {"id": path.stem, "title": title.lstrip("# "), "text": body.strip(), "url": url}


if __name__ == "__main__":
    docs = [*official_docs(), *notes()]
    with open("data/corpus.jsonl", "w", encoding="utf-8") as f:
        f.writelines(json.dumps(d, ensure_ascii=False) + "\n" for d in docs)
    print(f"{len(docs)} docs")
