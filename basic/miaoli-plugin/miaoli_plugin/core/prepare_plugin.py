from ..errors		import EntryPointNotFound
from ..models		import PluginManifest
from ..protocols	import BasePlugin

from pathlib	import Path

import importlib
import importlib.util
import sys


def prepare_plugin(path: str, manifest: PluginManifest) -> type[BasePlugin]:
	
	"""
	准备单个插件包 返回 type[BasePlugin]
	副作用从这里开始 会把插件目录当顶层包注册进 sys.modules 并执行其代码
	要求插件目录里有 __init__.py 缺了会抛 FileNotFoundError
	执行失败时 sys.modules 里的条目仍留着 由调用方清理
	入口属性不存在或不是 BasePlugin 子类时抛 EntryPointNotFound
	相对模块名会自动补成 插件名.xxx
	"""
	
	# 短名引用
	entry_attr		= manifest.attr
	entry_module	= manifest.module
	package_name	= manifest.metadata.name
	
	# 路径统一用 Path 处理
	plugin_root = Path(path)
	
	# 用 path 造 ModuleSpec 对象
	module_spec = importlib.util.spec_from_file_location(
		package_name,
		str(plugin_root / "__init__.py"),
		submodule_search_locations=[str(plugin_root)]
	)

	# 用 ModuleSpec 造 ModuleType 实例
	module_type = importlib.util.module_from_spec(module_spec)
	
	# 注册包到 sys.modules
	sys.modules[package_name] = module_type
	
	# 执行 module 的代码
	module_spec.loader.exec_module(module_type)
	
	# 兼容相对绝对路径与绝对路径两种写法 同时处理入口在 __init__.py 的情况
	if entry_module != package_name and not entry_module.startswith(f"{package_name}."):
		entry_module = f"{package_name}.{entry_module}"
	
	# 拿到入口模块
	module = importlib.import_module(entry_module)
	
	# 拿入口类 校验入口类存在性与类型
	cls = getattr(module, entry_attr, None)
	if not isinstance(cls, type) or not issubclass(cls, BasePlugin):
		raise EntryPointNotFound(path=path, name=package_name, entry=manifest.entry)

	return cls
