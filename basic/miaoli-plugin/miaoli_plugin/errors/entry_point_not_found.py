class EntryPointNotFound(RuntimeError):
	
	def __init__(self, path: str, package_name: str, entry_module: str, entry_cls: str) -> None:
		
		self.path			= path
		self.package_name	= package_name
		self.entry_module	= entry_module
		self.entry_cls		= entry_cls
	
		super().__init__(f"找不到 {package_name}({path}) 的入口点 {entry_module}:{entry_cls}")
	
