from pydantic	import BaseModel, Field

from typing	import Optional


class PluginMetadata(BaseModel):
	
	"""插件元数据"""
	
	name		: str			= Field(..., description="插件名")
	version		: str			= Field(..., description="插件版本")
	author		: Optional[str]	= Field(default=None, description="插件作者")
	description	: Optional[str]	= Field(default=None, description="插件描述")
