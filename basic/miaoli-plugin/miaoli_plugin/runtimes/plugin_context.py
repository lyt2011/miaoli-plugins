from ..types	import Disposer

from dataclasses	import dataclass, field
from pathlib		import Path
from typing			import Any, Dict, List, Optional


@dataclass
class PluginContext:
	
	"""插件运行时的上下文"""
	
	root		: Path						= field() # 插件根目录
	config		: Dict[str, Any]			= field(default_factory=dict)
	disposers	: List[Disposer]			= field(default_factory=list)
	extra		: Optional[Dict[str, Any]]	= field(default=None)
	
	
	def __getattr__(self, name: str) -> Any:
			
		"""
		兜底从 self.extra 拿数据
		为插件提供 ctx.xxx 的便捷方法
		"""
		
		# 处理 dunder nane
		if name.startswith("__") and name.endswith("__"):
			raise AttributeError(f"不受理双下划线: {name}")
		
		# 安全获取 extra
		try: extra = object.__getattribute__(self, "extra")
		except AttributeError: extra = None
		
		# 没传extra/拿不到属性/不存在于字典 直接报错
		if not isinstance(extra, dict) or name not in extra:
			raise AttributeError(f"不能访问不存在的属性: {name}")
		
		return extra[name]