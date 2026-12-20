from typing	import Dict, List, Set, Tuple


# 正常用例 名字 -> (provides, requires, available, 期望顺序)
common_data: Dict[str, Tuple[Dict[str, Set[str]], Dict[str, Set[str]], Set[str], List[str]]] = {
	
	"empty":		({}, {}, set(), []),
	"single":		({"a": {"a.svc"}}, {"a": set()}, set(), ["a"]),
	"chain":		(
		{"a": {"a.svc"}, "b": {"b.svc"}, "c": {"c.svc"}},
		{"a": {"b.svc"}, "b": {"c.svc"}, "c": set()},
		set(), ["c", "b", "a"],
	),
	"diamond":		(
		{"a": {"a.svc"}, "b": {"b.svc"}, "c": {"c.svc"}, "d": {"d.svc"}},
		{"a": {"b.svc", "c.svc"}, "b": {"d.svc"}, "c": {"d.svc"}, "d": set()},
		set(), ["d", "b", "c", "a"],
	),
	"independent":	(
		{"x": set(), "y": set(), "z": set()},
		{"x": set(), "y": set(), "z": set()},
		set(), ["x", "y", "z"],
	),
	"available":	({"a": set()}, {"a": {"host.svc"}}, {"host.svc"}, ["a"]),
	
}

# 成环用例 名字 -> (provides, requires, available, 期望 remaining)
circular_data: Dict[str, Tuple[Dict[str, Set[str]], Dict[str, Set[str]], Set[str], Dict[str, Set[str]]]] = {
	
	"self":		(
		{"a": {"a.svc"}}, {"a": {"a.svc"}}, set(),
		{"a": {"a.svc"}},
	),
	"pair":		(
		{"a": {"a.svc"}, "b": {"b.svc"}},
		{"a": {"b.svc"}, "b": {"a.svc"}},
		set(),
		{"a": {"b.svc"}, "b": {"a.svc"}},
	),
	"partial":	(
		{"a": {"a.svc"}, "b": set(), "c": {"c.svc"}, "d": {"d.svc"}},
		{"a": set(), "b": {"a.svc"}, "c": {"d.svc"}, "d": {"c.svc"}},
		set(),
		{"c": {"d.svc"}, "d": {"c.svc"}},
	),
	
}

# 依赖缺失用例 名字 -> (provides, requires, available)
missing_data: Dict[str, Tuple[Dict[str, Set[str]], Dict[str, Set[str]], Set[str]]] = {
	
	"single":	({"a": set(), "b": set()}, {"a": set(), "b": {"ghost"}}, set()),
	"multiple":	({"a": set(), "b": set()}, {"a": {"x"}, "b": {"y"}}, set()),
	"with_loop": (
		{"a": {"a.svc"}, "b": {"b.svc"}, "c": set()},
		{"a": {"b.svc"}, "b": {"a.svc"}, "c": {"ghost"}},
		set(),
	),
	
}

# 重复提供用例 名字 -> (provides, requires, available)
duplicate_data: Dict[str, Tuple[Dict[str, Set[str]], Dict[str, Set[str]], Set[str]]] = {
	
	"same_batch":	(
		{"a": {"shared.svc"}, "b": {"shared.svc"}},
		{"a": set(), "b": set()},
		set(),
	),
	"available":	(
		{"a": {"host.svc"}},
		{"a": set()},
		{"host.svc"},
	),
	
}
