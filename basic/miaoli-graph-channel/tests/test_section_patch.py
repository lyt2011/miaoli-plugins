from miaoli_graph_channel			import SectionPatch
from miaoli_graph_channel._compat	import MISSING as PACKAGE_MISSING

from langgraph.channels.base	import MISSING
from langgraph.errors			import EmptyChannelError

from typing	import Any, Dict, Tuple

import pytest


def _make(typ: Any = dict, key: str = "prompts") -> SectionPatch:
	
	return SectionPatch(typ, key)


def test_missing_sentinel_is_langgraph_sentinel() -> None:
	
	"""包内使用的 MISSING 与 langgraph 自己的是同一个哨兵对象"""
	
	assert PACKAGE_MISSING is MISSING


@pytest.mark.parametrize("typ", [list, str, int, tuple, set, None, dict[str, str] | None])
def test_init_rejects_non_dict_type(typ: Any) -> None:
	
	"""构造时 typ 不是 dict 就抛 TypeError"""
	
	with pytest.raises(TypeError, match="通道只支持 dict 类型"):
		SectionPatch(typ)


@pytest.mark.parametrize("typ", [dict, dict[str, tuple[str, int]], Dict[str, Tuple[str, int]], Dict])
def test_init_accepts_dict_types(typ: Any) -> None:
	
	"""dict 以及带参数的 dict 写法都能构造，typ/key 原样保存"""
	
	channel = SectionPatch(typ, "prompts")
	
	assert channel.typ == typ
	assert channel.key == "prompts"


def test_initial_state_is_empty() -> None:
	
	"""从未更新过：get 抛 EmptyChannelError，checkpoint 返回 MISSING，is_available 为 False"""
	
	channel = _make()
	
	with pytest.raises(EmptyChannelError):
		channel.get()
	
	assert channel.checkpoint() is MISSING
	assert channel.is_available() is False


def test_update_merges_and_overwrites() -> None:
	
	"""update 按 key 合并，后写的覆盖先写的；同一次调用的多个增量按顺序合并"""
	
	channel = _make()
	
	assert channel.update([{"a": ("x", 1)}]) is True
	assert channel.update([{"a": ("y", 2), "b": ("z", 3)}]) is True
	assert channel.get() == {"a": ("y", 2), "b": ("z", 3)}
	
	assert channel.update([{"a": ("m", 4)}, {"b": ("n", 5)}]) is True
	assert channel.get() == {"a": ("m", 4), "b": ("n", 5)}


def test_update_none_deletes_key() -> None:
	
	"""None 表示删除该 key；删除不存在的 key 不算变化"""
	
	channel = _make()
	channel.update([{"a": ("x", 1), "b": ("y", 2)}])
	
	assert channel.update([{"a": None}]) is True
	assert channel.get() == {"b": ("y", 2)}
	
	assert channel.update([{"missing": None}]) is False
	assert channel.get() == {"b": ("y", 2)}


def test_delete_all_keys_leaves_empty_dict() -> None:
	
	"""已存在的 key 全部删除后值是 {}，不是 MISSING，也不抛 EmptyChannelError"""
	
	channel = _make()
	channel.update([{"a": ("x", 1)}])
	
	assert channel.update([{"a": None}]) is True
	assert channel.get() == {}
	assert channel.checkpoint() == {}


def test_update_unchanged_returns_false() -> None:
	
	"""快照对比：内容没变返回 False"""
	
	channel = _make()
	channel.update([{"a": ("x", 1)}])
	
	assert channel.update([{"a": ("x", 1)}]) is False
	assert channel.update([{}]) is False
	assert channel.get() == {"a": ("x", 1)}


def test_update_empty_sequence_on_fresh_channel() -> None:
	
	"""未初始化的通道收到空增量：返回 False，仍保持 MISSING"""
	
	channel = _make()
	
	assert channel.update([]) is False
	
	with pytest.raises(EmptyChannelError):
		channel.get()
	
	assert channel.checkpoint() is MISSING
	assert channel.is_available() is False


def test_update_only_deletes_missing_keys_on_fresh_channel() -> None:
	
	"""未初始化的通道只收到不存在的 key 的删除：不算变化，仍保持 MISSING"""
	
	channel = _make()
	
	assert channel.update([{"missing": None}]) is False
	assert channel.is_available() is False


def test_update_empty_sequence_after_init_returns_false() -> None:
	
	"""已有值时空增量返回 False，值不变"""
	
	channel = _make()
	channel.update([{"a": ("x", 1)}])
	
	assert channel.update([]) is False
	assert channel.get() == {"a": ("x", 1)}


@pytest.mark.parametrize("bad", [["a"], "ab", 1, None])
def test_update_rejects_non_dict_increment(bad: Any) -> None:
	
	"""update 的每个增量必须是 dict，否则抛 TypeError"""
	
	channel = _make()
	
	with pytest.raises(TypeError, match="仅支持 dict"):
		channel.update([bad])


def test_update_error_does_not_mutate_channel() -> None:
	
	"""增量非法时通道值不变（先合并到局部快照，出错不落盘）"""
	
	channel = _make()
	channel.update([{"a": ("x", 1)}])
	
	with pytest.raises(TypeError):
		channel.update([{"a": ("y", 2)}, None])
	
	assert channel.get() == {"a": ("x", 1)}


def test_get_returns_copy() -> None:
	
	"""get 返回副本，改返回值不影响通道内部值"""
	
	channel = _make()
	channel.update([{"a": ("x", 1)}])
	
	value = channel.get()
	value["b"] = ("y", 2)
	
	assert channel.get() == {"a": ("x", 1)}


def test_checkpoint_returns_copy() -> None:
	
	"""checkpoint 返回当前值副本；改 checkpoint 不影响通道"""
	
	channel = _make()
	channel.update([{"a": ("x", 1)}])
	
	checkpoint = channel.checkpoint()
	assert checkpoint == {"a": ("x", 1)}
	
	checkpoint["b"] = ("y", 2)
	assert channel.get() == {"a": ("x", 1)}


def test_copy_is_independent() -> None:
	
	"""copy 得到同类型同 typ/key 的独立通道，改副本不影响原通道"""
	
	channel = _make(dict[str, tuple[str, int]], "prompts")
	channel.update([{"a": ("x", 1)}])
	
	copied = channel.copy()
	
	assert type(copied) is SectionPatch
	assert copied is not channel
	assert copied.typ == channel.typ
	assert copied.key == channel.key
	assert copied.get() == channel.get()
	
	copied.update([{"a": ("y", 2)}])
	assert channel.get() == {"a": ("x", 1)}


def test_copy_of_fresh_channel_stays_empty() -> None:
	
	"""未初始化通道的 copy 仍未初始化"""
	
	copied = _make().copy()
	
	assert copied.is_available() is False
	
	with pytest.raises(EmptyChannelError):
		copied.get()


def test_from_checkpoint_restores_and_isolates() -> None:
	
	"""from_checkpoint 复制传入的 dict；MISSING 得到空通道"""
	
	channel = _make(dict[str, tuple[str, int]], "prompts")
	data = {"a": ("x", 1)}
	restored = channel.from_checkpoint(data)
	
	assert restored.get() == {"a": ("x", 1)}
	
	data["b"] = ("y", 2)
	assert restored.get() == {"a": ("x", 1)}
	
	empty = channel.from_checkpoint(MISSING)
	assert empty.is_available() is False
