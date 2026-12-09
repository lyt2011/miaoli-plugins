from .core		import collect_plugin, prepare_plugin, load_plugin, unload_plugin
from .errors	import PluginSameNameError
from .protocols	import BasePlugin
from .runtimes	import CollectedResult, PluginContext
from .utils		import remove_module, tpsort

from typing	import Any, Dict, List

import logging


LOGGER = logging.getLogger(__name__)


class PluginLoader:
	
	"""插件加载器"""
	
	_services	: Dict[str, Any]
	_instances	: Dict[str, BasePlugin]
	
	
	def __init__(self) -> None:
		
		self._services	= {}
		self._instances	= {}
	
	@property
	def instances(self) -> Dict[str, BasePlugin]:
		return dict(self._instances)
	
	async def load_all(self, descriptors: List[Dict[str, Any]]) -> None:
		
		# 构建 name -> CollectedResult 映射表 同时做重名检测
		collections: Dict[str, CollectedResult] = {}
		
		for descriptor in descriptors:
			
			# 收集单个插件 -> CollectedResult
			result = collect_plugin(descriptor["path"], descriptor.get("config", {}))
			
			# 重名直接报错而不是静默覆盖
			if result.name in collections:
				raise PluginSameNameError(name=result.name)
			
			collections[result.name] = result
		
		# 拓扑序加载
		for name in tpsort({name: result.dependence.mpm for name, result in collections.items()}):
			
			# 对于已加载的跳过加载
			if name in self._instances:
				continue
			
			root		= collections[name].root
			config		= collections[name].config
			manifest	= collections[name].manifest
			
			# 单独构建上下文 services 引用自 load_all 顶部
			context = PluginContext.shared(self._services)
			
			# 安全的插件准备、加载与回退
			try:
				cls			= prepare_plugin(root, manifest)
				instance	= await load_plugin(cls, root, config, context, manifest)
			
			# 失败只移除 sys.modules + 打日志 不做额外回退
			except Exception as exc:
				remove_module(name)
				LOGGER.exception(f"插件 {name}({root}) 加载失败")
			
			else:
				self._instances[name] = instance
		
		return None
	
	async def unload_all(self) -> None:
		
		"""
		卸载所有 self._instances 内插件
		报错会跳过该插件的卸载 (无条件删 sys.modules)
		"""
		
		# 快照后逆序 卸载期间会 pop 不能边遍历边改
		for name, instance in reversed(list(self._instances.items())):
			
			# 安全的卸载插件 失败只打日志
			try: await unload_plugin(instance)
			except Exception: LOGGER.exception(f"插件 {name}({instance.root}) 卸载失败")
			
			# 无条件删除 self._instances 表并 remove_module
			self._instances.pop(name, None) # 这里有默认值是因为上面有 await 切出点
			remove_module(instance.manifest.metadata.name)
		
		# 还有服务的话打一个日志
		if self._services:
			LOGGER.warning(f"服务注册表残留: {set(self._services)}")
		
		# 无条件清空注册表
		self._services.clear()
