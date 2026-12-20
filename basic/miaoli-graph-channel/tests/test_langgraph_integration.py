from miaoli_graph_channel	import SectionPatch, UntrackedSectionPatch

from langgraph.checkpoint.memory	import InMemorySaver
from langgraph.graph				import END, START, StateGraph

from typing	import Annotated, Any, TypedDict


class GraphState(TypedDict):
	prompts: Annotated[dict[str, tuple[str, int]], UntrackedSectionPatch]
	kept: Annotated[dict[str, tuple[str, int]], SectionPatch]


def _write_first(state: GraphState) -> dict[str, Any]:
	
	return {"prompts": {"style": ("简短些", 200)}, "kept": {"a": ("x", 1)}}


def _write_second(state: GraphState) -> dict[str, Any]:
	
	return {"prompts": {"style": None, "identity": ("你是喵璃", 100)}, "kept": {"b": ("y", 2)}}


def _build_graph() -> StateGraph:
	
	graph = StateGraph(GraphState)
	graph.add_node("first", _write_first)
	graph.add_node("second", _write_second)
	graph.add_edge(START, "first")
	graph.add_edge("first", "second")
	graph.add_edge("second", END)
	
	return graph


def test_untracked_channel_not_in_checkpoint() -> None:
	
	"""README 示例：UntrackedSectionPatch 的值出现在本次输出，但不进 checkpoint"""
	
	app = _build_graph().compile(checkpointer=InMemorySaver())
	config = {"configurable": {"thread_id": "untracked"}}
	
	result = app.invoke({}, config)
	
	assert result["prompts"] == {"identity": ("你是喵璃", 100)}
	assert result["kept"] == {"a": ("x", 1), "b": ("y", 2)}
	
	state = app.get_state(config)
	# InMemorySaver 用 msgpack 序列化 checkpoint，元组读回来会变成列表
	assert state.values["kept"] == {"a": ["x", 1], "b": ["y", 2]}
	assert "prompts" not in state.values


def test_delete_all_keys_persists_empty_dict() -> None:
	
	"""把 SectionPatch 的 key 全部删掉后，checkpoint 里是 {}"""
	
	class DeleteState(TypedDict):
		kept: Annotated[dict[str, tuple[str, int]], SectionPatch]
	
	def write(state: DeleteState) -> dict[str, Any]:
		return {"kept": {"a": ("x", 1)}}
	
	def delete(state: DeleteState) -> dict[str, Any]:
		return {"kept": {"a": None}}
	
	graph = StateGraph(DeleteState)
	graph.add_node("write", write)
	graph.add_node("delete", delete)
	graph.add_edge(START, "write")
	graph.add_edge("write", "delete")
	graph.add_edge("delete", END)
	
	app = graph.compile(checkpointer=InMemorySaver())
	config = {"configurable": {"thread_id": "delete-all"}}
	
	result = app.invoke({}, config)
	
	assert result["kept"] == {}
	assert app.get_state(config).values["kept"] == {}
