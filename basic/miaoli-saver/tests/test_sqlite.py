from miaoli_saver			import SQLiteAdapter
from miaoli_saver.savers	import sqlite as sqlite_module

from langgraph.checkpoint.sqlite.aio	import AsyncSqliteSaver
from langgraph.graph					import StateGraph

from typing		import Any, TypedDict
from pathlib	import Path

import aiosqlite
import asyncio
import copy
import langgraph.checkpoint.base as base_module
import pytest


class _State(TypedDict, total=False):
	value: int


def _node(state: _State) -> dict[str, int]:
	return {"value": state.get("value", 0) + 1}


def test_sqlite_connect_roundtrip_and_close(tmp_path: Path) -> None:
	"""SQLiteAdapter 建表、保存检查点，close 后连接关闭"""
	
	async def run() -> None:
		db = str(tmp_path / "checkpoints.db")
		saver = await SQLiteAdapter.connect(db)
		assert isinstance(saver.inner, AsyncSqliteSaver)
		assert Path(db).exists()
		
		graph = StateGraph(_State)
		graph.add_node("inc", _node)
		graph.set_entry_point("inc")
		graph.set_finish_point("inc")
		app = graph.compile(checkpointer=saver)
		config = {"configurable": {"thread_id": "thread-1"}}
		
		result = await app.ainvoke({"value": 1}, config=config)
		assert result == {"value": 2}
		assert await saver.aget_tuple(config) is not None
		
		await saver.close()
		with pytest.raises(ValueError):
			await saver._conn.execute("SELECT 1")
	
	asyncio.run(run())


def test_sqlite_close_is_idempotent(tmp_path: Path) -> None:
	"""SQLiteAdapter.close 可重复调用"""
	
	async def run() -> None:
		saver = await SQLiteAdapter.connect(str(tmp_path / "checkpoints.db"))
		await saver.close()
		await saver.close()
	
	asyncio.run(run())


def test_with_allowlist_clone_does_not_own_connection(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	"""with_allowlist 克隆不拥有连接：关克隆不影响原件，关原件才释放连接"""
	
	monkeypatch.setattr(base_module, "_with_msgpack_allowlist", lambda serde, extra: copy.copy(serde))
	
	async def run() -> None:
		saver = await SQLiteAdapter.connect(str(tmp_path / "checkpoints.db"))
		clone = saver.with_allowlist({("tests", "custom")})
		
		assert clone is not saver
		assert clone.inner is not saver.inner
		assert clone._owns_resource is False
		assert saver._owns_resource is True
		
		await clone.close()
		assert saver._conn._connection is not None
		
		await saver.close()
		with pytest.raises(ValueError):
			await saver._conn.execute("SELECT 1")
	
	asyncio.run(run())


def test_sqlite_connect_failure_closes_connection(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	"""建表失败时关闭已打开的 aiosqlite 连接并抛出原异常"""
	
	created: list[aiosqlite.Connection] = []
	real_connect = aiosqlite.connect
	
	async def fake_connect(database: str, **kwargs: Any) -> aiosqlite.Connection:
		conn = await real_connect(database, **kwargs)
		created.append(conn)
		return conn
	
	class FailingSaver:
		def __init__(self, conn: aiosqlite.Connection) -> None:
			self.conn = conn
		
		async def setup(self) -> None:
			raise RuntimeError("setup failed")
	
	monkeypatch.setattr(aiosqlite, "connect", fake_connect)
	monkeypatch.setattr(sqlite_module, "AsyncSqliteSaver", FailingSaver)
	
	async def run() -> None:
		with pytest.raises(RuntimeError, match="setup failed"):
			await SQLiteAdapter.connect(str(tmp_path / "bad.db"))
		assert len(created) == 1
		with pytest.raises(ValueError):
			await created[0].execute("SELECT 1")
	
	asyncio.run(run())
