# 에러 해결 도우미 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Python 에러 로그를 받아 원인·해결책·출처를 알려주는 LangGraph 멀티 에이전트와, 그 트레이싱·평가를 만든다.

**Architecture:** 분석 → 검색(BM25) → 작성 → 검증 순차 그래프. 검증 실패 시 검색으로 되돌아간다(최대 2번). LLM 호출은 `llm.py` 한 곳을 지나며 여기서 트레이싱한다.

**Tech Stack:** Python 3.11(uv), langgraph, anthropic, langsmith, rank-bm25, streamlit, python-dotenv, pytest

**Spec:** `docs/superpowers/specs/2026-12-26-error-helper-design.md`

## Global Constraints

- 모델 ID `claude-opus-5-6`, `output_config={"effort": "low"}`, `thinking`/`temperature`는 보내지 않는다
- `client.beta.messages.parse(..., output_format=<pydantic>, betas=["server-side-fallback-2026-07-01"], fallbacks="default")`
- 키는 `.env`(`ANTHROPIC_API_KEY`, `LANGSMITH_API_KEY`, `LANGSMITH_TRACING=true`, `LANGSMITH_PROJECT=error-helper`). `.env`는 `.gitignore`, `.env.example`만 커밋
- 단위 테스트는 네트워크를 쓰지 않는다 (가짜 LLM 함수 주입)
- 사용자에게 보이는 문구는 한국어

## Review Focus

- 빈 입력·공백만 입력: LLM 호출 없이 "에러 로그를 붙여넣어 주세요" (Task 3)
- 수만 자짜리 로그: 마지막 4,000자를 남긴다. 예외 줄은 끝에 있다 (Task 2)
- 검증이 계속 실패: 검색 2번 재시도 후 "근거 부족" 표시와 함께 답변 (Task 3)
- 검색 결과 0건: 출처를 지어내지 않고 "관련 문서를 찾지 못했어요" (Task 3)
- API 키 없음·`refusal`·파싱 실패: 화면에 원인 한 줄, 평가는 해당 사례를 실패로 기록하고 계속 (Task 4, 5)

---

### Task 1: 환경, 문서 코퍼스, 검색

**Files:** Create `pyproject.toml`, `.gitignore`, `.env.example`, `helper/__init__.py`, `helper/retriever.py`, `scripts/build_corpus.py`, `data/notes/*.md`, `data/corpus.jsonl`, `tests/test_retriever.py`

**Produces:** `Doc(id: str, title: str, text: str, url: str)`; `load_corpus(path="data/corpus.jsonl") -> list[Doc]`; `Retriever(docs).search(query: str, k: int = 3) -> list[Doc]`

- [ ] `uv` 설치(없으면), `uv init` 상당의 `pyproject.toml`(requires-python `>=3.11`)과 의존성 설치
- [ ] 테스트 작성

```python
DOCS = [Doc("KeyError", "KeyError", "raised when a mapping key is not found", "u1"),
        Doc("TypeError", "TypeError", "operation applied to inappropriate type", "u2"),
        Doc("ValueError", "ValueError", "right type but inappropriate value", "u3")]

def test_search_ranks_matching_doc_first():
    assert Retriever(DOCS).search("KeyError mapping key")[0].id == "KeyError"

def test_search_without_overlap_returns_empty():
    assert Retriever(DOCS).search("zzzz") == []
```

- [ ] `uv run pytest` → FAIL 확인
- [ ] `retriever.py` 구현: 토큰은 `[A-Za-z_]+|[가-힣]+` 소문자화, `BM25Okapi`, 겹치는 토큰이 없는 문서는 제외
- [ ] `build_corpus.py`: `https://docs.python.org/3/library/exceptions.html`을 예외별 섹션으로 나누고(id = 예외 이름), `data/notes/*.md`(id = 파일명, 첫 줄 제목, 둘째 줄 출처 URL)와 합쳐 `corpus.jsonl` 생성
- [ ] 해결 노트 10개 작성: 가상환경/`ModuleNotFoundError`, 순환 import, `KeyError`, `NoneType` 속성 접근, 인덱스 범위, 들여쓰기, 인코딩(`UnicodeDecodeError`), 상대 경로, async await 누락, pip 버전 충돌
- [ ] 스크립트 실행 → 40건 이상 확인, 테스트 PASS, 커밋

### Task 2: LLM 호출과 에이전트 3개

**Files:** Create `helper/llm.py`, `helper/agents.py`, `tests/test_agents.py`

**Consumes:** `Doc`

**Produces:**
- `llm.call(system: str, user: str, schema: type[T]) -> T`, 실패 시 `LLMError(message)`
- `Analysis(error_type: str, key_message: str, search_query: str)`
- `Answer(cause: str, solution: str, source_ids: list[str])`
- `Verdict(grounded: bool, feedback: str, better_query: str)`
- `analyze(log, llm=call) -> Analysis`; `write(log, analysis, docs, llm=call) -> Answer`; `verify(answer, docs, llm=call) -> Verdict`

- [ ] 테스트 작성

