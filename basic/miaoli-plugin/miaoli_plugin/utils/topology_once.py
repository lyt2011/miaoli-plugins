from typing	import Dict, List, Tuple


def topology_once(data: Dict[str, List[str]]) -> Tuple[Dict[str, List[str]], List[str]]:
	
	"""拓扑排序一次 返回排序后的数据副本与排序后的键"""
	
	result	= []
	data	= dict(data)
	
	for name, dependences in dict(data).items():
		
		# 有依赖则不管
		if dependences:
			continue
		
		# 排序并清理 data
		data.pop(name)
		result.append(name)
		
		# 清理其他键对 name 的引用
		for _dependences in dict(data).values():
			if name in _dependences:
				_dependences.remove(name)
	
	return data, result
