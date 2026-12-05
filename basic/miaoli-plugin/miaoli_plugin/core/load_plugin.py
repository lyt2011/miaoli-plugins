from ..models		import PluginContext, PluginManifest
from ..protocols	import BasePlugin


async def load_plugin(cls: type[BasePlugin], ctx: PluginContext, manifest: PluginManifest) -> BasePlugin:
	
	"""加载 BasePlugin 类"""
	
	instance = cls()
	await instance.__onload__(ctx=ctx, manifest=manifest)
	
	return instance
