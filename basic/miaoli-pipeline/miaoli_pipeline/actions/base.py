from typing	import Optional


class BaseNodeAction:
	
	"""节点 action 基类：所有 action 都能携带一份增量"""
	
	def __init__(self, *, updates: Optional[dict] = None) -> None:
		self.updates = updates
