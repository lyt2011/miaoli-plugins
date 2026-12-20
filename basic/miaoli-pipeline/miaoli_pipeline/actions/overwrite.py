from dataclasses	import dataclass
from typing			import Any


@dataclass(slots=True)
class Overwrite:
	
	"""
	替换语义的增量：绕过通道的 reducer，直接把 value 作为该键的新值
	
	由本包自行维护（不依赖 langgraph.types.Overwrite）。
	它不是 BaseNodeAction，而是放在「字段 → 增量」字典里的值标记；
	管线把增量交回 langgraph 之前，会把它转成通道认识的覆盖标记。
	"""
	
	value: Any
