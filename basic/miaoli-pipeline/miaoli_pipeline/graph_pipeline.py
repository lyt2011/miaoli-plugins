from .runtimes	import Handler, resolve_injected
from .errors	import PipelineAborted
from .actions	import Continue, Goto, Abort, BaseNodeAction, Overwrite
from .utils		import merge_into_state, merge_into_updates

from langgraph.types			import Command
from langgraph.runtime			import Runtime
from langgraph.errors			import GraphBubbleUp
from langgraph.graph			import StateGraph, START
from langgraph.graph.state		import CompiledStateGraph
from langgraph.checkpoint.base	import BaseCheckpointSaver
from langgraph.typing			import StateT, ContextT, InputT, OutputT

from langchain_core.runnables	import RunnableConfig

from typing	import Callable, Awaitable, Dict, List, Any, Generic, Optional, Sequence, Union

import logging


LOGGER = logging.getLogger("GraphPipeline")


# 处理器的返回值：Action / 纯增量 dict / None（无操作）
ActionResult		= Optional[Union[BaseNodeAction, Dict[str, Any]]]
DispatchResult_		= Union[Dict[str, Any], Command]
# 处理器函数：按签名按需注入 state / context / thread_id（见 runtimes.resolve_injected）
Function			= Callable[..., Awaitable[ActionResult]]
StateGraph_			= StateGraph[StateT, ContextT, InputT, OutputT]
CompiledStateGraph_	= CompiledStateGraph[StateT, ContextT, InputT, OutputT]


def _to_graph_updates(updates: Dict[str, Any]) -> Dict[str, Any]:
	"""把本包的 Overwrite 转成 langgraph 通道认识的覆盖标记"""
	
	return {
		key: ({"__overwrite__": value.value} if isinstance(value, Overwrite) else value)
		for key, value in updates.items()
	}


