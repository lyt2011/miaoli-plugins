from ..protocols	import BaseSaverAdapter

from langgraph.checkpoint.sqlite.aio	import AsyncSqliteSaver

from typing	import Any, Self

import aiosqlite


class SQLiteAdapter(BaseSaverAdapter):
	"""基于 AsyncSqliteSaver 的 SQLite 检查点适配器"""
	
	def __init__(self, inner: AsyncSqliteSaver, conn: aiosqlite.Connection | None = None) -> None:
		"""保存内层 saver 与 aiosqlite 连接；未传 conn 时沿用 inner.conn"""
		
		super().__init__(inner=inner)
		self._conn = conn if conn is not None else getattr(inner, "conn", None)
	
	@classmethod
	async def connect(cls, connect_to: str, **kwargs: Any) -> Self:
		"""
		打开 SQLite 数据库并执行建表 返回适配器实例
		connect_to 是数据库文件路径；kwargs 目前不支持，会被忽略
		"""
		
		connection = await aiosqlite.connect(connect_to)
		try:
			checkpointer = AsyncSqliteSaver(conn=connection)
			await checkpointer.setup()
		except BaseException:
			await connection.close()
			raise
		
		return cls(inner=checkpointer, conn=connection)
	
	async def close(self) -> None:
		"""关闭底层连接；with_allowlist 克隆不拥有资源，close 无效果"""
		
		if not self._owns_resource:
			return
		if self._conn is not None:
			await self._conn.close()
