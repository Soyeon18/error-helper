# NoneType 속성 접근
https://docs.python.org/3/library/constants.html#None
AttributeError 'NoneType' object has no attribute. TypeError 'NoneType' object is not subscriptable / not iterable. 함수가 return 없이 끝났거나, list.sort() append() shuffle 처럼 제자리에서 바꾸고 None을 돌려주는 메서드의 결과를 대입했거나, re.match 가 실패해 None이다.
해결: 반환값을 확인하고 None 검사를 한다.