class GraphPipeline(Generic[StateT, ContextT, InputT, OutputT]):
	
	"""
	按优先级分发事件处理器的图管线
	
	每个事件（event）在图里对应一个节点，节点内部按 priority 降序依次调用该事件的处理器，
	把它们的返回值折叠成一份增量交给 langgraph 落盘。
	
	事件名由调用方通过 wire(events) 传入 —— 本包不预设任何业务事件。
	"""
	
	def __init__(
		self,
		state_schema	: type[StateT],
		context_schema	: Optional[type[ContextT]]	= None,
		*,
		input_schema	: Optional[type[InputT]]	= None,
		output_schema	: Optional[type[OutputT]]	= None,
	) -> None:
		
		self.handlers: List[Handler]	= []
		self._wired: bool				= False
		
		self._graph: StateGraph_ = StateGraph(
			state_schema,
			context_schema,
			input_schema	= input_schema,
			output_schema	= output_schema,
		)
		self._app: Optional[CompiledStateGraph_] = None
	
	async def ainvoke(self, input: Union[InputT, Command], thread_id: str, *, context: Optional[ContextT]) -> Dict[str, Any]:
		
		"""运行图 必须先 compile()；context 是必填关键字参数（可以是 None）"""
		
		if self._app is None:
			raise RuntimeError("GraphPipeline 尚未编译：请先调用 compile() 再调用 ainvoke()")
		
		return await self._app.ainvoke(input, {"configurable": {"thread_id": thread_id}}, context=context)
	
	def wire(self, events: Sequence[str]) -> None:
		
		"""
		把事件节点和入口边一次性挂进图
		events 的顺序即图里节点的声明顺序，**第一个事件是 START 的落点**
		
		wire 只能调用一次，事件名不能重复；重复调用或重名直接抛错
		"""
		
		if self._wired:
			raise RuntimeError("wire() 只能调用一次")
		
		events = list(events)
		
		if not events:
			raise ValueError("events 不能为空：至少需要一个事件作为图入口")
		
		duplicates = [event for event in dict.fromkeys(events) if events.count(event) > 1]
		if duplicates:
			raise ValueError(f"events 里有重复的事件名: {duplicates}")
		
		for event in events:
			self._graph.add_node(event, self.bind(event))
		
		# 入口
		self._graph.add_edge(START, events[0])
		self._wired = True
	
	def compile(self, checkpointer: Optional[BaseCheckpointSaver] = None) -> None:
		self._app = self._graph.compile(checkpointer=checkpointer)
	
	def bind(self, event: str) -> Function:
		
		"""封装处理函数 闭包传参"""
		
		async def _node(state: StateT, runtime: Runtime[ContextT], config: RunnableConfig) -> DispatchResult_:
			thread_id = config["configurable"]["thread_id"]
			return await self._dispatch(event, state=state, runtime=runtime, thread_id=thread_id)
		
		_node.__name__ = event
		
		return _node
	
	def register_node(self, event: str, func: Function, priority: int = 0) -> Callable[[], None]:
		
		"""
		注册事件处理器 不会去重也没必要去重
		
		处理器按函数签名按需注入 state / context / thread_id（参数名固定，声明哪个注入哪个，
		其余参数必须带默认值）；返回一个撤销函数
		"""
		
		handler = Handler(event=event, function=func, priority=priority, injected=resolve_injected(func))
		self.handlers.append(handler)
		
		def undo() -> None:
			if handler in self.handlers:
				self.handlers.remove(handler)
		
		return undo
	
	async def _dispatch(self, event: str, state: StateT, runtime: Runtime[ContextT], thread_id: str) -> DispatchResult_:
		
		"""按优先级执行该事件的全部处理器 返回本次累积的增量更新"""
		
		# 初始化节点视图与增量数据
		view	: Dict[str, Any] = merge_into_state(state, {}, self._graph.channels) # 保证他是一个字典
		updates	: Dict[str, Any] = {} # updates用于记录本次增量内容
		
		# 收集并排序处理器
		handlers = [handler for handler in self.handlers if handler.event == event]
		handlers = sorted(handlers, key=lambda h: h.priority, reverse=True)
		
		LOGGER.debug(f"收集到 {len(handlers)} 个 {event} 处理器")
		
		for handler in handlers:
			
			try:
				action = await self._call_handler(handler, state=view, context=runtime.context, thread_id=thread_id)
			
			except GraphBubbleUp:
				raise
			
			except Exception as e:
				name = getattr(handler.function, "__name__", type(handler.function).__name__)
				LOGGER.exception(f"{name} 出现错误 {type(e).__name__}: {e}")
				continue
			
			# 无操作
			if not action:
				continue
			
			# 对于字典或者带有 updates 属性的对象都可以合并
			delta = self._extract_delta(action)
			if delta is not None:
				updates	= merge_into_updates(updates, delta, self._graph.channels)
				view	= merge_into_state(state, updates, self._graph.channels)
			
			if isinstance(action, Continue):
				break
			
			elif isinstance(action, Goto):
				return Command(goto=action.goto, update=_to_graph_updates(updates))
			
			elif isinstance(action, Abort):
				raise PipelineAborted(reason=action.reason, updates=_to_graph_updates(updates))
			
			elif delta is None:
				LOGGER.error(f"未知的 Action: {type(action).__name__}")
		
		return _to_graph_updates(updates) # 仅返回本次dispatch产生的增量内容 让框架负责更新
	
	@staticmethod
	async def _call_handler(handler: Handler, *, state: Any, context: Any, thread_id: str) -> ActionResult:
		
		"""按 Handler.injected 里声明的参数名注入，没声明的参数不传"""
		
		values = {"state": state, "context": context, "thread_id": thread_id}
		kwargs = {name: values[name] for name in handler.injected}
		return await handler.function(**kwargs)
	
	@staticmethod
	def _extract_delta(action: Any) -> Optional[Dict[str, Any]]:
		
		"""取出 action 携带的增量：dict 本身，或带 dict 型 updates 属性的对象"""
		
		if isinstance(action, dict):
			return action
		
		updates = getattr(action, "updates", None)
		if isinstance(updates, dict):
			return updates
		
		return None
