import sys


def remove_package(name: str) -> None:
	
	"""清理 sys.modules 对于 name 的引用"""
	
	for pname in tuple(sys.modules):
		if pname.startswith(f"{name}.") or pname == name:
			sys.modules.pop(pname, None)
			
	return None
