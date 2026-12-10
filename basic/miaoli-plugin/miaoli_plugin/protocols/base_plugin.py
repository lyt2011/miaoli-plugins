from ..models	import PluginManifest
from ..runtimes	import PluginContext

from abc	import ABC, abstractmethod
from inspect	import isawaitable
from typing		import Self


class BasePlugin(ABC):
	
	"""所有插件的基类 子类实现 onload / unload 生命周期"""
	
	root	: str
	config	: dict
	context	: PluginContext
	manifest: PluginManifest

	@abstractmethod
	async def onload(self) -> None:
		"""插件加载时调用 可 await"""
		...
	
	@abstractmethod
	async def unload(self) -> None:
		"""插件卸载时调用 可 await"""
		...
	
	@classmethod
	async def __onload__(
		cls,
		root	: str,
		config	: dict,
		context	: PluginContext,
		manifest: PluginManifest,
	) -> Self:
		
		"""
		框架内调用的加载逻辑
		自动挂载 root / config / context / manifest 实例属性
		"""
		
		# 实例化插件
		instance = cls()
		
		# 注入插件运行所需内容
		instance.root		= root
		instance.config		= config
		instance.context	= context
		instance.manifest	= manifest
		
		# 真正加载生命周期
		await instance.onload()
		
		# 返回实例
		return instance
	
	async def __unload__(self) -> None:
		
		"""
		框架内调用的卸载逻辑
		先跑 unload 再逆序跑 context._disposers
		每个 disposer 跑完 (抛 Exception 也算) 都会从列表移除
		catch Exception 不 catch BaseException (取消等照样中断)
		捕获到的所有异常合并成 ExceptionGroup 抛出
		"""
		
		exceptions = []
		
		# 先安全清理插件自己的东西
		try: await self.unload()
		except Exception as exc: exceptions.append(exc)
		
		# 再安全逆序清理 context._disposers 的东西
		for disposer in reversed(self.context._disposers):
			
			# 异步同步混用
			try:
				output = disposer()
				if isawaitable(output):
					await output
			
			# 错误丢到 exceptions
			except Exception as exc:
				exceptions.append(exc)
			
			# 上面有 await
			if disposer in self.context._disposers:
				self.context._disposers.remove(disposer)
		
		# 如果有报错则合并为 ExceptionGroup
		if exceptions:
			raise ExceptionGroup("插件卸载期间发生错误", exceptions)
		
		return None
