from helper.retriever import Doc


def source_line(doc: Doc) -> str:
    if doc.id.startswith("note-"):
        return f"- {doc.title}: 직접 정리한 해결 노트 ([관련 공식 문서]({doc.url}))"
    return f"- [{doc.title}]({doc.url})"


def _trace(body: str, error: str) -> str:
    return f'Traceback (most recent call last):\n  File "main.py", line 12, in <module>\n    {body}\n{error}'


# (버튼 이름, 입력창에 채울 로그)
EXAMPLES = [
    ("📦 **ModuleNotFoundError**  \n모듈을 찾을 수 없음", _trace("import requests", "ModuleNotFoundError: No module named 'requests'")),
    ("🔑 **KeyError**  \n없는 키에 접근", _trace('name = payload["user"]["nickname"]', "KeyError: 'nickname'")),
    ("🫥 **TypeError**  \nNone 값을 참조 (널 포인터)", _trace('first = find_user(3)["name"]', "TypeError: 'NoneType' object is not subscriptable")),
    ("🔤 **UnicodeDecodeError**  \n한글 파일 인코딩 오류", _trace("rows = open('sales.csv').read()",
                             "UnicodeDecodeError: 'utf-8' codec can't decode byte 0xc0 in position 0: invalid start byte")),
    ("🔁 **GraphRecursionError**  \n그래프 무한 루프", _trace("graph.invoke({'messages': []})",
                           "langgraph.errors.GraphRecursionError: Recursion limit of 25 reached without hitting a stop condition.")),
    ("🔀 **InvalidUpdateError**  \n상태 동시 업데이트", _trace("app.invoke({'topic': 'x'})",
                             "langgraph.errors.InvalidUpdateError: At key 'docs': Can receive only one value per step.")),
    ("↩️ **InvalidUpdateError**  \n노드 반환값 형식 오류", _trace("graph.invoke({'query': 'hi'})",
                          "langgraph.errors.InvalidUpdateError: Expected dict, got ['hi']")),
    ("💾 **ValueError**  \n체크포인터 없음", _trace("snapshot = app.get_state(config)", "ValueError: No checkpointer set")),
]
