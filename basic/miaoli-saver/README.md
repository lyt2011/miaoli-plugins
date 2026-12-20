# miaoli-saver

喵璃的检查点适配器：给 langgraph 的 checkpointer 套一层统一的 `connect` / `close` 接口，检查点读写方法委托给内部的真实 saver。

## 安装

需要 Python >= 3.12，依赖会自动安装：

- `langgraph>=1.2.12`
- `langchain-core>=1.6.5`
- `langgraph-checkpoint-sqlite>=3.1.1`（`SQLiteAdapter` 用）
- `langgraph-checkpoint-postgres>=3.1.2`（`PostgresqlAdapter` 用）
- `aiosqlite>=0.22.1`（`SQLiteAdapter` 用）
- `psycopg>=3.3.6` / `psycopg-pool>=3.3.3`（`PostgresqlAdapter` 用）

```bash
pip install miaoli-saver
```

源码安装需在包目录（含 `pyproject.toml`）执行：

```bash
pip install .
```

## 用法

配合 `miaoli-pipeline` 的 `GraphPipeline` 使用（`miaoli-pipeline` 需另行安装）：

```python
import asyncio
from typing import TypedDict

from miaoli_saver import InMemoryAdapter, SQLiteAdapter, PostgresqlAdapter
from miaoli_pipeline import GraphPipeline


class State(TypedDict, total=False):
	steps: list[str]


async def main() -> None:
	saver = await SQLiteAdapter.connect("./checkpoints.db")

	pipeline = GraphPipeline[State, None, State, State](State)
	pipeline.wire(["start"])	# 事件名自定，第一个事件是图入口
	pipeline.compile(checkpointer=saver)
	# ...

	await saver.close()


asyncio.run(main())
```

## 适配器

所有适配器都继承 `BaseSaverAdapter`（自定义适配器的基类），检查点读写方法（含 `get_delta_channel_history` / `aget_delta_channel_history`）委托给内部的 `inner` saver，但必须实现两个抽象方法 `connect` / `close`：`connect` 返回的实例拥有底层连接/池，`close` 由它负责释放；`with_allowlist` 返回的浅克隆只借用连接/池、不拥有资源，在克隆上调用 `close` 不会关闭原实例的连接/池。

```python
class BaseSaverAdapter(ABC, BaseCheckpointSaver):
	@classmethod
	@abstractmethod
	async def connect(cls, connect_to: str, **kwargs) -> Self: ...

	@abstractmethod
	async def close(self) -> None: ...
```

模块划分：`protocols/` 放基类（`base.py`），`savers/` 放各具体适配器（`in_memory.py` / `sqlite.py` / `postgresql.py`）。

| 类 | 底层 saver | `connect_to` |
| --- | --- | --- |
| `InMemoryAdapter` | `InMemorySaver` | 占位不用，但仍是必需位置参数，传空字符串即可 |
| `SQLiteAdapter` | `AsyncSqliteSaver` | 数据库文件路径 |
| `PostgresqlAdapter` | `AsyncPostgresSaver` | psycopg conninfo |

`PostgresqlAdapter.connect` 还接受 `autocommit` / `max_size` / `min_size` / `row_factory` 关键字参数，默认值分别为 `True` / `8` / `4` / `dict_row`。`min_size` 会被 `max_size` 截断（取二者较小值），未知关键字会被忽略。

`SQLiteAdapter.connect` 目前不接受额外关键字参数，传入会被忽略。

两个适配器的 `connect` 在建表（`setup`）失败时会先关闭已打开的连接/池，再抛出原异常。

## 测试

```bash
python -m pytest
```

PostgreSQL 集成测试默认跳过；设置环境变量 `MIAOLI_SAVER_POSTGRES_DSN` 后才会连接真实数据库执行。

## 许可证

MITNC-1.0（`LicenseRef-MITNC-1.0`），见包内 `LICENSE`。
