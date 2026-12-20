from miaoli_pipeline.actions	import Overwrite
from miaoli_pipeline.utils		import merge_into_state, merge_into_updates

from langgraph.channels.binop	import BinaryOperatorAggregate

from typing	import Any

import operator


def make_channels() -> dict[str, Any]:
	return {"items": BinaryOperatorAggregate(list, operator.add)}


def test_merge_into_state_plain_delta() -> None:
	
	"""普通增量走通道 reducer 叠加"""
	
	channels = make_channels()
	merged = merge_into_state({"items": ["a"]}, {"items": ["b"]}, channels)
	assert merged == {"items": ["a", "b"]}


def test_merge_into_state_overwrite_replaces() -> None:
	
	"""本地 Overwrite 绕过 reducer 直接替换"""
	
	channels = make_channels()
	merged = merge_into_state({"items": ["a"]}, {"items": Overwrite(["b"])}, channels)
	assert merged == {"items": ["b"]}


def test_merge_into_state_without_channel_direct_assign() -> None:
	
	"""没有通道的键直接赋值（Overwrite 也直接展开）"""
	
	channels = make_channels()
	assert merge_into_state({}, {"other": 1}, channels) == {"other": 1}
	assert merge_into_state({}, {"other": Overwrite(2)}, channels) == {"other": 2}


def test_merge_into_updates_folds_deltas() -> None:
	
	"""同一事件里多个处理器的普通增量折叠成一份"""
	
	channels = make_channels()
	merged = merge_into_updates({"items": ["a"]}, {"items": ["b"]}, channels)
	assert merged == {"items": ["a", "b"]}


def test_merge_into_updates_keeps_overwrite() -> None:
	
	"""新的 Overwrite 原样保留在增量里，交给图通道替换"""
	
	channels = make_channels()
	merged = merge_into_updates({}, {"items": Overwrite(["b"])}, channels)
	assert isinstance(merged["items"], Overwrite)
	assert merged["items"].value == ["b"]


def test_merge_into_updates_delta_after_overwrite() -> None:
	
	"""Overwrite 之后的新增量叠在替换值之上，仍包装成 Overwrite"""
	
	channels = make_channels()
	merged = merge_into_updates({"items": Overwrite(["a"])}, {"items": ["b"]}, channels)
	assert isinstance(merged["items"], Overwrite)
	assert merged["items"].value == ["a", "b"]


def test_merge_into_updates_overwrite_takes_over() -> None:
	
	"""后到的 Overwrite 直接接管，丢弃此前累积的增量"""
	
	channels = make_channels()
	merged = merge_into_updates({"items": Overwrite(["a"])}, {"items": Overwrite(["b"])}, channels)
	assert isinstance(merged["items"], Overwrite)
	assert merged["items"].value == ["b"]


def test_merge_into_updates_overwrite_on_empty() -> None:
	
	"""空累积上第一个 Overwrite 直接保留"""
	
	channels = make_channels()
	merged = merge_into_updates({}, {"items": Overwrite([])}, channels)
	assert isinstance(merged["items"], Overwrite)
	assert merged["items"].value == []


def test_merge_into_updates_without_channel_direct_assign() -> None:
	
	"""没有通道的键直接赋值"""
	
	channels = make_channels()
	merged = merge_into_updates({"other": 1}, {"other": 2}, channels)
	assert merged == {"other": 2}


def test_merge_into_state_missing_initial_value() -> None:
	
	"""初始值缺失时通道从 MISSING 起算"""
	
	channels = make_channels()
	merged = merge_into_state({}, {"items": ["a"]}, channels)
	assert merged == {"items": ["a"]}
