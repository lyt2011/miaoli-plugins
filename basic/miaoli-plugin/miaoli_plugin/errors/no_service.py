class NoServiceError(RuntimeError):
	
	"""require 取服务时服务不存在且 check=True (强制要求存在)"""
	
	def __init__(self, name: str) -> None:
		
		self.name = name
		
		super().__init__(f"服务不存在: {name}")
