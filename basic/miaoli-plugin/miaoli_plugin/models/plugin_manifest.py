from .plugin_metadata	import PluginMetadata
from .plugin_dependence	import PluginDependence

from pydantic	import BaseModel, Field, model_validator

from typing	import Self

import re


ENTRY_POINT_PATTERN = re.compile(
    r'(?P<module>\w+(?:\.\w+)*)\s*'
    r'(?::\s*(?P<attr>\w+))?\s*$'
)


class PluginManifest(BaseModel):
	
	"""插件自身清单"""
	
	entry		: str				= Field(..., description="插件入口点")
	metadata	: PluginMetadata	= Field(..., description="插件元数据")
	dependence	: PluginDependence	= Field(..., description="插件依赖 包括 pip 与 mpm")
	
	@property
	def module(self) -> str:
		return ENTRY_POINT_PATTERN.fullmatch(self.entry)["module"]
	
	@property
	def attr(self) -> str:
		return ENTRY_POINT_PATTERN.fullmatch(self.entry)["attr"]
		
	@model_validator(mode="after")
	def check_entry_format(self) -> Self:
		
		"""检查入口点格式"""
		
		matched = ENTRY_POINT_PATTERN.fullmatch(self.entry)
		
		if matched is None:
			raise ValueError("无法匹配 entry 入口点")
		
		if matched["attr"] is None:
			raise ValueError("entry 必须带有 attr")
		
		return self
