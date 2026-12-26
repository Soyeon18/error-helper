import streamlit as st

from helper.graph import run
from helper.llm import LLMError
from helper.retriever import Retriever, load_corpus
from helper.ui import source_line

STEP_NAMES = {"analyze": "분석", "search": "검색", "write": "작성", "verify": "검증"}


@st.cache_resource
def retriever() -> Retriever:
    return Retriever(load_corpus())


st.title("Python · LangGraph 에러 해결 도우미")
log = st.text_area("에러 로그", height=220, placeholder="Traceback (most recent call last): ...")

if st.button("해결하기", type="primary"):
    try:
        with st.spinner("에이전트가 살펴보는 중..."):
            result = run(log, retriever())
    except LLMError as e:
        st.error(str(e))
        st.stop()

    if result.message:
        st.warning(result.message)
    if result.answer:
        st.subheader("원인")
        st.markdown(result.answer.cause)
        st.subheader("해결책")
        st.markdown(result.answer.solution)
        sources = [d for d in result.docs if d.id in result.answer.source_ids]
        if sources:
            st.subheader("출처")
            for d in sources:
                st.markdown(source_line(d))
    if result.steps:
        path = " → ".join(STEP_NAMES[s] for s in result.steps)
        st.caption(f"거친 단계: {path} · 걸린 시간: {result.seconds:.1f}초")
