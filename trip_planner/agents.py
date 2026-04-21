from pydantic import BaseModel
from typing import Literal
from langchain_core.messages import SystemMessage, AIMessage
from langgraph.prebuilt import create_react_agent
from langgraph.types import interrupt

from .config import llm
from .state import AgentState
from .rag import retriever
from .tools import (
    search_travel_docs,
    search_web,
    check_weather,
    estimate_budget,
    find_attractions,
    get_travel_tips,
    search_flights,
)


# ── Supervisor ─────────────────────────────────────────────────────────────────

_SUPERVISOR_PROMPT = """You are a supervisor coordinating a trip-planning AI team.
Read the conversation and decide which specialist should act next.

Available agents:
- rag_agent           : retrieves the user's personal travel data — past itineraries,
                        budget history, and travel profile. Call this FIRST for any
                        question that may be answered by personal history.
- research_agent      : searches the web for weather, attractions, and travel tips.
                        Use for destination knowledge and time-sensitive info.
- budget_confirmation : confirms the trip budget with the user before running cost estimates.
                        Call this BEFORE budget_agent, exactly once per conversation.
- budget_agent        : estimates trip costs and finds flights.
                        Only call this AFTER budget_confirmation has already run.
- writer_agent        : summarises all gathered information into a clean, final answer.
                        Call this LAST, once you have enough context from other agents.
- FINISH              : the writer_agent has already responded — the task is complete.

Rules:
1. Start with rag_agent to ground answers in the user's personal history.
2. Then use research_agent for destination info.
3. Call budget_confirmation before budget_agent — always, exactly once.
4. Call budget_agent only after budget_confirmation has run.
5. Call writer_agent exactly once, after all research is done.
6. Output FINISH immediately after writer_agent has responded.
7. Never call the same agent twice in a row.

Respond with valid JSON only: {"next": "<agent_name>"}
"""


class _RouteDecision(BaseModel):
    next: Literal["rag_agent", "research_agent", "budget_confirmation", "budget_agent", "writer_agent", "FINISH"]


def supervisor_node(state: AgentState) -> dict:
    called = state.get("called_agents") or []

    # Force FINISH if all agents have been called
    all_agents = {"rag_agent", "research_agent", "budget_confirmation", "budget_agent", "writer_agent"}
    if all_agents.issubset(set(called)):
        return {"next": "FINISH"}

    recent = state["messages"][-3:] if len(state["messages"]) > 3 else state["messages"]
    # json_mode returns plain {"next": "..."} — avoids Groq's malformed function-call XML
    messages = [SystemMessage(content=_SUPERVISOR_PROMPT)] + recent
    decision = llm.with_structured_output(_RouteDecision, method="json_mode").invoke(messages)

    # If the LLM picks an already-called agent, skip to writer or FINISH
    if decision.next in called:
        if "writer_agent" not in called:
            return {"next": "writer_agent"}
        return {"next": "FINISH"}

    return {"next": decision.next}


# ── Budget confirmation (human-in-the-loop) ────────────────────────────────────

