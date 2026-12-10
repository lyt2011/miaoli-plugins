class PluginSameNameError(RuntimeError):
	
	"""同一批插件里出现重名 (tpsort_collections 判重)"""
	
	def __init__(self, name: str) -> None:
		
		self.name = name
		
		super().__init__(f"插件重名: {name}")
	
