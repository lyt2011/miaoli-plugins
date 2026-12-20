from langchain_core.messages	import BaseMessage
from langgraph.graph.message	import add_messages

from typing	import Annotated, List, TypedDict


class AgentLoopState(TypedDict):
	
	"""agent 循环图的状态：目前只暴露 messages 通道。"""
	
	messages: Annotated[List[BaseMessage], add_messages]
