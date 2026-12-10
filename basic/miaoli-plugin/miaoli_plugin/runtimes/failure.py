from typing		import NamedTuple, Optional


class Failure(NamedTuple):
	
	"""
	单个插件的失败记录
	由 load_all / unload_all 返回
	"""
	
	name		: str
	root		: str
	reason		: str
	exception	: Optional[Exception] = None
