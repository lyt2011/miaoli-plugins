from .core					import Agent, AgentState, SERVICE_NAME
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
from .runtimes.checkpointer	import resolve_checkpointer

from miaoli_plugin		import BasePlugin
from miaoli_pipeline	import GraphPipeline

from langgraph.checkpoint.base	import BaseCheckpointSaver

from typing	import Optional


class BasicAgent(BasePlugin):
	
	"""
	基础 agent 插件。
	
		onload 时构建并编译一张包含 8 个循环事件的 GraphPipeline，
		再创建独立的 Agent 服务对象（持有 PluginContext）并注册为服务 agent。
		其他插件可通过 require("agent", check=True) 拿到 Agent，
		再调用 register_node 注册事件处理器、调用 run_graph 跑图。
		run_graph 会从 PluginContext 取 tool 服务并传给处理器。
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
	
	_pipeline		: Optional[GraphPipeline]
	_checkpointer	: Optional[BaseCheckpointSaver]
	_agent			: Optional[Agent]
	
	def __init__(self) -> None:
		
		# 框架在 __init__ 之后才注入 root / config / context / manifest
		self._pipeline		= None
		self._checkpointer	= None
		self._agent			= None
	
	async def onload(self) -> None:
		
		# 先解析配置（可能失败），再构建图；provide 放最后，确保服务只在图就绪后对外可见
		checkpointer	= resolve_checkpointer(self.config)
		pipeline		= GraphPipeline(AgentState)
		pipeline.wire(list(GRAPH_EVENTS))
		pipeline.compile(checkpointer=checkpointer)
		agent			= Agent(pipeline, self.context)
		
		self._checkpointer	= checkpointer
		self._pipeline		= pipeline
		self._agent			= agent
		
		self.context.provide(SERVICE_NAME, agent)
	
	async def unload(self) -> None:
		
		# 图本身没有需要关闭的资源；宿主传入的 checkpointer 由宿主负责
		self._agent			= None
		self._pipeline		= None
		self._checkpointer	= None
