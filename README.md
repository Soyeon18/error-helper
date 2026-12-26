# Python · LangGraph 에러 해결 도우미

에러 로그를 붙여넣으면 원인, 해결책, 출처를 알려주는 LangGraph 멀티 에이전트입니다.

**배포 주소:** https://error-helper.vercel.app (실행하려면 비밀번호가 필요합니다)

```mermaid
flowchart LR
  A[분석] --> B[검색] --> C[작성] --> D{검증}
  D -- 근거 부족, 최대 2번 --> B
  D -- 통과 --> E[답변]
  B -- 검색 0건 --> E
```

## 실행

[uv](https://docs.astral.sh/uv/)가 필요합니다.

```bash
uv sync
cp .env.example .env        # LANGSMITH_API_KEY 입력
ant auth login              # 또는 .env 에 ANTHROPIC_API_KEY 입력
# .env 의 APP_PASSWORD 에 원하는 비밀번호 입력
uv run uvicorn app:app --port 8501
```

`ant` CLI 설치: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart

## 배포 (Vercel)

`app.py`의 FastAPI 앱이 그대로 배포됩니다. 환경 변수 `ANTHROPIC_API_KEY`, `APP_PASSWORD`, `LANGSMITH_*`를 등록한 뒤 `npx vercel deploy --prod`를 실행합니다.
`APP_PASSWORD`가 없으면 실행이 막힙니다. 배포 서버에서는 `ant auth login`을 쓸 수 없어 API 키가 필요합니다.

## 평가

```bash
uv run python -m eval.evaluate --limit 2   # 빠른 확인
uv run python -m eval.evaluate             # 전체 28개, 결과는 eval/results/report.md
```

| 지표 | 정의 |
|---|---|
| 원인 분류 정확도 | 분석 에이전트의 에러 종류가 정답과 일치한 비율 |
| 첫 검색 적중률 | 첫 검색 상위 3개에 기대 문서가 있는 비율 |
| 근거 충실도 | 별도 채점 호출이 답변을 문서에 근거한다고 판정한 비율 |
| 평균 응답 시간 | 성공한 사례의 그래프 실행 시간 (4개 동시 실행) |

개선 비교는 **로그 원문으로 검색**(전, 재시도 없음)과 **분석 에이전트가 만든 검색어로 검색**(후, 검증 실패 시 재검색)입니다.
### 결과 (사례 28개, 2026-12-26)

| 지표 | 개선 전: 로그 원문 검색 | 개선 후: 분석 에이전트 검색어 |
|---|---|---|
| 원인 분류 정확도 | 100% (28/28) | 100% (28/28) |
| 첫 검색 적중률 (상위 3개) | 93% (26/28) | 96% (27/28) |
| 근거 충실도 | 93% (26/28) | 96% (27/28) |
| 평균 응답 시간 | 10.6초 | 11.7초 |
| 실패 건수 | 0 | 0 |

- 차이는 지표마다 **1건**이라 개선됐다고 단정하기 어렵습니다. 에러 로그에 예외 이름이 있어 원문 검색만으로도 대부분 맞힙니다.
- `int()` 변환 `ValueError` 사례(c19)는 첫 검색이 둘 다 빗나갔지만, "후" 방식은 검증 뒤 재검색해 근거 있는 답을 냈습니다.
- `thread_id` 누락 사례(c28)는 문서에 내용이 없어 재검색 2번 뒤에도 "근거 부족"으로 표시됩니다.
- 평균 응답 시간은 "후" 방식이 1.1초 깁니다(재검색 비용 포함).

검색 문서는 파이썬 공식 예외 문서, LangGraph 공식 에러 문서 6개, 직접 쓴 해결 노트 10개입니다.
평가 사례 28개(Python 20, LangGraph 8)와 해결 노트는 직접 작성한 것이라, 실제 사용자 로그에 대한 성능을 대표하지는 않습니다.

## 트레이스 캡처

1. `.env`에 `LANGSMITH_TRACING=true`와 키를 넣고 앱에서 에러를 하나 실행합니다.
   계정 지역이 US가 아니면 `LANGSMITH_ENDPOINT`도 지정합니다(`.env.example` 참고). 지정하지 않으면 403이 납니다.
2. https://smith.langchain.com (또는 가입한 지역 주소) 의 `error-helper` 프로젝트를 엽니다.
3. `LangGraph` 실행을 열면 노드별 입출력과 시간, 그 아래 Claude 호출의 토큰 사용량이 보입니다. 이 화면을 캡처합니다.

## 테스트

```bash
uv run pytest
```

## 문서 다시 만들기

```bash
uv run python scripts/build_corpus.py
```
