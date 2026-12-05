from pydantic	import BaseModel, Field


class PluginEntry(BaseModel):
	
	entry_cls	: str	= Field(..., description="目标指向类 直接写类名")
	entry_module: str	= Field(..., description="点号分割模块 目标指向模块")
