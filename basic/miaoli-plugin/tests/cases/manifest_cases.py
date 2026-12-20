from typing	import Any, Dict, Tuple


# 合法 entry 用例 名字 -> (entry, 期望 module, 期望 attr)
valid_data: Dict[str, Tuple[str, str, str]] = {
	
	"simple":			("main:P", "main", "P"),
	"package":			("pkg.mod:P", "pkg.mod", "P"),
	"deep_module":		("pkg.a.b.c:Attr", "pkg.a.b.c", "Attr"),
	"space_around":		("main : P", "main", "P"),
	"trailing_space":	("main:P ", "main", "P"),
	
}

# 非法 entry 用例 名字 -> entry
invalid_data: Dict[str, str] = {
	
	"empty":			"",
	"colon_no_attr":	"main:",
	"trailing_dot":		"main.",
	"double_dot":		"main..P",
	"leading_dot":		".P",
	"only_dots":		"..",
	"dots_colon":		"..:P",
	"dot_before_attr":	"main.:P",
	"double_dot_attr":	"main..P:Q",
	"dotted_attr":		"main:P.Q",
	"extras":			"main:P[extra]",
	"module_extras":	"main[extra]",
	"trailing_junk":	"main:P junk",
	
}

# 缺失必填字段用例 名字 -> 字段路径
missing_data: Dict[str, Tuple[str, ...]] = {
	
	"entry":		("entry",),
	"metadata":		("metadata",),
	"dependence":	("dependence",),
	"service":		("service",),
	"name":			("metadata", "name"),
	"version":		("metadata", "version"),
	
}

# entry 类型非法用例
type_data: Tuple[Any, ...] = (123, None, 1.5, ["main:P"], {"a": 1})


def build_manifest(entry: Any) -> Dict[str, Any]:
	
	"""用给定 entry 造一份最小合法 manifest 原始数据"""
	
	return {
		"entry":		entry,
		"metadata":		{"name": "demo", "version": "0.1.0"},
		"dependence":	{"pip": [], "mpm": []},
		"service":		{"require": [], "provide": []},
	}
