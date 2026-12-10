class EntryPointNotFound(RuntimeError):
	
	"""插件入口点找不到或不是 BasePlugin 子类"""
	
	def __init__(self, path: str, name: str, entry: str) -> None:
		
		self.path	= path
		self.name	= name
		self.entry	= entry
	
		super().__init__(f"找不到 {name}({path}) 的入口点 {entry}")
	
