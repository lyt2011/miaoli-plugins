from typing	import Dict, List, Tuple


# 正常用例 名字 -> (输入, 期望顺序)
common_data: Dict[str, Tuple[Dict[str, List[str]], List[str]]] = {
	
	"empty":		({}, []),
	"single":		({"a": []}, ["a"]),
	"chain":		({"a": ["b"], "b": ["c"], "c": []}, ["c", "b", "a"]),
	"diamond":		({"a": ["b", "c"], "b": ["d"], "c": ["d"], "d": []}, ["d", "b", "c", "a"]),
	"independent":	({"x": [], "y": [], "z": []}, ["x", "y", "z"]),
	"duplicate":	({"a": [], "b": ["a", "a", "a"]}, ["a", "b"]),
	"layer":		({"a": [], "b": [], "c": ["a", "b"], "d": ["c"]}, ["a", "b", "c", "d"]),
	
}

# 成环用例
circular_data: Dict[str, Dict[str, List[str]]] = {
	
	"self":		{"a": ["a"]},
	"pair":		{"a": ["b"], "b": ["a"]},
	"partial":	{"a": [], "b": ["a"], "c": ["d"], "d": ["c"]},
	
}

# 依赖缺失用例
missing_data: Dict[str, Dict[str, List[str]]] = {
	
	"single":	{"a": [], "b": ["ghost"]},
	"multiple":	{"a": ["x"], "b": ["y"]},
	"with_loop": {"a": ["b"], "b": ["a"], "c": ["ghost"]},
	
}
