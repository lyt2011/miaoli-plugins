"""把同一个事件里多个处理器的产出折叠成一份增量，以及把增量并回 state。"""

from .apply_deltas			import apply_deltas
from ..actions.overwrite	import Overwrite

from langgraph._internal._typing	import MISSING

from typing	import Any, Dict, Mapping


def merge_into_state(state: Mapping[str, Any], delta: Mapping[str, Any], channels: Mapping[str, Any]) -> Dict[str, Any]:
	
	"""
	把 delta 合并进 state 得到新状态
	Overwrite 在此被展开/消费（本包自维护的替换标记）
	"""
	
	merged	= dict(state)
	
	for key, value in delta.items():
		
		# 替换语义 直接换值
		if isinstance(value, Overwrite):
			merged[key] = value.value
			continue
		
		channel	= channels.get(key)
		
		# 无通道 直接赋值
		if channel is None:
			merged[key] = value
			continue
		
		merged[key] = apply_deltas(channel, merged.get(key, MISSING), [value])
	
	return merged

def merge_into_updates(accumulated: Mapping[str, Any], delta: Mapping[str, Any], channels: Mapping[str, Any]) -> Dict[str, Any]:
	
	"""把同一个事件里多个处理器的产出折叠成一份增量（Overwrite 原样保留，交给调用方/图通道处理）"""
	
	merged	= dict(accumulated)
	
	for key, value in delta.items():
		
		channel	= channels.get(key)
		
		# 无通道 直接赋值
		if channel is None:
			merged[key] = value
			continue
		
		old	= merged.get(key, MISSING)
		
		# 新来的要替换 -> 它已吸收此前的增量 直接接管
		if isinstance(value, Overwrite):
			merged[key] = value
			continue
		
		# 之前是替换 -> 新增量叠在替换结果之上 包装保留
		if isinstance(old, Overwrite):
			merged[key] = Overwrite(apply_deltas(channel, MISSING, [old.value, value]))
			continue
		
		merged[key] = apply_deltas(channel, old, [value])
	
	return merged
