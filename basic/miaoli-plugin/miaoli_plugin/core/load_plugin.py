from ..models		import PluginManifest
from ..protocols	import BasePlugin
from ..runtimes		import PluginContext


async def load_plugin(
	cls		: type[BasePlugin],
	root	: str,
	config	: dict,
	context	: PluginContext,
	manifest: PluginManifest,
) -> BasePlugin:
	
	"""加载 BasePlugin 类"""
	
	# 太长了需要单独分行
	instance = await cls.__onload__(
		root		= root,
		config		= config,
		context		= context,
		manifest	= manifest,
	)
	
	return instance
