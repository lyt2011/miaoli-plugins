from ..protocols	import BaseSaverAdapter

from langgraph.checkpoint.memory	import InMemorySaver

from typing	import Any, Self


class InMemoryAdapter(BaseSaverAdapter):
	"""基于 InMemorySaver 的内存检查点适配器"""
	
	@classmethod
	async def connect(cls, connect_to: str, **kwargs: Any) -> Self:
		"""创建内存 saver；connect_to 与 kwargs 不使用"""
		
		return cls(inner=InMemorySaver())
	
	async def close(self) -> None:
		"""内存 saver 无需释放资源"""
		
		return None
