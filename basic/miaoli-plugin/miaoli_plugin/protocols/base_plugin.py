from ..models	import PluginManifest
from ..runtimes	import PluginContext

from abc	import ABC, abstractmethod
from inspect	import isawaitable
from typing		import Self


class BasePlugin(ABC):
	
	ctx		: PluginContext
	manifest: PluginManifest

	@abstractmethod
	async def onload(self) -> None: ...
	@abstractmethod
	async def unload(self) -> None: ...
	
	@classmethod
	async def __onload__(cls, ctx: PluginContext, manifest: PluginManifest) -> Self:
		
		"""
		框架内调用的加载逻辑
		自动挂载 spec 与 manifest 实例属性
		"""
		
		# 实例化插件
		instance = cls()
		
		# 注入插件运行所需内容
		instance.ctx		= ctx
		instance.manifest	= manifest
		
		# 真正加载生命周期
		await instance.onload()
		
		# 返回实例
		return instance
	
	async def __unload__(self) -> None:
		
		"""框架内调用的卸载转发"""
		
		exceptions = []
		
		# 先安全清理插件自己的东西
		try: await self.unload()
		except Exception as exc: exceptions.append(exc)
		
		# 再安全逆序清理 ctx.disposers 的东西
		for disposer in reversed(self.ctx.disposers):
			
			# 异步同步混用
			try:
				output = disposer()
				if isawaitable(output):
					await output
			
			# 错误丢到 exceptions
			except Exception as exc:
				exceptions.append(exc)
			
			# 上面有 await
			if disposer in self.ctx.disposers:
				self.ctx.disposers.remove(disposer)
		
		# 如果有报错则合并为 ExceptionGroup
		if exceptions:
			raise ExceptionGroup("插件卸载期间发生错误", exceptions)
		
		return None
