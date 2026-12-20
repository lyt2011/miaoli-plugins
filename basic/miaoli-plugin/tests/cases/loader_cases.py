from pathlib	import Path
from typing		import Any, Dict, Iterable, Tuple


# 插件模板 名字 -> (onload 体, unload 体, __init__.py 内容, mpm 依赖)
plugin_data: Dict[str, Tuple[str, str, str, Tuple[str, ...]]] = {
	
	"plain":		("pass", "pass", "", ()),
	"onload_bad":	("raise RuntimeError(\"onload boom\")", "pass", "", ()),
	"unload_bad":	("pass", "raise RuntimeError(\"unload boom\")", "", ()),
	"no_entry":		("pass", "pass", "", ()),
	
}


def write_plugin(
	root		: Path,
	name		: str,
	onload		: str = "pass",
	unload		: str = "pass",
	init		: str = "",
	mpm			: Iterable[str] = (),
	require		: Iterable[str] = (),
	provide		: Iterable[str] = (),
	entry		: str = "main:P",
	entry_body	: str | None = None,
) -> Path:
	
	"""在 root 下造一个插件包 返回插件目录"""
	
	plugin_root = Path(root) / name
	plugin_root.mkdir(parents=True, exist_ok=True)
	
	mpm_list		= ", ".join(f"\"{dep}\"" for dep in mpm)
	require_list	= ", ".join(f"\"{service}\"" for service in require)
	provide_list	= ", ".join(f"\"{service}\"" for service in provide)
	
	(plugin_root / "manifest.toml").write_text(
		f"entry = \"{entry}\"\n"
		f"[metadata]\n"
		f"name = \"{name}\"\n"
		f"version = \"0.1.0\"\n"
		f"[dependence]\n"
		f"pip = []\n"
		f"mpm = [{mpm_list}]\n"
		f"[service]\n"
		f"require = [{require_list}]\n"
		f"provide = [{provide_list}]\n",
		encoding="utf-8",
	)
	
	(plugin_root / "__init__.py").write_text(init, encoding="utf-8")
	
	if entry_body is None:
		entry_body = (
			"from miaoli_plugin import BasePlugin\n"
			"\n"
			"\n"
			"class P(BasePlugin):\n"
			"\n"
			"\tasync def onload(self) -> None:\n"
			f"\t\t{onload}\n"
			"\n"
			"\tasync def unload(self) -> None:\n"
			f"\t\t{unload}\n"
		)
	
	(plugin_root / "main.py").write_text(entry_body, encoding="utf-8")
	
	return plugin_root


def make_plugins(*plugin_roots: Path, config: Dict[str, Any] | None = None) -> Dict[str, Dict[str, Any]]:
	
	"""把若干个插件目录拼成 load_all 用的 path -> config 映射表"""
	
	return {str(root): ({} if config is None else config) for root in plugin_roots}
