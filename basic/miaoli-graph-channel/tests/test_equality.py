from miaoli_graph_channel	import SectionPatch, UntrackedSectionPatch


def test_equal_when_same_class_typ_and_key() -> None:
	
	"""具体类、typ、key 都相同才相等"""
	
	assert SectionPatch(dict, "prompts") == SectionPatch(dict, "prompts")
	assert UntrackedSectionPatch(dict, "prompts") == UntrackedSectionPatch(dict, "prompts")


def test_not_equal_when_key_differs() -> None:
	
	"""key 不同不相等"""
	
	assert SectionPatch(dict, "a") != SectionPatch(dict, "b")


def test_not_equal_when_typ_differs() -> None:
	
	"""typ 不同不相等（两种写法都能通过构造校验）"""
	
	assert SectionPatch(dict, "prompts") != SectionPatch(dict[str, tuple[str, int]], "prompts")


def test_section_and_untracked_are_not_equal() -> None:
	
	"""父类与子类互不相等（两个方向）"""
	
	assert SectionPatch(dict, "prompts") != UntrackedSectionPatch(dict, "prompts")
	assert UntrackedSectionPatch(dict, "prompts") != SectionPatch(dict, "prompts")


def test_not_equal_to_non_channel() -> None:
	
	"""与普通对象、dict 都不相等"""
	
	channel = SectionPatch(dict, "prompts")
	
	assert channel != object()
	assert channel != {"prompts": {}}


def test_runtime_value_not_part_of_equality() -> None:
	
	"""相等性只看配置（类/typ/key），不比较运行时值"""
	
	first = SectionPatch(dict, "prompts")
	second = SectionPatch(dict, "prompts")
	first.update([{"a": ("x", 1)}])
	
	assert first == second
