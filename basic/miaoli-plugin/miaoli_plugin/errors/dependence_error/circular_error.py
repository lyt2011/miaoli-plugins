from .base	import DependenceError

from typing	import Dict, Set


class DependenceCircularError(DependenceError):
	
	"""拓扑排序检测到循环依赖"""
	
	def __init__(self, remaining: Dict[str, Set[str]]) -> None:
		
		self.remaining = remaining
		
		super().__init__(f"检测到循环依赖 剩余: {remaining}")
