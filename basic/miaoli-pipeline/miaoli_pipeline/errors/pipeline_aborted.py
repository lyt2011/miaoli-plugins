from langgraph.errors	import GraphBubbleUp

from typing	import Any, Mapping, Optional


class PipelineAborted(GraphBubbleUp):
	
	"""
	主动中止当前这一轮图运行
	
	updates 携带中止前同一事件里已累积的增量（通道格式，和节点正常返回的增量一致）；
	它不会自动写进检查点，调用方可以从异常上取出来自行处理（例如 aupdate_state）
	"""
	
	def __init__(self, reason: str = "", updates: Optional[Mapping[str, Any]] = None) -> None:
		
		self.reason						= reason
		self.updates: dict[str, Any]	= dict(updates) if updates else {}
		super().__init__(reason)
