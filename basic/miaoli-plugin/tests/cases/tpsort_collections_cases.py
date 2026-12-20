from typing	import Dict, List, Set, Tuple


# 正常用例 名字 -> (输入 [(name, require, provide)], 期望顺序)
common_data: Dict[str, Tuple[List[Tuple[str, List[str], List[str]]], List[str]]] = {
	
	"empty":		([], []),
	"single":		([("a", [], ["a.svc"])], ["a"]),
	"chain":		(
		[("a", ["b.svc"], ["a.svc"]), ("b", ["c.svc"], ["b.svc"]), ("c", [], ["c.svc"])],
		["c", "b", "a"],
	),
	"diamond":		(
		[
			("a", ["b.svc", "c.svc"], ["a.svc"]),
			("b", ["d.svc"], ["b.svc"]),
			("c", ["d.svc"], ["c.svc"]),
			("d", [], ["d.svc"]),
		],
		["d", "b", "c", "a"],
	),
	"independent":	(
		[("x", [], []), ("y", [], []), ("z", [], [])],
		["x", "y", "z"],
	),
	
}

# 成环用例 名字 -> (输入 [(name, require, provide)], 期望 remaining)
circular_data: Dict[str, Tuple[List[Tuple[str, List[str], List[str]]], Dict[str, Set[str]]]] = {
	
	"pair":		(
		[("a", ["b.svc"], ["a.svc"]), ("b", ["a.svc"], ["b.svc"])],
		{"a": {"b.svc"}, "b": {"a.svc"}},
	),
	"partial":	(
		[
			("a", [], ["a.svc"]),
			("b", ["a.svc"], []),
			("c", ["d.svc"], ["c.svc"]),
			("d", ["c.svc"], ["d.svc"]),
		],
		{"c": {"d.svc"}, "d": {"c.svc"}},
	),
	
}

# 服务缺失用例 名字 -> 输入 [(name, require, provide)]
missing_data: Dict[str, List[Tuple[str, List[str], List[str]]]] = {
	
	"single":	[("a", [], []), ("b", ["ghost"], [])],
	"multiple":	[("a", ["x"], []), ("b", ["y"], [])],
	
}

# 服务重复提供用例 名字 -> 输入 [(name, require, provide)]
duplicate_data: Dict[str, List[Tuple[str, List[str], List[str]]]] = {
	
	"pair":		[("a", [], ["shared.svc"]), ("b", [], ["shared.svc"])],
	"same":		[("a", [], ["shared.svc"]), ("b", [], ["shared.svc"])],
	
}
