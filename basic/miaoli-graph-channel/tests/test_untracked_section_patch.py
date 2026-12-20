from miaoli_graph_channel	import UntrackedSectionPatch

from langgraph.channels.base	import MISSING
from langgraph.errors			import EmptyChannelError

import pytest


def _make(key: str = "prompts") -> UntrackedSectionPatch:
	
	return UntrackedSectionPatch(dict, key)


def test_checkpoint_is_always_missing() -> None:
	
	"""不落盘通道的 checkpoint 始终是 MISSING"""
	
	channel = _make()
	assert channel.checkpoint() is MISSING
	
	channel.update([{"a": ("x", 1)}])
	assert channel.checkpoint() is MISSING


def test_get_and_update_work_in_memory() -> None:
	
	"""不落盘不影响内存中的读写与删除"""
	
	channel = _make()
	
	with pytest.raises(EmptyChannelError):
		channel.get()
	
	assert channel.update([{"a": ("x", 1)}]) is True
	assert channel.get() == {"a": ("x", 1)}
	assert channel.update([{"a": None}]) is True
	assert channel.get() == {}


def test_update_empty_sequence_on_fresh_channel() -> None:
	
	"""未初始化时收到空增量不算变化，仍保持 MISSING"""
	
	channel = _make()
	
	assert channel.update([]) is False
	assert channel.is_available() is False


def test_copy_keeps_value_and_type() -> None:
	
	"""copy 保留类型和值，且与原通道互相独立"""
	
	channel = _make()
	channel.update([{"a": ("x", 1)}])
	
	copied = channel.copy()
	
	assert type(copied) is UntrackedSectionPatch
	assert copied.get() == {"a": ("x", 1)}
	
	copied.update([{"a": ("y", 2)}])
	assert channel.get() == {"a": ("x", 1)}
	assert copied.get() == {"a": ("y", 2)}


def test_from_checkpoint_keeps_subclass() -> None:
	
	"""from_checkpoint 返回子类实例；传入 MISSING 得到空通道"""
	
	channel = _make()
	restored = channel.from_checkpoint({"a": ("x", 1)})
	
	assert type(restored) is UntrackedSectionPatch
	assert restored.get() == {"a": ("x", 1)}
	
	empty = channel.from_checkpoint(MISSING)
	assert empty.is_available() is False
