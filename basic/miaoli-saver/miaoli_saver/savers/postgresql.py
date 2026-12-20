from ..protocols	import BaseSaverAdapter

from langgraph.checkpoint.base			import BaseCheckpointSaver
from langgraph.checkpoint.postgres.aio	import AsyncPostgresSaver

from psycopg.rows	import DictRow, RowMaker, dict_row

from psycopg_pool	import AsyncConnectionPool

from typing	import Any, Self


class PostgresqlAdapter(BaseSaverAdapter):
	"""基于 AsyncPostgresSaver 的 PostgreSQL 检查点适配器"""
	
	def __init__(self, inner: BaseCheckpointSaver, pool: AsyncConnectionPool) -> None:
		"""保存内层 saver 与连接池"""
		
		super().__init__(inner=inner)
		self._pool = pool
	
	@classmethod
	async def connect(cls, connect_to: str, **kwargs: Any) -> Self:
		"""
		创建连接池并建表 返回适配器实例
		connect_to 是 psycopg conninfo；支持 autocommit / max_size / min_size / row_factory，
		其余关键字忽略；min_size 超过 max_size 时取 max_size
		"""
		
		autocommit	: bool				= kwargs.get("autocommit", True)
		max_size	: int				= kwargs.get("max_size", 8)
		min_size	: int				= min(kwargs.get("min_size", 4), max_size)
		row_factory	: RowMaker[DictRow]	= kwargs.get("row_factory", dict_row)
		
		conn_pool	= AsyncConnectionPool(
			conninfo	= connect_to,
			max_size	= max_size,
			min_size	= min_size,
			open		= False,
			kwargs		= {"autocommit": autocommit, "row_factory": row_factory}
		)
		
		try:
			await conn_pool.open()
			checkpointer = AsyncPostgresSaver(conn_pool)
			await checkpointer.setup()
		except BaseException:
			await conn_pool.close()
			raise
		
		return cls(inner=checkpointer, pool=conn_pool)
	
	async def close(self) -> None:
		"""关闭连接池；with_allowlist 克隆不拥有资源，close 无效果"""
		
		if not self._owns_resource:
			return
		await self._pool.close()
