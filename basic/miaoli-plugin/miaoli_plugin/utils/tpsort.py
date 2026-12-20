from ..errors	import (
	DependenceCircularError,
	DependenceMissingError,
	ServiceSameNameError,
)

from typing	import Dict, List, Set


def tpsort(
	provides: Dict[str, Set[str]],
	requires: Dict[str, Set[str]],
	available: Set[str],
) -> List[str]:
	
	"""
	按服务提供与需求做拓扑排序 返回提供者在前的插件名列表
	provides 是 插件 -> 提供的服务名集合 requires 是 插件 -> 需要的服务名集合
	available 是加载前已可用的服务名 (宿主服务 + 已加载插件提供的服务)
	同一服务被多个插件提供抛 ServiceSameNameError(source="plugin")
	需求的服务 provides 与 available 都没覆盖抛 DependenceMissingError
	成环抛 DependenceCircularError (remaining 是 插件 -> 尚未满足的服务名)
	同层无依赖的节点按输入顺序输出 不修改入参
	"""
	
	# 服务名 -> 提供者插件名 顺便查同一批里的重复提供
	providers: Dict[str, str] = {}
	for plugin, services in provides.items():
		for service in services:
			if service in available or service in providers:
				raise ServiceSameNameError(name=service, source="plugin")
			providers[service] = plugin
	
	# 需求检查 没人提供的服务直接收集报错
	missing: Dict[str, Set[str]] = {}
	for plugin, services in requires.items():
		if lost := {service for service in services
			if service not in available and service not in providers}:
			missing[plugin] = lost
	
	if missing:
		raise DependenceMissingError(missing=missing)
	
	# 按输入顺序整理全部插件名 同层无依赖的节点要按输入顺序输出
	names: List[str] = list(provides)
	for plugin in requires:
		if plugin not in provides:
			names.append(plugin)
	
	# 插件 -> 依赖的提供者插件集合 (已可用的服务不产生依赖边)
	remaining: Dict[str, Set[str]] = {}
	for plugin in names:
		remaining[plugin] = {
			providers[service] for service in requires.get(plugin, set())
			if service not in available
		}
	
	ordered: List[str] = []
	
	while remaining:
		
		# 找出所有依赖已满足的插件 一个都没有证明剩下的卡在环里
		ready = [plugin for plugin, deps in remaining.items() if not deps]
		if not ready:
			left = set(remaining)
			unresolved = {
				plugin: {service for service in requires.get(plugin, set())
					if service not in available and providers.get(service) in left}
				for plugin in remaining
			}
			raise DependenceCircularError(remaining=unresolved)
		
		for plugin in ready:
			remaining.pop(plugin)
		
		for deps in remaining.values():
			deps.difference_update(ready)
		
		ordered.extend(ready)
	
	return ordered
