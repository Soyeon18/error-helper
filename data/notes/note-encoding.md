# 인코딩 오류
https://docs.python.org/3/howto/unicode.html
UnicodeDecodeError codec can't decode byte invalid start byte. UnicodeEncodeError. 파일 인코딩과 읽는 인코딩이 다르다. 윈도우 기본 cp949와 utf-8 혼용, 한글 CSV(cp949, euc-kr), 바이너리 파일을 텍스트로 연 경우.
해결: open(path, encoding='utf-8') 또는 'cp949', BOM은 'utf-8-sig', 바이너리는 'rb'.
