# ModuleNotFoundError: 패키지를 못 찾을 때
https://docs.python.org/3/tutorial/venv.html
ModuleNotFoundError No module named. 설치한 파이썬과 실행하는 파이썬(가상환경 venv)이 다르면 생긴다.
해결: `which python`, `python -m pip install 패키지명` 으로 같은 인터프리터에 설치한다. 가상환경을 activate 했는지 확인한다. import 이름과 설치 이름이 다를 수 있다(PIL은 pillow, cv2는 opencv-python, yaml은 pyyaml, sklearn은 scikit-learn).
