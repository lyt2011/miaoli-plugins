from .base	import DependenceError

from typing	import Dict, Set


class DependenceMissingError(DependenceError):
	
	"""
	拓扑排序检测到依赖缺失
	missing 是 节点 -> 它缺失的依赖集合 的映射
	"""
	
	def __init__(self, missing: Dict[str, Set[str]]) -> None:
		
		self.missing = missing
		
		super().__init__(f"以下插件依赖缺失: {missing}")
