# await 누락과 이벤트 루프
https://docs.python.org/3/library/asyncio-task.html
RuntimeWarning coroutine was never awaited. TypeError object coroutine is not subscriptable / can't be used in await expression. RuntimeError asyncio.run() cannot be called from a running event loop.
해결: 코루틴 호출 앞에 await, 최상위에서는 asyncio.run, Jupyter에서는 바로 await.
