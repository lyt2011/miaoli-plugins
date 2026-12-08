from .types	import Disposer

from inspect	import isawaitable
from typing		import List, Tuple


class DisposerStack:
	
	"""
	disposer 清理栈
	提供方便/安全的 disposer 清理 同步异步混用
	"""
	
	_disposers: List[Disposer]
	
	
	def __init__(self) -> None:
		self._disposers = []
	
	@property
	def disposers(self) -> Tuple[Disposer, ...]:
		return tuple(self._disposers)
	
	def add(self, disposer: Disposer) -> Disposer:
		
		"""
		注册一个 disposer
		返回注销注册这个 disposer 的 disposer
		"""
		
		# 注册一个 disposer
		self._disposers.append(disposer)
		
		# 造一个 disposer 用于返回
		def cancel_add() -> None:
			if disposer in self._disposers:
				self._disposers.remove(disposer)
		
		return cancel_add
	
	async def aclose(self) -> None:
		
		"""
		逆序、安全地清理 disposers
		报错会在最后通过 ExceptionGroup 抛出 (如果有的话)
		"""
		
		# 期间发生的所有报错
		exceptions = []
		
		for disposer in reversed(self.disposers):
			
			# 直接调用 disposer 如果返回了协程则 await
			try:
				output = disposer()
				if isawaitable(output):
					await output
			
			except Exception as exc:
				exceptions.append(exc)
			
			# 如果有才清理 disposer
			if disposer in self._disposers:
				self._disposers.remove(disposer)
		
		# 如果有报错则使用 ExceptionGroup 合并抛出	
		if exceptions:
			raise ExceptionGroup("清理 disposer 途中发生错误", exceptions)
		
		return None
