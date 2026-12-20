from langgraph.checkpoint.base		import BaseCheckpointSaver
from langgraph.checkpoint.memory	import InMemorySaver

from typing	import Any, Dict


def resolve_checkpointer(config: Dict[str, Any]) -> BaseCheckpointSaver:
	
	"""
	从插件配置解析 checkpointer。
	config 没有 checkpointer 键（或值为 None）时使用 InMemorySaver；
	传入对象必须是 BaseCheckpointSaver 子类实例，由宿主负责其生命周期。
	"""
	
	checkpointer = config.get("checkpointer")
	
	if checkpointer is None:
		return InMemorySaver()
	
	if not isinstance(checkpointer, BaseCheckpointSaver):
		raise TypeError(
			f"config.checkpointer 必须是 BaseCheckpointSaver 实例，"
			f"当前是 {type(checkpointer).__name__}"
		)
	
	return checkpointer
