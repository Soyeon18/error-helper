import streamlit as st

from helper.graph import run
from helper.llm import LLMError
from helper.retriever import Retriever, load_corpus
from helper.ui import EXAMPLES, source_line

STEP_NAMES = {"analyze": "🔍 분석", "search": "📚 검색", "write": "✍️ 작성", "verify": "✅ 검증"}
PLACEHOLDER = "Traceback (most recent call last): ..."

st.set_page_config(page_title="에러 해결 도우미", page_icon="🩺", layout="centered")
st.markdown("""
<style>
.block-container {max-width: 860px; padding-top: 2.5rem;}
.hero {background: linear-gradient(135deg, #4f46e5, #7c3aed); border-radius: 18px;
       padding: 28px 32px; margin-bottom: 20px; color: #fff;}
.hero h1 {color: #fff; font-size: 1.9rem; margin: 0; padding: 0;}
.hero p {margin: 8px 0 16px; opacity: .9;}
.hero span {display: inline-block; background: rgba(255,255,255,.18); border-radius: 999px;
            padding: 4px 12px; margin-right: 6px; font-size: .82rem;}
textarea {font-family: ui-monospace, SFMono-Regular, Menlo, monospace !important; font-size: .85rem !important;}
</style>
<div class="hero">
  <h1>🩺 Python · LangGraph 에러 해결 도우미</h1>
  <p>에러 로그를 붙여넣으면 에이전트들이 원인과 해결책을 문서에서 찾아드려요.</p>
  <span>🔍 분석</span><span>📚 검색</span><span>✍️ 작성</span><span>✅ 검증</span>
</div>
""", unsafe_allow_html=True)


@st.cache_resource
def retriever() -> Retriever:
    return Retriever(load_corpus())


def use_example(text: str) -> None:
    st.session_state["log"] = text


log = st.text_area("에러 로그", key="log", height=200, placeholder=PLACEHOLDER)
clicked = st.button("해결하기", type="primary", use_container_width=True)

st.caption("예시를 눌러 입력창을 채워보세요")
columns = st.columns(2)
for i, (label, text) in enumerate(EXAMPLES):
    columns[i % 2].button(label, key=f"example-{i}", on_click=use_example, args=(text,),
                          use_container_width=True)

if clicked:
    try:
        with st.spinner("에이전트가 살펴보는 중..."):
            result = run(log, retriever())
    except LLMError as e:
        st.error(str(e))
        st.stop()

    st.divider()
    if result.message:
        st.warning(result.message)
    if result.answer:
        kind, check, seconds = st.columns([2, 1, 1])
        kind.metric("에러 종류", result.analysis.error_type.split(".")[-1])
        check.metric("근거 검증", "통과" if result.grounded else "부족")
        seconds.metric("걸린 시간", f"{result.seconds:.1f}초")
        with st.container(border=True):
            st.subheader("🔎 원인")
            st.markdown(result.answer.cause)
        with st.container(border=True):
            st.subheader("🛠️ 해결책")
            st.markdown(result.answer.solution)
        sources = [d for d in result.docs if d.id in result.answer.source_ids]
        if sources:
            with st.expander(f"📎 출처 {len(sources)}건", expanded=True):
                for d in sources:
                    st.markdown(source_line(d))
    if result.steps:
        st.caption("거친 단계: " + " → ".join(STEP_NAMES[s] for s in result.steps))
