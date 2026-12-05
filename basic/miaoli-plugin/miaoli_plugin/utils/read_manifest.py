from ..models	import PluginManifest

from pathlib	import Path

import tomllib


def read_manifest(package: str) -> PluginManifest:
	
	"""读包的 manifest.toml 返回 PluginManifest"""
	
	manifest_toml = Path(package) / "manifest.toml"
	
	# 清单不存在 直接报错
	if not manifest_toml.is_file():
		raise FileNotFoundError(f"找不到 manifest.toml: {package}")
	
	# 校验并返回 manifest.toml 二进制读取 编码由 tomllib 按规范处理
	with manifest_toml.open("rb") as manifest_data:
		manifest = PluginManifest.model_validate(tomllib.load(manifest_data))
	
	return manifest
