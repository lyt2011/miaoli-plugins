def test_pipeline_aborted() -> None:
	
	"""图管线主动中断错误测试"""
	
	from miaoli_pipeline.errors	import PipelineAborted
	
	reason		= "我是原因"
	exception	= PipelineAborted(reason=reason)
	
	assert hasattr(exception, "reason")
	assert exception.reason == reason
	assert exception.updates == {}


def test_pipeline_aborted_with_updates() -> None:
	
	"""PipelineAborted 携带中止前合并好的增量（复制一份，不共享入参）"""
	
	from miaoli_pipeline.errors	import PipelineAborted
	
	updates		= {"items": ["a"]}
	exception	= PipelineAborted(reason="stop", updates=updates)
	
	assert exception.reason == "stop"
	assert exception.updates == {"items": ["a"]}
	
	updates["other"] = 1
	assert "other" not in exception.updates
