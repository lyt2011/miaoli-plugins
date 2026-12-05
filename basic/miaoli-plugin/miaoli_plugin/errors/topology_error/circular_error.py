from .base	import TopologyError

from typing	import Dict, List


class TopologyCircularError(TopologyError):
	
	"""拓扑排序检测到循环依赖"""
	
	def __init__(self, circular: Dict[str, List[str]]) -> None:
		
		self.circular = circular
		
		super().__init__(f"检测到循环依赖: {circular}")
