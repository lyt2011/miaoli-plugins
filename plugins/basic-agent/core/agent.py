from .events	import (
	GRAPH_EVENTS,
	ON_AFTER_REQUEST,
	ON_AGENT_END,
	ON_AGENT_START,
	ON_BEFORE_REQUEST,
	ON_REQUEST,
	ON_TOOL_CALLING,
	ON_TURN_END,
	ON_TURN_START,
)

from miaoli_pipeline				import GraphPipeline
from miaoli_pipeline.graph_pipeline	import Function
from miaoli_plugin					import PluginContext

from langchain_core.messages	import BaseMessage

from typing	import Callable, List


SERVICE_NAME = "agent"


class Agent:
	
	"""独立的 Agent 服务对象：注册循环节点并跑图（依赖 tool 服务）。"""
	
	ON_AGENT_START		= ON_AGENT_START
	ON_TURN_START		= ON_TURN_START
	ON_BEFORE_REQUEST	= ON_BEFORE_REQUEST
	ON_REQUEST			= ON_REQUEST
	ON_AFTER_REQUEST	= ON_AFTER_REQUEST
	ON_TOOL_CALLING		= ON_TOOL_CALLING
	ON_TURN_END			= ON_TURN_END
	ON_AGENT_END		= ON_AGENT_END
	GRAPH_EVENTS		= GRAPH_EVENTS
	SERVICE_NAME		= SERVICE_NAME
	
	def __init__(self, pipeline: GraphPipeline, context: PluginContext) -> None:
		self._pipeline	= pipeline
		self._context	= context
	
	def register_node(
		self,
		event	: str,
		func	: Function,
		priority: int = 0,
	) -> Callable[[], None]:
		
		"""
		注册事件处理器 返回撤销函数（与 miaoli_pipeline.GraphPipeline.register_node 同签名）。
		事件必须是 GRAPH_EVENTS 里的字符串，未知事件直接抛 ValueError。
		处理器按签名按需注入 state / context / thread_id（声明哪个注入哪个）。
		"""
		
		if event not in GRAPH_EVENTS:
			raise ValueError(
				f"未知的循环事件: {event!r}；可用事件: {GRAPH_EVENTS}"
			)
		
		return self._pipeline.register_node(
			event=event, func=func, priority=priority)
	
	async def run_graph(
		self,
		messages	: List[BaseMessage],
		thread_id	: str,
	) -> List[BaseMessage]:
		
		"""
		以 messages 为输入跑一遍图 返回跑完后的消息列表。
		thread_id 用于 checkpointer 恢复/保存该会话的状态。
		跑图时从 PluginContext 取 tool 服务（ToolList，List[BaseTool]），
		并以 context={"tool": tools} 传给处理器。
		"""
		
		tools = self._context.require("tool", check=True)
		
		state = await self._pipeline.ainvoke(
			{"messages": list(messages)},
			thread_id=thread_id,
			context={"tool": tools},
		)
		
		return state["messages"]
