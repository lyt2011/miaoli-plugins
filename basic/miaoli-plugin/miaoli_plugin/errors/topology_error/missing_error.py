from .base	import TopologyError

from typing	import Dict, List


class TopologyMissingError(TopologyError):
	
	"""拓扑排序检测到依赖缺失"""
	
	def __init__(self, missing: Dict[str, List[str]]) -> None:
		
		self.missing = missing
		
		super().__init__(f"以下插件依赖了不存在的插件: {missing}")
