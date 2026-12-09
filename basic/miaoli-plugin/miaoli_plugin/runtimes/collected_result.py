from ..models	import PluginDependence, PluginManifest

from typing		import Any, Dict, NamedTuple


class CollectedResult(NamedTuple):
	
	root	: str
	config	: Dict[str, Any]
	manifest: PluginManifest
	
	@property
	def name(self) -> str:
		return self.manifest.metadata.name
	
	@property
	def dependence(self) -> PluginDependence:
		return self.manifest.dependence
