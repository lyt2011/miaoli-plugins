from .plugin_metadata	import PluginMetadata
from .plugin_dependence	import PluginDependence
from .plugin_entry		import PluginEntry

from pydantic	import BaseModel, Field


class PluginManifest(BaseModel):
	
	"""插件自身清单"""
	
	metadata	: PluginMetadata	= Field(..., description="插件元数据")
	dependence	: PluginDependence	= Field(..., description="插件依赖")
	entry		: PluginEntry		= Field(..., description="插件入口")
		
