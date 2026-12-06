from ..models		import PluginSpec, PluginManifest
from ..protocols	import BasePlugin


async def load_plugin(cls: type[BasePlugin], spec: PluginSpec, manifest: PluginManifest) -> BasePlugin:
	
	"""加载 BasePlugin 类"""
	
	instance = cls()
	await instance.__onload__(spec=spec, manifest=manifest)
	
	return instance
