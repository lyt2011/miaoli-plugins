from ..errors	import (
	DependenceCircularError,
	DependenceMissingError,
)

from typing	import Dict, Iterable, List


def tpsort(data: Dict[str, Iterable[str]]) -> List[str]:
	
	"""
	将 data 进行检查后拓扑排序 返回依赖在前的列表
	依赖名不在 data 里抛 DependenceMissingError
	存在环抛 DependenceCircularError (remaining 是 节点 -> 尚未满足的依赖集合 的映射)
	只支持 list / set / tuple 这类可重复迭代的容器 生成器等一次性迭代器
	会被缺失检查消费掉 后续排序拿到空依赖 静默给出错误顺序 (不会报错)
	"""
	
	# 依赖缺失检查
	missing = {}
	for name, deps in data.items():
		if lost := {dep for dep in deps if dep not in data}:
			missing[name] = lost
	
	# 有缺失依赖直接一坨抛出去
	if missing:
		raise DependenceMissingError(missing=missing)
	
	replaced	= []
	data_copy	= {name: set(deps) for name, deps in data.items()} # 深拷贝顺便去重
	
	while data_copy:
		
		# 找出所有无依赖的 一个都没有证明剩下的全在环里
		no_dep = [name for name, deps in data_copy.items() if not deps]
		if not no_dep:
			raise DependenceCircularError(remaining=data_copy)
		
		# 去掉无依赖的键
		for name in no_dep:
			data_copy.pop(name)
		
		# 去掉其余节点对它们的引用
		for deps in data_copy.values():
			deps.difference_update(no_dep)
		
		replaced.extend(no_dep)
	
	return replaced
