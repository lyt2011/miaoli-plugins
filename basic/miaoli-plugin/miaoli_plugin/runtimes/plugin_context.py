from ..errors		import NoServiceError, ServiceSameNameError
from ..sentinels	import NoService
from ..types		import Disposer

from dataclasses	import dataclass, field
from typing			import Any, Dict, List, Self


@dataclass(frozen=True) # frozen = True 是为了防止插件往实例乱挂东西
class PluginContext:
	
	"""
	插件运行时的上下文
	_services / _disposers 归框架管理 只能原地修改 (下标 / append)
	重新绑定字段或往实例挂新属性会抛 FrozenInstanceError
	"""
	
	_services	: Dict[str, Any]	= field(default_factory=dict)
	_disposers	: List[Disposer]	= field(default_factory=list)
	
	@classmethod
	def shared(cls, services: Dict[str, Any]) -> Self:
		
		"""
		构造一个 services 引用外部共享字典的上下文
		用于 load_all 让所有插件共享同一份服务注册表
		"""
		
		return cls(services)
	
	def add_disposer(self, disposer: Disposer) -> Disposer:
		
		"""
		追加一个 disposer 到 self._disposers 并返回一个撤销器
		调用返回的撤销器可提前把该 disposer 从列表移除
		"""
		
		self._disposers.append(disposer)
		
		def remove_disposer() -> None:
			if disposer in self._disposers:
				self._disposers.remove(disposer)
		
		return remove_disposer
	
	def provide(self, name: str, value: Any) -> None:
		
		"""
		提供一个服务 重名抛 ServiceSameNameError
		自动挂一个 disposer 到 self._disposers 且不可撤销
		返回 None
		"""
		
		# 判重名 直接报错而不是静默覆盖
		if name in self._services:
			raise ServiceSameNameError(name=name)
		
		# 先挂服务
		self._services[name] = value
		
		# 需要单独写函数 不然 lambda 会返回 Any 不符合语义
		def disposer() -> None:
			self._services.pop(name, None)
		
		# 走同一个入口点 不返回 disposer
		# provide 的东西禁止撤销
		self.add_disposer(disposer)
	
	def require(self, name: str, check: bool) -> Any:
		
		"""
		获取一个服务
		check=True 时缺服务返回 NoService 哨兵
		check=False 时缺服务抛 NoServiceError
		"""
		
		# 用 NoService 哨兵解决值为 None 误报错的问题
		value = self._services.get(name, NoService)
		if value is NoService and not check:
			raise NoServiceError(name=name)
		
		return value
