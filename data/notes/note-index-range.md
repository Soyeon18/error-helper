# 리스트 인덱스 범위 초과
https://docs.python.org/3/library/stdtypes.html#common-sequence-operations
IndexError list index out of range. 빈 리스트, range(len(x)+1) 같은 off-by-one, 순회 중 삭제, split 결과 개수가 예상보다 적은 경우.
해결: len 확인, for item in items 로 직접 순회, 슬라이싱 사용.
