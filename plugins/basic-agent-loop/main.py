from .core.events			import (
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
from .core.state			import AgentLoopState
from .runtimes.checkpointer	import resolve_checkpointer

from miaoli_plugin					import BasePlugin
from miaoli_pipeline				import GraphPipeline
from miaoli_pipeline.graph_pipeline	import Function

from langchain_core.messages	import BaseMessage
from langgraph.checkpoint.base	import BaseCheckpointSaver

from typing	import Callable, List, Optional


SERVICE_NAME = "basic_agent_loop.loop"


class BasicAgentLoop(BasePlugin):
	
	"""
	基础 agent 循环插件。
	
	onload 时构建并编译一张包含 8 个循环事件的 GraphPipeline，
	然后把自身作为服务 basic_agent_loop.loop 提供给其他插件。
	其他插件可通过 require("basic_agent_loop.loop", check=True) 拿到本实例，
	再调用 register_node 注册事件处理器、调用 run_graph 跑图。
	"""
	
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
	
	def __init__(self) -> None:
		
		# 框架在 __init__ 之后才注入 root / config / context / manifest
		self._pipeline			: Optional[GraphPipeline]		= None
		self._checkpointer		: Optional[BaseCheckpointSaver]	= None
	
	async def onload(self) -> None:
		
		# 先解析配置（可能失败），再构建图；provide 放最后，确保服务只在图就绪后对外可见
		checkpointer	= resolve_checkpointer(self.config)
		pipeline		= GraphPipeline(AgentLoopState)
		pipeline.wire(list(GRAPH_EVENTS))
		pipeline.compile(checkpointer=checkpointer)
		
		self._checkpointer	= checkpointer
		self._pipeline		= pipeline
		
		self.context.provide(SERVICE_NAME, self)
	
	async def unload(self) -> None:
		
		# 图本身没有需要关闭的资源；宿主传入的 checkpointer 由宿主负责
		self._pipeline		= None
		self._checkpointer	= None
	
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
		
		return self._require_pipeline().register_node(
			event=event, func=func, priority=priority)
	
	async def run_graph(
		self,
		messages	: List[BaseMessage],
		thread_id	: str,
	) -> List[BaseMessage]:
		
		"""
		以 messages 为输入跑一遍图 返回跑完后的消息列表。
		thread_id 用于 checkpointer 恢复/保存该会话的状态。
		"""
		
		pipeline	= self._require_pipeline()
		state		= await pipeline.ainvoke(
			{"messages": list(messages)},
			thread_id=thread_id,
			context=None,
		)
		
		return state["messages"]
	
	def _require_pipeline(self) -> GraphPipeline:
		
		"""取已构建的管线 未加载时给出明确报错。"""
		
		if self._pipeline is None:
			raise RuntimeError(
				"basic_agent_loop 尚未加载（或已卸载），无法使用 register_node / run_graph"
			)
		
		return self._pipeline
