"""
State = 图里所有节点共享的"记事本"。
每个节点读取它、修改它，LangGraph 负责在节点之间传递。
"""
import operator
from typing import Annotated, TypedDict

from langgraph.graph.message import add_messages


class ResearchState(TypedDict):
    # 对话历史。add_messages 表示"追加"而不是"覆盖"，这是多轮记忆的基础
    messages: Annotated[list, add_messages]

    # 当前这一轮的研究主题（用户最新的问题）
    topic: str

    # planner 的计划：[{"query": 子问题, "tool": 选用的工具}]
    plan: list[dict]

    # 工具搜集到的资料。operator.add 表示每次返回的列表会被"接在后面"
    notes: Annotated[list[dict], operator.add]

    # 引用来源 [{title, url}]
    sources: Annotated[list[dict], operator.add]

    # 已经搜了几轮（条件边用它判断要不要停）
    iterations: int

    # 出错记录（工具失败时写这里，而不是让程序崩溃）
    errors: Annotated[list[str], operator.add]