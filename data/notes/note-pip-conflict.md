# pip 버전 충돌
https://docs.python.org/3/tutorial/venv.html#managing-packages-with-pip
ImportError cannot import name from 설치된 패키지(site-packages), AttributeError module has no attribute. pip dependency resolver ResolutionImpossible. 라이브러리 버전이 바뀌어 API가 사라졌거나 의존성끼리 맞지 않는다.
해결: `pip show`, `pip check` 로 버전을 확인하고 버전을 고정(==)하거나 새 가상환경에 다시 설치한다.
