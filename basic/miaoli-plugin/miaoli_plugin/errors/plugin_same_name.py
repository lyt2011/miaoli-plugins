class PluginSameNameError(RuntimeError):
	
	def __init__(self, name: str) -> None:
		
		self.name = name
		
		super().__init__(f"插件重名: {name}")
	
