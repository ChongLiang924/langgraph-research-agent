"""组装 LangGraph 图，并挂上 checkpointer 实现多轮记忆。"""
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from nodes import planner, researcher, responder, should_continue
from state import ResearchState


def build_graph():
    g = StateGraph(ResearchState)

    g.add_node("planner", planner)
    g.add_node("researcher", researcher)
    g.add_node("responder", responder)

    g.add_edge(START, "planner")
    g.add_edge("planner", "researcher")
    # 条件边：researcher 之后根据 should_continue 的返回值选路
    g.add_conditional_edges("researcher", should_continue,
                            {"researcher": "researcher", "responder": "responder"})
    g.add_edge("responder", END)

    # MemorySaver：按 thread_id 保存每次对话的状态 → 多轮记忆
    return g.compile(checkpointer=MemorySaver())


if __name__ == "__main__":
    # 打印 Mermaid 架构图，可贴到 https://mermaid.live 截图放进 write-up
    print(build_graph().get_graph().draw_mermaid())