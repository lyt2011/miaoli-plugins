"""langgraph 私有接口的兼容导入。"""


try:
	from langgraph._internal._typing	import MISSING
except ImportError:  # pragma: no cover - 不同 langgraph 版本的兜底路径
	try:
		from langgraph.channels.base	import MISSING  # noqa: F401 - 兜底导入，主路径已绑定同名对象
	except ImportError as error:
		raise ImportError(
			"miaoli-graph-channel 需要 langgraph 的 MISSING 哨兵，"
			"当前 langgraph 版本不兼容，请安装 langgraph>=1.2.12,<2"
		) from error
