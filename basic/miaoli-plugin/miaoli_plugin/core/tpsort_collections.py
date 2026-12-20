from ..errors	import PluginSameNameError, ServiceSameNameError
from ..runtimes	import Collection
from ..utils	import tpsort

from typing	import Dict, List, Set


def tpsort_collections(
	collections		: List[Collection],
	host_services	: Set[str],
	plugin_services	: Set[str],
) -> List[Collection]:
	
	"""
	拓扑排序收集物 返回提供者在前的收集物
	内部先判重名 (重名抛 PluginSameNameError) 无需在外部多此一举
	host_services / plugin_services 是加载前已可用的服务名 (宿主服务 + 已加载插件提供的服务)
	声明 provide 的服务撞已可用服务抛 ServiceSameNameError (source 标明 host 或 plugin)
	同一批重复提供同一服务抛 ServiceSameNameError(source="plugin")
	需求的服务没人提供抛 DependenceMissingError 成环抛 DependenceCircularError
	返回的是原来那批 Collection 对象 不复制 不修改入参
	"""
	
	# name -> collection 映射表 只在本函数内使用 排完即丢
	collection_mapping: Dict[str, Collection] = {}
	
	# 进行重名检测并构建 collection_mapping 映射表
	for collection in collections:
		
		if collection.name in collection_mapping:
			raise PluginSameNameError(name=collection.name)
		
		collection_mapping[collection.name] = collection
	
	# 声明提供的服务不能和已可用的服务撞名
	for collection in collections:
		for service in collection.service.provide:
			if service in host_services:
				raise ServiceSameNameError(name=service, source="host")
			if service in plugin_services:
				raise ServiceSameNameError(name=service, source="plugin")
	
	# 按服务提供与需求排序 (太长了 单独赋值)
	sorted_names = tpsort(
		provides	= {name: collection.service.provide for name, collection in collection_mapping.items()},
		requires	= {name: collection.service.require for name, collection in collection_mapping.items()},
		available	= host_services | plugin_services,
	)
	
	# 拿到的名字反查 mapping 拿 collection
	ok: List[Collection] = []
	for name in sorted_names:
		ok.append(collection_mapping[name])
	
	return ok
