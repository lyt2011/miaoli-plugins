def test_handler() -> None:
	
	"""测试 Handler 的构建与属性声明"""
	
	from miaoli_pipeline.runtimes	import Handler
	
	
	assert "event" in Handler.__annotations__
	assert "priority" in Handler.__annotations__
	assert "function" in Handler.__annotations__
	
	Handler(event="a", priority=1, function=lambda: None)
