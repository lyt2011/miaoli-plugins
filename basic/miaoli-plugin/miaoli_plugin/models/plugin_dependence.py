from pydantic	import BaseModel, Field
from typing		import Set


class PluginDependence(BaseModel):
	
	"""插件依赖"""
	
	pip: Set[str]	= Field(default_factory=set, description="pip 依赖")
	mpm: Set[str]	= Field(default_factory=set, description="miaoli-plugin 依赖")
