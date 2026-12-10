class ServiceSameNameError(RuntimeError):
	
	"""provide 注册服务时服务名已被占用"""
	
	def __init__(self, name: str) -> None:
		
		self.name = name
		
		super().__init__(f"服务重名: {name}")
