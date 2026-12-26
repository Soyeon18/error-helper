from helper.retriever import Doc


def source_line(doc: Doc) -> str:
    if doc.id.startswith("note-"):
        return f"- {doc.title}: 직접 정리한 해결 노트 ([관련 공식 문서]({doc.url}))"
    return f"- [{doc.title}]({doc.url})"
