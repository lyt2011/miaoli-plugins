from pydantic	import BaseModel, Field, model_validator

from typing	import Self, Set


class PluginService(BaseModel):
	
	"""插件服务声明"""
	
	require	: Set[str]	= Field(default_factory=set, description="插件需要的服务名")
	provide	: Set[str]	= Field(default_factory=set, description="插件提供的服务名")
	
	@model_validator(mode="after")
	def check_services(self) -> Self:
		
		"""
		校验 require 与 provide 不能有同名服务 也不能有空服务名
		同名服务自己需要自己提供 无法确定加载顺序 直接报错
		"""
		
		overlap = self.require & self.provide
		if overlap:
			raise ValueError(f"service.require 与 service.provide 不能有同名服务: {overlap}")
		
		if "" in self.require or "" in self.provide:
			raise ValueError("service.require 与 service.provide 不能包含空服务名")
		
		return self
