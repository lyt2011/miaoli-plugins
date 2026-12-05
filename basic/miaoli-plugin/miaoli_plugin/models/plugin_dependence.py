from pydantic	import BaseModel, Field
from typing		import List


class PluginDependence(BaseModel):
	
	"""插件依赖"""
	
	pip	: List[str]	= Field(default_factory=list, description="pip 依赖")
	mpm	: List[str]	= Field(default_factory=list, description="miaoli-plugin 依赖")
