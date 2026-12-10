from .base	import DependenceError

from typing	import Dict, Set


class DependenceCircularError(DependenceError):
	
	"""
	拓扑排序检测到循环依赖
	remaining 是 节点 -> 尚未满足的依赖集合 的映射 (不止环内 也含卡在环下游的节点)
	"""
	
	def __init__(self, remaining: Dict[str, Set[str]]) -> None:
		
		self.remaining = remaining
		
		super().__init__(f"检测到循环依赖 剩余: {remaining}")
