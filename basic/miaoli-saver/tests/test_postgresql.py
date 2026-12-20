from miaoli_saver			import PostgresqlAdapter
from miaoli_saver.savers	import postgresql as postgresql_module

from psycopg.rows	import dict_row

from typing	import Any

import asyncio
import copy
import os
import pytest


class _FakePool:
	def __init__(self, **kwargs: Any) -> None:
		self.kwargs = kwargs
		self.opened = False
		self.closed = False
	
	async def open(self) -> None:
		self.opened = True
	
	async def close(self) -> None:
		self.closed = True


class _FakeSaver:
	serde = object()
	
	def __init__(self, pool: Any) -> None:
		self.pool = pool
		self.setup_called = False
	
	async def setup(self) -> None:
		self.setup_called = True
	
	def with_allowlist(self, extra_allowlist: Any) -> Any:
		clone = copy.copy(self)
		clone.serde = object()
		return clone


def _patch(monkeypatch: pytest.MonkeyPatch) -> tuple[list[_FakePool], list[_FakeSaver]]:
	pools: list[_FakePool] = []
	savers: list[_FakeSaver] = []
	
	def pool_factory(**kwargs: Any) -> _FakePool:
		pool = _FakePool(**kwargs)
		pools.append(pool)
		return pool
	
	def saver_factory(pool: Any) -> _FakeSaver:
		saver = _FakeSaver(pool)
		savers.append(saver)
		return saver
	
	monkeypatch.setattr(postgresql_module, "AsyncConnectionPool", pool_factory)
	monkeypatch.setattr(postgresql_module, "AsyncPostgresSaver", saver_factory)
	return pools, savers


def test_postgresql_connect_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
	"""connect 使用默认参数创建连接池并执行 setup"""
	
	pools, savers = _patch(monkeypatch)
	
	async def run() -> None:
		saver = await PostgresqlAdapter.connect("postgresql://test")
		pool = pools[0]
		assert pool.opened is True
		assert pool.kwargs["conninfo"] == "postgresql://test"
		assert pool.kwargs["max_size"] == 8
		assert pool.kwargs["min_size"] == 4
		assert pool.kwargs["open"] is False
		assert pool.kwargs["kwargs"] == {"autocommit": True, "row_factory": dict_row}
		assert savers[0].setup_called is True
		assert saver._pool is pool
		
		await saver.close()
		assert pool.closed is True
	
	asyncio.run(run())


def test_postgresql_connect_custom_kwargs(monkeypatch: pytest.MonkeyPatch) -> None:
	"""自定义参数生效，min_size 被 max_size 截断，未知关键字忽略"""
	
	pools, _ = _patch(monkeypatch)
	row_factory = object()
	
	async def run() -> None:
		saver = await PostgresqlAdapter.connect(
			"postgresql://test",
			autocommit=False,
			max_size=2,
			min_size=10,
			row_factory=row_factory,
			unknown=True,
		)
		pool = pools[0]
		assert pool.kwargs["max_size"] == 2
		assert pool.kwargs["min_size"] == 2
		assert pool.kwargs["kwargs"] == {"autocommit": False, "row_factory": row_factory}
		assert "unknown" not in pool.kwargs
		
		await saver.close()
	
	asyncio.run(run())


def test_postgresql_connect_failure_closes_pool(monkeypatch: pytest.MonkeyPatch) -> None:
	"""建表失败时关闭连接池并抛出原异常"""
	
	pools, savers = _patch(monkeypatch)
	
	async def failing_setup() -> None:
		raise RuntimeError("setup failed")
	
	monkeypatch.setattr(_FakeSaver, "setup", lambda self: failing_setup())
	
	async def run() -> None:
		with pytest.raises(RuntimeError, match="setup failed"):
			await PostgresqlAdapter.connect("postgresql://test")
		assert len(pools) == 1
		assert pools[0].opened is True
		assert pools[0].closed is True
		assert len(savers) == 1
	
	asyncio.run(run())


def test_with_allowlist_clone_does_not_own_pool() -> None:
	"""with_allowlist 克隆不拥有连接池：关克隆不影响原件"""
	
	async def run() -> None:
		pool = _FakePool()
		adapter = PostgresqlAdapter(inner=_FakeSaver(pool), pool=pool)
		clone = adapter.with_allowlist({("tests", "custom")})
		
		assert clone is not adapter
		assert clone._owns_resource is False
		await clone.close()
		assert pool.closed is False
		
		await adapter.close()
		assert pool.closed is True
	
	asyncio.run(run())


@pytest.mark.skipif(not os.getenv("MIAOLI_SAVER_POSTGRES_DSN"), reason="未设置 MIAOLI_SAVER_POSTGRES_DSN，跳过真实 PostgreSQL 集成测试")
def test_postgresql_integration() -> None:
	"""设置 MIAOLI_SAVER_POSTGRES_DSN 时连接真实 PostgreSQL 并建表"""
	
	dsn = os.environ["MIAOLI_SAVER_POSTGRES_DSN"]
	
	async def run() -> None:
		saver = await PostgresqlAdapter.connect(dsn)
		try:
			assert await saver.aget_tuple({"configurable": {"thread_id": "integration-test"}}) is None
		finally:
			await saver.close()
	
	asyncio.run(run())
