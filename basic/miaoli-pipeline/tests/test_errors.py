def test_pipeline_aborted() -> None:
	
	"""图管线主动中断错误测试"""
	
	from miaoli_pipeline.errors	import PipelineAborted
	
	reason		= "我是原因"
	exception	= PipelineAborted(reason=reason)
	
	assert hasattr(exception, "reason")
	assert exception.reason == reason
