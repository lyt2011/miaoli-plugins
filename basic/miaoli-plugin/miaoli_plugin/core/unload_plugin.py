from ..protocols	import BasePlugin


async def unload_plugin(instance: BasePlugin) -> None:
	"""卸载 BasePlugin 实例"""
	await instance.__unload__()
