from .core		import collect_plugin, prepare_plugin, load_plugin, unload_plugin, tpsort_collections
from .errors	import PluginSameNameError
from .protocols	import BasePlugin
from .runtimes	import Collection, Failure, PluginContext
from .utils		import remove_module

from typing	import Any, Dict, List, Set

import logging


LOGGER = logging.getLogger(__name__)


class PluginLoader:
	
	"""插件加载器"""
	
	_services		: Dict[str, Any]
	_host_services	: Dict[str, Any]
	_instances		: List[BasePlugin]
	
	
	def __init__(self, host_services: Dict[str, Any]) -> None:
		
		"""
		构造加载器
		host_services 是宿主提供给插件的服务表 必填 (没有就传空字典)
		这里只做浅拷贝 之后外部改原字典不影响加载器 但值对象仍是同一引用
		插件服务表由加载器自己建 与宿主服务表分开
		"""
		
		# 加载器提供的服务
		self._services		= {}
		self._host_services	= dict(host_services)
		
		# 存储的实例
		self._instances	= []
	
	@property
	def instances(self) -> Dict[str, BasePlugin]:
		return {instance.manifest.metadata.name:
			instance for instance in self._instances}
	
	async def load_all(self, descriptors: Dict[str, dict]) -> List[Failure]:
		
		"""
		通过 path(str) -> config(dict) 映射表加载插件
		按 manifest [service] 的提供与需求拓扑排序 提供者在先
		收集期出错直接抛异常中断整次加载 (本次调用还没加载任何插件 此前已加载的实例不受影响)
		所需服务的提供者加载失败时 fast-fail 跳过该插件并记录该插件的失败
		返回一个装有多个 Failure 的列表 为空表示全部成功
		第二次加载插件时为增量加载 对于 self.instances 已有的名字将会被静默跳过
		宿主服务与已加载插件提供的服务都算已可用 需求不必在本批 descriptors 里再次出现
		所有 Failure 都会统一 remove_module 清理 sys.modules (按插件名)
		加载失败的插件会逆序执行其 context._disposers 回滚 provide / 订阅
		只捕获 Exception 不捕获 BaseException (取消等会直接穿出并留下半截状态)
		"""
		
		# 记录加载失败插件声明的服务 供下游 fast-fail
		failed_services: Set[str] = set()
		
		# 负责实际对象装载
		failures	: List[Failure]		= []
		collections	: List[Collection]	= []
		
		# 收集单个插件放进 collections
		for path, config in descriptors.items():
			collections.append(collect_plugin(path, config))
		
		# 整批先查重名 再过滤掉已经加载过的插件
		seen: Set[str] = set()
		for collection in collections:
			if collection.name in seen:
				raise PluginSameNameError(name=collection.name)
			seen.add(collection.name)
		
		loaded_names	= set(self.instances)
		pending			= [collection for collection in collections if collection.name not in loaded_names]
		
		# 拓扑序加载
		sorted_collections = tpsort_collections(
			pending,
			host_services	= set(self._host_services),
			plugin_services	= set(self._services),
		)
		
		for collection in sorted_collections:
			
			# 短名引用
			name		= collection.name
			root		= collection.root
			config		= collection.config
			manifest	= collection.manifest
			service		= collection.service
			
			# 所需服务的提供者失败后 fast-fail
			if unavailable := service.require & failed_services:
			
				failure = Failure(name=name, root=root,
					reason=f"插件所需服务不可用: {sorted(unavailable)}")
				
				# 自己声明的提供也随之下线 让下游继续 fast-fail
				failed_services.update(service.provide)
				failures.append(failure)
				
				# 跳过该插件加载
				continue
			
			# 单独构建上下文 services 引用自 load_all 顶部
			context = PluginContext.shared(host=self._host_services, services=self._services)
			
			# 安全的插件准备与加载
			try:
				cls			= prepare_plugin(root, manifest)
				instance	= await load_plugin(cls, root, config, context, manifest)
			
			# 失败只记录失败 不做额外回退
			except Exception as exc:
				
				# 依旧太长了
				failure = Failure(name=name,
					root=root, exception=exc, reason="插件加载失败")
				
				failed_services.update(service.provide)
				failures.append(failure)
				
				# 失败插件也要跑 disposer 回滚 provide / 订阅 不掩盖原始异常
				if cleanup_errors := await context._run_disposers():
					LOGGER.warning(f"插件 {name} 加载失败后清理出错: {cleanup_errors}")
			
			else:
				self._instances.append(instance)
			
		# 统一清理加载失败的插件
		for failure in failures:
			remove_module(failure.name)
		
		return failures
	
	async def unload_all(self) -> List[Failure]:
		
		"""
		卸载所有 self._instances 内插件
		单个插件卸载报错只记录 Failure 并继续卸下一个 (无条件删 sys.modules)
		返回一个装有多个 Failure 的列表 为空表示全部成功 (服务残留只告警 不计入)
		结束后无条件清空 self._services 与 self._instances
		只捕获 Exception 不捕获 BaseException (取消等会中断卸载并留下未清理状态)
		"""
		
		# 失败记录 不需要 fast-fail 所以只保留容器即可
		failures: List[Failure] = []
		
		# 快照后逆序 卸载期间实例仍留在 _instances 里 统一在结尾清空
		for name, instance in reversed(list(self.instances.items())):
			
			# 安全的卸载插件
			try:
				await unload_plugin(instance)
			
			# 失败只记录
			except Exception as exc:
				failures.append(Failure(
					name=name, root=instance.root, exception=exc, reason="插件卸载失败"))
			
			# 无条件清理 sys.modules
			remove_module(name)
		
		# 还有服务的话打一个日志
		if self._services:
			LOGGER.warning(f"服务注册表残留: {set(self._services)}")
		
		# 无条件清空注册表与 self._instances
		self._services.clear()
		self._instances.clear()
	
		# 返回错误记录
		return failures
