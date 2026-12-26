# 순환 import
https://docs.python.org/3/faq/programming.html#what-are-the-best-practices-for-using-import-in-a-module
ImportError cannot import name from partially initialized module (most likely due to a circular import). 두 모듈이 서로를 import 한다. 내 파일 이름이 표준 라이브러리나 패키지 이름(random.py, email.py)과 같아 가려지는 경우도 같은 메시지가 난다.
해결: 공통 코드를 세 번째 모듈로 빼거나, 함수 안에서 import 하거나, 파일 이름을 바꾼다.
