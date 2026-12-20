from langchain_core.runnables	import RunnableConfig

from langgraph.checkpoint.base	import (
	BaseCheckpointSaver,
	ChannelVersions,
	Checkpoint,
	CheckpointMetadata,
	CheckpointTuple,
)

from copy	import copy
from abc	import ABC, abstractmethod
from typing	import Any, AsyncIterator, Collection, Iterator, Mapping, Optional, Self, Sequence


class BaseSaverAdapter(ABC, BaseCheckpointSaver):
	"""
	检查点适配器基类
	把 BaseCheckpointSaver 的读写方法委托给内部的 inner saver，
	只额外提供统一的 connect / close 生命周期接口。
	"""
	
	def __init__(self, inner: BaseCheckpointSaver) -> None:
		"""保存内层 saver；connect 创建的实例拥有底层资源"""
		
		super().__init__(serde=inner.serde)
		self.inner			= inner
		self._owns_resource	= True
	
	@property
	def config_specs(self) -> list:
		"""直接返回内层 saver 的配置项列表"""
		
		return self.inner.config_specs
	
	def get_next_version(self, current: Any, channel: None) -> Any:
		"""委托内层 saver 生成下一个通道版本号"""
		
		return self.inner.get_next_version(current, channel)
	
	def get_delta_channel_history(self, *, config: RunnableConfig, channels: Sequence[str]) -> Mapping[str, Any]:
		"""委托内层 saver 读取 DeltaChannel 的通道历史"""
		
		return self.inner.get_delta_channel_history(config=config, channels=channels)
	
	def with_allowlist(self, extra_allowlist: Collection[tuple[str, ...]]) -> BaseCheckpointSaver:
		"""
		返回带额外 msgpack allowlist 的浅克隆
		克隆只借用底层连接/池，不拥有资源：在克隆上调用 close 不会关闭原实例
		"""
		
		inner = self.inner.with_allowlist(extra_allowlist)
		if inner is self.inner:
			return self
		
		clone = copy(self)
		clone.inner				= inner
		clone.serde				= inner.serde
		clone._owns_resource	= False
		
		return clone
	
	def get_tuple(self, config: RunnableConfig) -> Optional[CheckpointTuple]:
		"""委托内层 saver 读取检查点元组"""
		
		return self.inner.get_tuple(config)
	
	def list(
		self,
		config	: Optional[RunnableConfig],
		*,
		filter	: Optional[dict[str, Any]]	= None,
		before	: Optional[RunnableConfig]	= None,
		limit	: Optional[int]				= None,
	) -> Iterator[CheckpointTuple]:
		"""委托内层 saver 遍历检查点元组"""
		
		return self.inner.list(config, filter=filter, before=before, limit=limit)
	
	def put(
		self,
		config		: RunnableConfig,
		checkpoint	: Checkpoint,
		metadata	: CheckpointMetadata,
		new_versions: ChannelVersions,
	) -> RunnableConfig:
		"""委托内层 saver 写入检查点"""
		
		return self.inner.put(config, checkpoint, metadata, new_versions)
	
	def put_writes(
		self,
		config		: RunnableConfig,
		writes		: Sequence[tuple[str, Any]],
		task_id		: str,
		task_path	: str = "",
	) -> None:
		"""委托内层 saver 写入待处理写入项"""
		
		return self.inner.put_writes(config, writes, task_id, task_path)
	
	def delete_thread(self, thread_id: str) -> None:
		"""委托内层 saver 删除线程的全部检查点"""
		
		return self.inner.delete_thread(thread_id)
	
	def delete_for_runs(self, run_ids: Sequence[str]) -> None:
		"""委托内层 saver 按运行 ID 删除检查点"""
		
		return self.inner.delete_for_runs(run_ids)
	
	def copy_thread(self, source_thread_id: str, target_thread_id: str) -> None:
		"""委托内层 saver 复制线程"""
		
		return self.inner.copy_thread(source_thread_id, target_thread_id)
	
	def prune(self, thread_ids: Sequence[str], *, strategy: str = "keep_latest") -> None:
		"""委托内层 saver 清理线程检查点"""
		
		return self.inner.prune(thread_ids, strategy=strategy)
	
	async def aget_tuple(self, config: RunnableConfig) -> Optional[CheckpointTuple]:
		"""异步委托内层 saver 读取检查点元组"""
		
		return await self.inner.aget_tuple(config)
	
	async def alist(
		self,
		config	: Optional[RunnableConfig],
		*,
		filter	: Optional[dict[str, Any]] = None,
		before	: Optional[RunnableConfig] = None,
		limit	: Optional[int] = None,
	) -> AsyncIterator[CheckpointTuple]:
		"""异步委托内层 saver 遍历检查点元组"""
		
		async for checkpoint_tuple in self.inner.alist(config, filter=filter, before=before, limit=limit):
			yield checkpoint_tuple
	
	async def aget_delta_channel_history(
		self,
		*,
		config	: RunnableConfig,
		channels: Sequence[str],
	) -> Mapping[str, Any]:
		"""异步委托内层 saver 读取 DeltaChannel 的通道历史"""
		
		return await self.inner.aget_delta_channel_history(config=config, channels=channels)
	
	async def aput(
		self,
		config		: RunnableConfig,
		checkpoint	: Checkpoint,
		metadata	: CheckpointMetadata,
		new_versions: ChannelVersions,
	) -> RunnableConfig:
		"""异步委托内层 saver 写入检查点"""
		
		return await self.inner.aput(config, checkpoint, metadata, new_versions)
	
	async def aput_writes(
		self,
		config		: RunnableConfig,
		writes		: Sequence[tuple[str, Any]],
		task_id		: str,
		task_path	: str = "",
	) -> None:
		"""异步委托内层 saver 写入待处理写入项"""
		
		return await self.inner.aput_writes(config, writes, task_id, task_path)
	
	async def adelete_thread(self, thread_id: str) -> None:
		"""异步委托内层 saver 删除线程的全部检查点"""
		
		return await self.inner.adelete_thread(thread_id)
	
	async def adelete_for_runs(self, run_ids: Sequence[str]) -> None:
		"""异步委托内层 saver 按运行 ID 删除检查点"""
		
		return await self.inner.adelete_for_runs(run_ids)
	
	async def acopy_thread(self, source_thread_id: str, target_thread_id: str) -> None:
		"""异步委托内层 saver 复制线程"""
		
		return await self.inner.acopy_thread(source_thread_id, target_thread_id)
	
	async def aprune(self, thread_ids: Sequence[str], *, strategy: str = "keep_latest") -> None:
		"""异步委托内层 saver 清理线程检查点"""
		
		return await self.inner.aprune(thread_ids, strategy=strategy)
	
	@classmethod
	@abstractmethod
	async def connect(cls, connect_to: str, **kwargs: Any) -> Self:
		"""连接底层检查点存储并返回适配器实例"""
		...
	
	@abstractmethod
	async def close(self) -> None:
		"""释放底层资源；只对拥有资源的实例生效"""
		...
