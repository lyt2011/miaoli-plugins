from typing	import Any, Awaitable, Callable


# 一个 disposer 同步返回 None 或返回可 await 的协程
Disposer = Callable[[], Awaitable[Any] | None]
