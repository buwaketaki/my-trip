from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from .state import AgentState
from .agents import (
    supervisor_node,
    rag_agent_node,
    research_agent_node,
    budget_confirmation_node,
    budget_agent_node,
    writer_agent_node,
)


def build_graph() -> StateGraph:
    builder = StateGraph(AgentState)

    builder.add_node("supervisor",          supervisor_node)
    builder.add_node("rag_agent",           rag_agent_node)
    builder.add_node("research_agent",      research_agent_node)
    builder.add_node("budget_confirmation", budget_confirmation_node)
    builder.add_node("budget_agent",        budget_agent_node)
    builder.add_node("writer_agent",        writer_agent_node)

    builder.set_entry_point("supervisor")

    builder.add_conditional_edges(
        "supervisor",
        lambda state: state["next"],
        {
            "rag_agent":           "rag_agent",
            "research_agent":      "research_agent",
            "budget_confirmation": "budget_confirmation",
            "budget_agent":        "budget_agent",
            "writer_agent":        "writer_agent",
            "FINISH":              END,
        },
    )

    # budget_confirmation always flows into budget_agent after the user replies
    builder.add_edge("budget_confirmation", "budget_agent")

    for agent in ["rag_agent", "research_agent", "budget_agent", "writer_agent"]:
        builder.add_edge(agent, "supervisor")

    return builder.compile(checkpointer=MemorySaver())


# Compiled graph — import this wherever you need to run the planner
trip_planner = build_graph()
