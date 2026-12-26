import json
import re
from dataclasses import dataclass

from rank_bm25 import BM25Okapi


@dataclass(frozen=True)
class Doc:
    id: str
    title: str
    text: str
    url: str


def load_corpus(path: str = "data/corpus.jsonl") -> list[Doc]:
    with open(path, encoding="utf-8") as f:
        return [Doc(**json.loads(line)) for line in f if line.strip()]


def tokenize(text: str) -> list[str]:
    return [t.lower() for t in re.findall(r"[A-Za-z_]+|[가-힣]+", text)]


class Retriever:
    def __init__(self, docs: list[Doc]):
        self.docs = docs
        self._tokens = [tokenize(f"{d.title} {d.text}") for d in docs]
        self._bm25 = BM25Okapi(self._tokens)

    def search(self, query: str, k: int = 3) -> list[Doc]:
        terms = tokenize(query)
        scores = self._bm25.get_scores(terms)
        # BM25 점수는 흔한 단어에서 0 이하가 될 수 있어, 겹침 여부는 토큰으로 판단한다
        hits = [i for i, toks in enumerate(self._tokens) if set(terms) & set(toks)]
        return [self.docs[i] for i in sorted(hits, key=lambda i: -scores[i])[:k]]
