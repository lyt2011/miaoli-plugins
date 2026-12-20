from ..errors		import NoServiceError, ServiceSameNameError
from ..sentinels	import NoService
from ..types		import Disposer

from dataclasses	import dataclass, field
from inspect		import isawaitable
from typing			import Any, Dict, List, Self


@dataclass(frozen=True) # frozen = True 是为了防止插件往实例乱挂东西
class PluginContext:
	
	"""
	插件运行时的上下文
	_host / _services / _disposers 归框架管理 只能原地修改 (下标 / append)
	重新绑定字段或往实例挂新属性会抛 FrozenInstanceError
	_host 是宿主注入的服务 约定只读 插件技术上能改但绕过框架后果自负
	_services 是插件自己 provide 的服务 由同一个 loader 的所有插件共享
	"""
	
	_host		: Dict[str, Any]	= field(default_factory=dict) # 宿主提供的服务 只读
	_services	: Dict[str, Any]	= field(default_factory=dict) # 插件之间的服务 可读可写
	_disposers	: List[Disposer]	= field(default_factory=list)
	
	@classmethod
	def shared(cls, host: Dict[str, Any], services: Dict[str, Any]) -> Self:
		
		"""
		构造一个引用外部共享字典的上下文
		只存引用不拷贝 外部原地改字典对 context 生效
		用于 load_all 让所有插件共享同一份宿主服务表与插件服务表
		"""
		
		return cls(_host=host, _services=services)
	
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
		提供一个服务 写进 self._services (插件表 不污染宿主表)
		两张表都查重 撞了抛 ServiceSameNameError (source 标明撞的是 host 还是 plugin)
		自动挂一个 disposer 到 self._disposers 且不可撤销
		返回 None
		"""
		
		# 判重名 直接报错而不是静默覆盖
		if name in self._host:
			raise ServiceSameNameError(name=name, source="host")
		if name in self._services:
			raise ServiceSameNameError(name=name, source="plugin")
		
		# 先挂服务 写到 _services 避免污染宿主服务字典
		self._services[name] = value
		
		# 需要单独写函数 不然 lambda 会返回 Any 不符合语义
		def disposer() -> None:
			self._services.pop(name, None)
		
		# 走同一个入口点 不返回 disposer
		# provide 的东西禁止撤销
		self.add_disposer(disposer)
	
	def require(self, name: str, check: bool) -> Any:
		
		"""
		获取一个服务 先查插件表再查宿主表 (两张表不会同名 因为 provide 查重)
		check 假时缺服务返回 NoService 哨兵 check 真时缺服务抛 NoServiceError
		值为 None 的服务按存在处理 原样返回
		"""
		
		# 从宿主或内网获取服务 顺序不重要 已去重
		if name in self._services:
			return self._services[name]
		if name in self._host:
			return self._host[name]
		
		if not check:
			return NoService
		
		raise NoServiceError(name=name)
	
	async def _run_disposers(self) -> List[Exception]:
		
		"""
		逆序执行并移除全部 disposer 同步异步混用 按返回值 isawaitable 判断
		捕获到的 Exception 放进列表返回 不抛出 取消等 BaseException 照样中断
		加载失败后的清理与 __unload__ 共用这一份逻辑
		"""
		
		exceptions: List[Exception] = []
		
		for disposer in reversed(self._disposers):
			try:
				output = disposer()
				if isawaitable(output):
					await output
			except Exception as exc:
				exceptions.append(exc)
			
			if disposer in self._disposers:
				self._disposers.remove(disposer)
		
		return exceptions
