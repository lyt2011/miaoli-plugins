from ..models	import PluginDependence, PluginManifest, PluginService

from typing	import Any, Dict, NamedTuple


class Collection(NamedTuple):
	
	"""
	单个插件的收集结果
	由 collect_plugin 产出 交给 tpsort_collections 排序
	"""
	
	root	: str
	config	: Dict[str, Any]
	manifest: PluginManifest
	
	@property
	def name(self) -> str:
		
		"""插件名 取自 manifest.metadata.name"""
		
		return self.manifest.metadata.name
	
	@property
	def dependence(self) -> PluginDependence:
		
		"""插件依赖 取自 manifest.dependence"""
		
		return self.manifest.dependence
	
	@property
	def service(self) -> PluginService:
		
		"""插件服务声明 取自 manifest.service"""
		
		return self.manifest.service
