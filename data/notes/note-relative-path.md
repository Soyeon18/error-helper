# 상대 경로로 파일을 못 찾음
https://docs.python.org/3/library/pathlib.html
FileNotFoundError No such file or directory. 상대 경로는 스크립트 위치가 아니라 현재 작업 디렉터리(cwd) 기준이다.
해결: Path(__file__).parent / 'data.csv' 로 만든다. 상위 폴더가 없으면 mkdir(parents=True, exist_ok=True).
