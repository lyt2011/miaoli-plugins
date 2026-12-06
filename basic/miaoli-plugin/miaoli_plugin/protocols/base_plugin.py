from ..models	import PluginSpec, PluginManifest
from ..utils	import remove_package

from abc	import ABC, abstractmethod


class BasePlugin(ABC):
	
	spec	: PluginSpec
	manifest: PluginManifest

	@abstractmethod
	async def onload(self) -> None: ...
	
	@abstractmethod
	async def unload(self) -> None: ...

	async def __onload__(
		self,
		spec	: PluginSpec,
		manifest: PluginManifest,
		
	) -> None:
		
		"""
		框架内调用的加载逻辑
		自动挂载 spec 与 manifest 实例属性
		"""
		
		self.spec		= spec
		self.manifest	= manifest
		
		await self.onload()
	
	async def __unload__(self) -> None:
		
		"""
		框架内调用的卸载转发
		自动清理 sys.module 对于 name 的残留 (无条件)
		"""
		
		# 无条件清理 sys.modules
		try:
			await self.unload()
		finally:
			remove_package(self.manifest.metadata.name)
		
		return None
