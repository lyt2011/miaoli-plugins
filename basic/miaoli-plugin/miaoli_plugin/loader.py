from .core		import prepare_plugin, load_plugin, unload_plugin
from .errors	import PluginSameNameError
from .models	import PluginContext
from .protocols	import BasePlugin
from .runtimes	import PluginRecord
from .utils		import read_manifest, remove_package, topology_sort

from typing	import Any, Dict, List, Tuple

import logging


LOGGER = logging.getLogger(__name__)


class PluginLoader:
	
	_instances: List[BasePlugin]
	
	def __init__(self) -> None:
		self._instances = []
	
	@property
	def instances(self) -> Tuple[BasePlugin, ...]:
		return tuple(self._instances)
	
	async def load_all(self, contexts: List[Dict[str, Any]]) -> None:
		
		"""
		从 contexts 加载并构建所有 BasePlugin
		
		加载失败的插件会打日志并清理 sys.modules 后跳过
		而依赖该失败插件的其他插件照样会被加载 一般来说也会加载失败
		
		最终 _instances 里是加载成功的插件 可安全 unload
		"""
		
		records: Dict[str, PluginRecord]	= {}
		
		# 从原始字典构建 PluginRecord
		for raw_context in contexts:
			
			ctx			= PluginContext.model_validate(raw_context)
			manifest	= read_manifest(ctx.path)
			
			# 如果有重名插件 直接报错而不是覆盖
			if manifest.metadata.name in records:
				raise PluginSameNameError(name=manifest.metadata.name)
			
			records[manifest.metadata.name] = PluginRecord(ctx=ctx, manifest=manifest)
		
		# 拓扑排序
		order = topology_sort({name: list(record.manifest.dependence.mpm)
			for name, record in records.items()})
		
		# 按照拓扑序重建字典
		records = {name: records[name] for name in order}
		
		for record in records.values():
			
			# 准备插件并加载 但不回滚
			try:
				plugin_cls	= prepare_plugin(path=record.ctx.path, manifest=record.manifest)
				instance	= await load_plugin(cls=plugin_cls, ctx=record.ctx, manifest=record.manifest)
				
			except Exception as exc:
				
				# 清理 sys.modules 的残留
				remove_package(record.manifest.metadata.name)
				
				LOGGER.exception(f"插件 {record.manifest.metadata.name}"
					f"({record.ctx.path}) 加载失败: {type(exc).__name__}: {exc}")
				
				continue
			
			self._instances.append(instance)
		
		return None
	
	async def unload_all(self) -> None:
		
		"""
		卸载所有 self._instances 内插件
		报错会跳过该插件的卸载 (无条件删 sys.modules)
		"""
		
		# 直接翻转 self._instances 顺序 来源保证顺序
		for instance in tuple(reversed(self._instances)):
			
			try:
				await unload_plugin(instance)
			
			except Exception:
				LOGGER.exception(f"插件 "
					f"{instance.manifest.metadata.name}({instance.ctx.path}) 卸载失败")
			
			self._instances.remove(instance)
		
		return None
