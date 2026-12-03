# miaoli-saver

喵璃的检查点适配器：给 langgraph 的 checkpointer 套一层统一的 `connect` / `close` 接口，其余方法全部委托给内部的真实 saver。

## 安装

```bash
pip install .
```

## 用法

```python
from miaoli_saver	import InMemoryAdapter, SQLiteAdapter, PostgresqlAdapter

saver = await SQLiteAdapter.connect("./checkpoints.db")
pipeline.compile(checkpointer=saver)
# ...
await saver.close()
```

## 适配器

| 类 | 底层 saver | `connect_to` |
| --- | --- | --- |
| `InMemoryAdapter` | `InMemorySaver` | 忽略 |
| `SQLiteAdapter` | `AsyncSqliteSaver` | 数据库文件路径 |
| `PostgresqlAdapter` | `AsyncPostgresSaver` | psycopg conninfo |

`PostgresqlAdapter.connect` 还接受 `autocommit` / `max_size` / `min_size` / `row_factory` 关键字参数。
