from typing import Annotated
from typing_extensions import TypedDict
from langchain_core.messages import BaseMessage
import operator


class AgentState(TypedDict):
    # Full conversation history — appended by every agent, never overwritten
    messages: Annotated[list[BaseMessage], operator.add]

    # Which agent to invoke next (written by supervisor, read by graph router)
    next: str

    # Original user query, kept intact for RAG retrieval steps
    query: str

    # Document chunks retrieved by the RAG agent
    documents: list[str]

    # Final synthesized answer produced by writer_agent
    final_answer: str

    # Set to True once the user confirms the budget in budget_confirmation node
    budget_confirmed: bool

    # The user's stated budget preference after confirmation (may differ from estimate)
    budget_preference: str

    # Agents that have already been called — each may only be called once
    called_agents: list[str]
