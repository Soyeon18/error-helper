# KeyError: 딕셔너리에 없는 키
https://docs.python.org/3/library/stdtypes.html#mapping-types-dict
KeyError mapping key not found dict. 키 철자, 타입(문자열 '1'과 정수 1), 대소문자, API 응답 구조를 확인한다.
해결: dict.get(key, 기본값), `if key in d`, collections.defaultdict 를 쓴다.
