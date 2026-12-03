"""miaoli_saver —— 喵璃的检查点适配器（可独立安装的库）。

	from miaoli_saver	import BaseSaverAdapter, InMemoryAdapter, SQLiteAdapter, PostgresqlAdapter
"""

from .base_adapter	import BaseSaverAdapter
from .in_memory		import InMemoryAdapter
from .sqlite		import SQLiteAdapter
from .postgresql	import PostgresqlAdapter


__all__ = (

	# base_adapter
	"BaseSaverAdapter",

	# in_memory
	"InMemoryAdapter",

	# sqlite
	"SQLiteAdapter",

	# postgresql
	"PostgresqlAdapter",

)
