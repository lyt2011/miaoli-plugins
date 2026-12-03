from langgraph.checkpoint.memory	import InMemorySaver

from .base_adapter	import BaseSaverAdapter

from typing	import Self


class InMemoryAdapter(BaseSaverAdapter):
	
	@classmethod
	async def connect(cls, connect_to: str, **kwargs) -> Self:
		return cls(inner=InMemorySaver())
	
	async def close(self) -> None: ...
