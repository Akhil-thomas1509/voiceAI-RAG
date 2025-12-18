from typing import TypedDict, List
from langgraph.graph import StateGraph, END

from app.answer import answer_with_context
from app.retrieve import retrieve_context


class AgentState(TypedDict, total=False):
    user_input: str
    route: str
    retrieved_context: str
    answer: str
    chat_history: List[dict]
    use_memory: bool


def _should_use_memory(user_input: str) -> bool:
    """Heuristic gate: only inject chat history when the user likely refers to prior context."""
    q = (user_input or "").strip().lower()
    if not q:
        return False

    # Common conversational references that depend on prior turns
    triggers = (
        " he ", " she ", " they ", " him ", " her ", " them ",
        " this ", " that ", " those ", " these ",
        " earlier", " before", " previously", " last time", " above",
        " continue", " go on", " more detail", " explain that", " expand",
        " what about", " and then", " also", " as well",
        " it ", " its ",
    )

    # Simple contains checks (pad with spaces to reduce false positives)
    padded = f" {q} "
    for t in triggers:
        if t in padded:
            return True

    # Short follow-up questions often need memory
    if len(q.split()) <= 4:
        return True

    return False


def route(state: AgentState) -> AgentState:
    # Always use RAG for knowledge grounding
    state["route"] = "rag"

    # Decide whether to inject per-session chat history
    state["use_memory"] = _should_use_memory(state.get("user_input", ""))
    return state


def rag_node(state: AgentState) -> AgentState:
    context = retrieve_context(state["user_input"])
    state["retrieved_context"] = context
    return state


def answer_node(state: AgentState) -> AgentState:
    context = state.get("retrieved_context", "")
    use_memory = bool(state.get("use_memory", False))
    chat_history = state.get("chat_history") if use_memory else None

    answer = answer_with_context(
        query=state["user_input"],
        context=context,
        chat_history=chat_history,
    )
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