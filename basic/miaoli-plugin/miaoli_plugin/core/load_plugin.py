from ..models		import PluginManifest
from ..protocols	import BasePlugin
from ..runtimes		import PluginContext


async def load_plugin(cls: type[BasePlugin], ctx: PluginContext, manifest: PluginManifest) -> BasePlugin:
	"""加载 BasePlugin 类"""
	return await cls.__onload__(ctx=ctx, manifest=manifest)
