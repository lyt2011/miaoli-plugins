from ..errors		import PluginSameNameError
from ..runtimes		import Collection
from ..utils		import tpsort

from typing		import Dict, List


def tpsort_collections(collections: List[Collection]) -> List[Collection]:
	
	"""
	拓扑排序收集物 返回排序完成后的收集物
	内部先判重名 (重名抛 PluginSameNameError) 无需在外部多此一举
	同时 collections 数量不会改变 返回的是原来那批 Collection 对象
	"""
	
	# name -> collection 映射表 只在本函数内使用 排完即丢
	collection_mapping: Dict[str, Collection] = {}
	
	# 进行重名检测并构建 collection_mapping 映射表
	for collection in collections:
		
		if collection.name in collection_mapping:
			raise PluginSameNameError(name=collection.name)
		
		collection_mapping[collection.name] = collection
	
	# 进行拓扑排序 (太长了 单独赋值)
	sorted_names = tpsort({
		name: collection.dependence.mpm
		for name, collection in collection_mapping.items()
	})
	
	# 拿到的名字反查 mapping 拿 collection
	ok: List[Collection] = []
	for name in sorted_names:
		ok.append(collection_mapping[name])
	
	return ok
