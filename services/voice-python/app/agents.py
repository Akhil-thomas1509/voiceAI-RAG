from typing import TypedDict, List
from langgraph.graph import StateGraph, END

from app.answer import answer_with_context
from app.retrieve import retrieve_context


class AgentState(TypedDict, total=False):
    user_input: str
    route: str
    retrieved_context: str
    answer: str


def route(state: AgentState) -> AgentState:
    # For now, always use RAG
    # Later we can add intent classification
    state["route"] = "rag"
    return state


def rag_node(state: AgentState) -> AgentState:
    context = retrieve_context(state["user_input"])
    state["retrieved_context"] = context
    return state


def answer_node(state: AgentState) -> AgentState:
    answer = answer_with_context(state["user_input"])
    state["answer"] = answer
    return state


# Build graph
graph = StateGraph(AgentState)

graph.add_node("route", route)
graph.add_node("rag", rag_node)
graph.add_node("answer", answer_node)

graph.set_entry_point("route")

graph.add_conditional_edges(
    "route",
    lambda state: state.get("route", "rag"),
    {"rag": "rag"},
)
graph.add_edge("rag", "answer")
graph.add_edge("answer", END)

agent = graph.compile()