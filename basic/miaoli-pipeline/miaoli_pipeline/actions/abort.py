from .base	import BaseNodeAction

from typing	import Optional

class Abort(BaseNodeAction):
	
	"""
	中止当前这一轮图运行
	管线会把它转成 PipelineAborted 抛出 该异常继承 GraphBubbleUp
	因此不会被 _dispatch 的 except Exception 吞掉 而是冒到 ainvoke 调用处
	
	updates 会和同一事件里前面处理器已累积的增量合并，
	随 PipelineAborted.updates 交给调用方（不会自动写入检查点）
	"""
	
	def __init__(
		self, *,
		reason	: str				= "null",
		updates	: Optional[dict]	= None,
	) -> None:
		
		super().__init__(updates=updates)
		self.reason	= reason or "null"
