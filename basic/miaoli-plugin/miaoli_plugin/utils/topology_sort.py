from .missing_check	import missing_check
from .topology_once	import topology_once
from ..errors		import TopologyCircularError, TopologyMissingError

from typing	import Dict, List


def topology_sort(data: Dict[str, List[str]]) -> List[str]:
	
	"""基于字典的通用拓扑排序"""
	
	# 检查缺失依赖
	if missing := missing_check(data):
		raise TopologyMissingError(missing=missing)
	
	sorted_list = []
	if not data: # 拦截空数据
		return sorted_list
	
	while True:
		
		# 排序一次 无结果代表有环
		data, result = topology_once(data)
		if not result:
			raise TopologyCircularError(circular=dict(data))
		
		sorted_list.extend(result)
		
		if not data:
			break
	
	return sorted_list
