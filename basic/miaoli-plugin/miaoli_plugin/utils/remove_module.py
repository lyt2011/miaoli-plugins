import sys


def remove_module(name: str) -> None:
	
	"""从 sys.modules 移除 name 及其子模块"""
	
	for key in tuple(sys.modules):
		if key.startswith(f"{name}.") or key == name:
			sys.modules.pop(key, None)
			
	return None
