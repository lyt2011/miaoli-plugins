# miaoli-saver

喵璃的检查点适配器：给 langgraph 的 checkpointer 套一层统一的 `connect` / `close` 接口，其余方法全部委托给内部的真实 saver。

## 安装

需要 Python >= 3.12。

```bash
pip install miaoli-saver
```

源码安装需在仓库根目录执行：

```bash
pip install .
```

## 用法

```python
from miaoli_saver import InMemoryAdapter, SQLiteAdapter, PostgresqlAdapter
from miaoli_pipeline import GraphPipeline  # pipeline 即 miaoli-pipeline 的 GraphPipeline 实例

saver = await SQLiteAdapter.connect("./checkpoints.db")
pipeline.compile(checkpointer=saver)
# ...
await saver.close()
```

## 适配器

所有适配器都继承 `BaseSaverAdapter`（自定义适配器的基类），其余检查点方法委托给内部的 `inner` saver，但必须实现两个抽象方法 `connect` / `close`：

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
