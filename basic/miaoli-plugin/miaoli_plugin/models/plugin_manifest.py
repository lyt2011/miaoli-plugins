from .plugin_metadata	import PluginMetadata
from .plugin_dependence	import PluginDependence
from .plugin_service	import PluginService

from pydantic	import BaseModel, Field, model_validator

from typing	import Self

import re


ENTRY_POINT_PATTERN = re.compile(
	r"(?P<module>\w+(?:\.\w+)*)\s*"
	r"(?::\s*(?P<attr>\w+))?\s*$"
)


class PluginManifest(BaseModel):
	
	"""插件自身清单"""
	
	entry		: str				= Field(..., description="插件入口点")
	metadata	: PluginMetadata	= Field(..., description="插件元数据")
	dependence	: PluginDependence	= Field(..., description="插件依赖 包括 pip 与 mpm")
	service		: PluginService		= Field(..., description="插件服务声明 包括 require 与 provide")
	
	@property
	def module(self) -> str:
		
		"""entry 里的模块路径部分"""
		
		return ENTRY_POINT_PATTERN.fullmatch(self.entry)["module"]
	
	@property
	def attr(self) -> str:
		
		"""entry 里的类名部分"""
		
		return ENTRY_POINT_PATTERN.fullmatch(self.entry)["attr"]
		
	@model_validator(mode="after")
	def check_entry_format(self) -> Self:
		
		"""
		校验 entry 必须是 模块路径:类名
		匹配失败抛 ValueError 无法匹配 entry 入口点
		匹配但缺类名抛 ValueError entry 必须带有 attr
		"""
		
		matched = ENTRY_POINT_PATTERN.fullmatch(self.entry)
		
		if matched is None:
			raise ValueError("无法匹配 entry 入口点")
		
		if matched["attr"] is None:
			raise ValueError("entry 必须带有 attr")
		
		return self
