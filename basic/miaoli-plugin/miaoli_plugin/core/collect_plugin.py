from ..models	import PluginManifest
from ..runtimes	import Collection

from pathlib	import Path
from typing		import Any, Dict

import tomllib


def collect_plugin(root: str, config: Dict[str, Any]) -> Collection:
	
	"""
	收集并校验单个插件 读取 manifest.toml 返回 Collection
	纯准备阶段 无副作用 只读 manifest.toml 不做重名检测
	
	目录没有 manifest.toml 抛 FileNotFoundError
	非 UTF-8 抛 UnicodeDecodeError TOML 解析失败抛 tomllib.TOMLDecodeError
	清单校验失败抛 pydantic.ValidationError
	"""
	
	plugin_root		= Path(root)
	manifest_toml	= plugin_root / "manifest.toml"
	
	# 校验 manifest.toml 文件路径
	if not manifest_toml.is_file():
		raise FileNotFoundError(f"{root} 没有 manifest.toml")
	
	# 读取 manifest.toml -> PluginManifest
	with open(manifest_toml, mode="rb") as file:
		manifest = PluginManifest.model_validate(tomllib.load(file))
	
	# 构建 Collection
	return Collection(root=root, config=config, manifest=manifest)
