from pydantic	import BaseModel, DirectoryPath, Field

from typing	import Any, Dict


class PluginContext(BaseModel):

	enabled	: bool = Field(..., description="是否启用插件")
	
	path	: DirectoryPath		= Field(..., description="插件路径")
	config	: Dict[str, Any]	= Field(default_factory=dict, description="插件配置")
	
