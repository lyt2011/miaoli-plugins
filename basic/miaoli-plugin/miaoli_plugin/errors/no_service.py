class NoServiceError(RuntimeError):
	
	def __init__(self, name: str) -> None:
		
		self.name = name
		
		super().__init__(f"服务不存在: {name}")
