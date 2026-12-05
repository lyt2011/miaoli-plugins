from collections	import defaultdict
from typing			import Dict, List


def missing_check(data: Dict[str, List[str]]) -> Dict[str, List[str]]:
	
	"""依赖缺失检查 返回 依赖来源->缺失依赖 的映射表"""
	
	# 缺失的依赖映射表 依赖来源 -> 缺失依赖
	missing = defaultdict(list)
	
	# 对于不存在的依赖 把名字与依赖添加进 missing
	for name, dependences in data.items():
		for dependence in dependences:
			if dependence not in data:
				missing[name].append(dependence)
	
	return dict(missing)
