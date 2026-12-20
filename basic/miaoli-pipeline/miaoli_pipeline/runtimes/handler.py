from dataclasses	import dataclass, field
from inspect		import Parameter, signature
from typing			import Any, Awaitable, Callable


INJECTABLE_PARAMETERS: tuple[str, ...] = ("state", "context", "thread_id")


def resolve_injected(function: Callable[..., Any]) -> tuple[str, ...]:
	
	"""
	检查处理器函数签名，返回需要按关键字注入的参数名
	
	契约：
	- 只注入函数显式声明的 state / context / thread_id（按声明顺序，以关键字参数传入）
	- 其他参数必须带默认值，否则注册时抛 TypeError
	- state / context / thread_id 不能声明为位置专用参数（/）
	- *args / **kwargs 不参与注入
	"""
	
	try:
		parameters = signature(function).parameters
	except (TypeError, ValueError) as error:
		raise TypeError(f"无法读取处理器签名: {function!r}") from error
	
	injected: list[str] = []
	
	for name, parameter in parameters.items():
		
		if parameter.kind in (Parameter.VAR_POSITIONAL, Parameter.VAR_KEYWORD):
			continue
		
		if name in INJECTABLE_PARAMETERS:
			
			if parameter.kind is Parameter.POSITIONAL_ONLY:
				raise TypeError(
					f"处理器参数 {name!r} 不能是位置专用参数（/）：注入按关键字传入"
				)
			
			injected.append(name)
			continue
		
		if parameter.default is Parameter.empty:
			raise TypeError(
				f"处理器参数 {name!r} 无法注入：只支持 {' / '.join(INJECTABLE_PARAMETERS)}，"
				"其他参数必须带默认值"
			)
	
	return tuple(injected)


@dataclass
class Handler:
	
	"""一个已注册的事件处理器：优先级 + 可调用对象 + 需要注入的参数名"""
	
	event	: str
	priority: int
	function: Callable[..., Awaitable[Any]]
	injected: tuple[str, ...] = field(default_factory=tuple)