def budget_confirmation_node(state: AgentState) -> dict:
    """Pause the graph, show the user their historical budget context, and ask
    whether the budget assumption is okay before running cost estimates."""

    # Pull budget history from the vector store for context
    query = state.get("query", "") or state["messages"][0].content
    docs = retriever.invoke(f"budget cost spending trip expenses {query}")
    history_text = ""
    if docs:
        import os
        history_text = "\n".join([
            f"  • [{os.path.basename(d.metadata.get('source', 'unknown'))}] {d.page_content[:200]}"
            for d in docs
        ])

    # Build the message shown to the user before pausing
    prompt_lines = [
        "Before I run budget estimates, I want to confirm the budget with you.",
    ]
    if history_text:
        prompt_lines += [
            "",
            "Here's what I found from your past trips:",
            history_text,
            "",
        ]
    prompt_lines += [
        "Does this budget range work for you, or would you like to set a different one?",
        "Reply with 'yes' to proceed, or describe your preferred budget (e.g. '$3000 total', 'luxury', 'under $150/day').",
    ]
    prompt_message = "\n".join(prompt_lines)

    # interrupt() pauses the graph here and surfaces prompt_message to the caller.
    # Execution resumes when the caller invokes the graph again with Command(resume=<user reply>).
    user_reply: str = interrupt(prompt_message)

    # Interpret the reply
    confirmed = user_reply.strip().lower() in {"yes", "y", "ok", "okay", "sure", "looks good", "fine"}
    preference = "" if confirmed else user_reply.strip()

    # Append the exchange to the message history so other agents have context
    confirmation_summary = (
        f"Budget confirmed by user: {user_reply.strip()}"
        if confirmed
        else f"User set budget preference: {preference}"
    )

    called = list(state.get("called_agents") or [])
    called.append("budget_confirmation")
    return {
        "budget_confirmed": True,
        "budget_preference": preference,
        "called_agents": called,
        "messages": [AIMessage(content=confirmation_summary, name="budget_confirmation")],
    }


# ── Agent node factory ─────────────────────────────────────────────────────────

def _make_agent_node(react_agent, agent_name: str, max_retries: int = 3):
    def node(state: AgentState) -> dict:
        last_exc = None
        for attempt in range(1, max_retries + 1):
            try:
                result = react_agent.invoke({"messages": state["messages"]})
                last = result["messages"][-1]
                last.name = agent_name
                called = list(state.get("called_agents") or [])
                called.append(agent_name)
                return {"messages": [last], "called_agents": called}
            except Exception as exc:
                last_exc = exc
                # Groq occasionally emits malformed tool-call XML — retry
                if "tool_use_failed" in str(exc) or "Failed to call a function" in str(exc):
                    print(f"[{agent_name}] tool_use_failed on attempt {attempt}/{max_retries}, retrying…", flush=True)
                    continue
                raise  # any other error bubbles up immediately
        raise last_exc
    node.__name__ = agent_name
    return node


# ── Specialized agent nodes ────────────────────────────────────────────────────

rag_agent_node = _make_agent_node(
    create_react_agent(
        llm,
        tools=[search_travel_docs],
        prompt=(
            "Use search_travel_docs to find relevant facts from the user's past trips and budget history. "
            "Return findings only — no advice."
        ),
    ),
    "rag_agent",
)

research_agent_node = _make_agent_node(
    create_react_agent(
        llm,
        tools=[search_web, check_weather, get_travel_tips, find_attractions],
        prompt=(
            "You are a travel researcher. Use your tools to find information about the destination. "
            "Be extremely concise — your entire response must be under 100 words. "
            "Return only the most important facts, no advice."
        ),
    ),
    "research_agent",
)

budget_agent_node = _make_agent_node(
    create_react_agent(
        llm,
        tools=[estimate_budget, search_flights],
        prompt=(
            "You are a travel budget analyst. Use estimate_budget and search_flights "
            "to provide cost breakdowns and flight options. "
            "Return numbers and options — do not summarise or give advice."
        ),
    ),
    "budget_agent",
)

def writer_agent_node(state: AgentState) -> dict:
    recent = state["messages"][-6:] if len(state["messages"]) > 6 else state["messages"]
    response = llm.invoke(
        [SystemMessage(content=(
            "You are a travel writer. Based on the research below, write a friendly, descriptive trip summary. "
            "Cover: best time to visit, top attractions with a sentence about each, full budget breakdown, "
            "flight options, and 2-3 practical tips. Use short paragraphs or bullet points. "
            "Be warm and helpful. Plain text only, no tool calls, no JSON."
        ))] + recent
    )
    msg = AIMessage(content=response.content, name="writer_agent")
    called = list(state.get("called_agents") or [])
    called.append("writer_agent")
    return {"messages": [msg], "final_answer": response.content, "called_agents": called}
