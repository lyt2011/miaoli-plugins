from .core		import prepare_plugin, load_plugin, unload_plugin
from .errors	import PluginSameNameError
from .models	import PluginManifest
from .protocols	import BasePlugin
from .runtimes	import LoadingRecord, PluginContext
from .utils		import remove_module, tpsort

from pathlib	import Path
from typing	import Any, Dict, List, Optional, Tuple

import logging
import tomllib


LOGGER = logging.getLogger(__name__)


class PluginLoader:
	
	_instances		: List[BasePlugin]
	_context_extra	: Optional[Dict[str, Any]]
	
	def __init__(self, context_extra: Optional[Dict[str, Any]] = None) -> None:
		
		self._instances		= []
		self._context_extra	= context_extra
	
	@property
	def instances(self) -> Tuple[BasePlugin, ...]:
		return tuple(self._instances)
	
	async def load_all(self, descriptors: List[Dict[str, Any]]) -> None:
		
		# 加载中的 manifest.metadata.name -> LoadingRecord 映射表
		records: Dict[str, LoadingRecord] = {}
		
		# 准备 manifest 并检测重名 无副作用
		for descriptor in descriptors:
			
			plugin_root		= Path(descriptor["path"])
			manifest_toml	= plugin_root / "manifest.toml"
		
			# 校验 manifest.toml 文件路径
			if not manifest_toml.is_file():
				raise FileNotFoundError(f"{plugin_root} 没有 manifest.toml")
			
			# 读取 manifest.toml -> PluginManifest
			with open(manifest_toml, mode="rb") as file:
				manifest = PluginManifest.model_validate(tomllib.load(file))
			
			# 重名检测
			if manifest.metadata.name in records:
				raise PluginSameNameError(name=manifest.metadata.name)
			
			# 构建 LoadingRecord 记录 prepared manifest.metadata.name 作为键
			records[manifest.metadata.name] = LoadingRecord(
				root=plugin_root, config=descriptor.get("config", {}), manifest=manifest)
		
		# 拓扑序加载
		for name in tpsort({name: rec.manifest.dependence.mpm for name, rec in records.items()}):
			
			# 短名引用
			root		= records[name].root
			config		= records[name].config
			manifest	= records[name].manifest
			
			# extra 传 dict 时每插件浅拷贝一份
			extra = self._context_extra
			if extra is not None:
				extra = dict(extra)
			
			# 构建 PluginContext -> ctx
			ctx = PluginContext(root=root, config=config, extra=extra)
			
			# 安全的插件准备、加载与回退
			try:
				cls			= prepare_plugin(root, manifest)
				instance	= await load_plugin(cls=cls, ctx=ctx, manifest=manifest)
				
			except Exception as exc:
				
				# 无条件移除 sys.modules 引用 (prepare 失败时 instance 还没赋值)
				remove_module(manifest.metadata.name)
		
				# 报日志而不是抛错
				LOGGER.exception(f"插件 {manifest.metadata.name}"
					f"({name}) 加载失败: {type(exc).__name__}: {exc}")
			
			else:
				self._instances.append(instance)
		
		return None
	
	async def unload_all(self) -> None:
		
		"""
		卸载所有 self._instances 内插件
		报错会跳过该插件的卸载 (无条件删 sys.modules)
		"""
		
		# 直接翻转 self._instances 顺序 来源保证顺序
		for instance in reversed(self._instances):
			
			try:
				await unload_plugin(instance)
			
			except Exception:
				LOGGER.exception(f"插件 "
					f"{instance.manifest.metadata.name}({instance.ctx.root}) 卸载失败")
			
			# 上面有 await 切出点 需要防御
			if instance in self._instances:
				self._instances.remove(instance)
			
			# 无条件移除 sys.modules 引用
			remove_module(instance.manifest.metadata.name)
		
		return None