```python
def test_analyze_keeps_tail_of_long_log():
    seen = {}
    def fake(system, user, schema):
        seen["user"] = user
        return Analysis(error_type="KeyError", key_message="'a'", search_query="KeyError")
    analyze("x" * 50000 + "\nKeyError: 'a'", llm=fake)
    assert "KeyError: 'a'" in seen["user"] and len(seen["user"]) < 5000

def test_write_drops_unknown_sources():
    fake = lambda *a: Answer(cause="c", solution="s", source_ids=["KeyError", "made-up"])
    docs = [Doc("KeyError", "KeyError", "t", "u")]
    assert write("log", ANALYSIS, docs, llm=fake).source_ids == ["KeyError"]
```

- [ ] FAIL 확인 → 구현. `call`은 `@traceable(run_type="llm")`, `max_tokens=4000`, `stop_reason == "refusal"`·파싱 실패·API 예외·키 없음은 `LLMError`
- [ ] PASS 확인, 커밋

### Task 3: LangGraph 그래프

**Files:** Create `helper/graph.py`, `tests/test_graph.py`

**Consumes:** `Retriever`, `analyze`, `write`, `verify`

**Produces:** `run(log: str, retriever: Retriever, llm=call, use_analyzed_query: bool = True) -> Result`;
`Result(analysis: Analysis | None, answer: Answer | None, docs: list[Doc], grounded: bool, steps: list[str], seconds: float, message: str)`

노드 이름과 `steps` 값: `analyze`, `search`, `write`, `verify`. 재시도는 `verdict.better_query`로 검색하며 최대 2번(검색 총 3번). `use_analyzed_query=False`면 모든 검색에 로그 원문을 쓴다.

- [ ] 테스트 작성 (`fake_llm(grounded)`는 `schema`를 보고 `Analysis`/`Answer`/`Verdict`를 돌려주는 도우미)

```python
def test_happy_path_steps():
    r = run("KeyError: 'a'", RETRIEVER, llm=fake_llm(grounded=True))
    assert r.steps == ["analyze", "search", "write", "verify"] and r.grounded

def test_retries_search_twice_then_gives_up():
    r = run("KeyError: 'a'", RETRIEVER, llm=fake_llm(grounded=False))
    assert r.steps.count("search") == 3 and not r.grounded
    assert "근거 부족" in r.message

def test_blank_input_skips_llm():
    r = run("   ", RETRIEVER, llm=None)
    assert r.message == "에러 로그를 붙여넣어 주세요" and r.steps == []

def test_no_documents():
    r = run("KeyError", Retriever([Doc("a", "a", "zzz", "u")]), llm=fake_llm(grounded=True))
    assert r.answer is None and r.message == "관련 문서를 찾지 못했어요"
```

- [ ] FAIL 확인 → `StateGraph`와 조건부 엣지로 구현 → PASS, 커밋

### Task 4: 평가

**Files:** Create `eval/cases.jsonl`, `eval/evaluate.py`, `tests/test_eval.py`

**Consumes:** `run`, `llm.call`, `LLMError`

**Produces:** `eval/results/{raw,analyzed}.json`, `eval/results/report.md`; `summarize(rows: list[dict]) -> dict` (키: `type_accuracy`, `hit_rate`, `groundedness`, `avg_seconds`, `failures`)

- [ ] 사례 20개: `{"id","log","error_type","expected_doc_ids"}`. 실제 트레이스백 모양, 해결 노트 문장을 베끼지 않는다. 8개 이상은 예외 이름만으로 원인이 안 드러나는 사례
- [ ] 테스트 작성

```python
def test_summarize_counts_failures_as_misses():
    rows = [{"type_ok": True, "hit": True, "grounded": True, "seconds": 2.0, "error": None},
            {"type_ok": False, "hit": False, "grounded": False, "seconds": 0.0, "error": "x"}]
    s = summarize(rows)
    assert s["type_accuracy"] == 0.5 and s["hit_rate"] == 0.5
    assert s["avg_seconds"] == 2.0 and s["failures"] == 1
```

- [ ] FAIL 확인 → 구현. 지표: 에러 타입 일치, 상위 3개에 기대 문서 포함, 별도 judge 호출의 근거 충실도(`Judgement(grounded: bool)`), 평균 시간. 두 변형을 돌려 `report.md`에 비교표 작성. `--limit N` 지원. `LLMError`는 행에 기록하고 계속
- [ ] PASS 확인
- [ ] `uv run python -m eval.evaluate --limit 2`로 확인 후 전체 실행 (약 160~300회 호출, 대략 $5~10 — 실행 전에 사용자에게 알린다)
- [ ] 코드와 결과 커밋

### Task 5: 화면과 README

**Files:** Create `app.py`, `README.md`

**Consumes:** `run`, `load_corpus`, `Retriever`, `LLMError`

- [ ] `app.py`: 로그 입력란, "해결하기" 버튼, 원인·해결책·출처 링크·거친 단계·걸린 시간 표시. `LLMError`는 `st.error` 한 줄
- [ ] README: 실행 방법(`ant auth login` 또는 `ANTHROPIC_API_KEY`, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart), 그래프 그림, 지표 정의, 전후 비교표, LangSmith 트레이스 캡처 방법
- [ ] `uv run streamlit run app.py`로 에러 하나를 넣어 동작 확인, LangSmith에 트레이스 확인, `uv run pytest` 전체 PASS, 커밋
