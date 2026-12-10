class NoServiceError(RuntimeError):
	
	"""require 取服务时服务不存在 (check=False)"""
	
	def __init__(self, name: str) -> None:
		
		self.name = name
		
		super().__init__(f"服务不存在: {name}")
