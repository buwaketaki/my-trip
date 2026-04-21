"""
Trip Planner CLI
----------------
Usage:
    python -m trip_planner "Plan a 5-day trip to Hawaii"
    python -m trip_planner  # uses a default query
"""

import sys
from langchain_core.messages import HumanMessage
from langgraph.types import Command

from .graph import trip_planner


def run(query: str, thread_id: str = "trip-001") -> str:
    """Invoke the trip planner graph, handle any human-in-the-loop interrupts,
    and return the final answer."""
    config = {"configurable": {"thread_id": thread_id}}
    initial_state = {
        "messages":          [HumanMessage(content=query)],
        "next":              "",
        "query":             query,
        "documents":         [],
        "final_answer":      "",
        "budget_confirmed":  False,
        "budget_preference": "",
    }

    result = trip_planner.invoke(initial_state, config=config)

    # Handle human-in-the-loop interrupts (e.g. budget confirmation).
    # The graph pauses and surfaces a message via __interrupt__.
    # We print it, collect user input, then resume with Command(resume=<reply>).
    while result.get("__interrupt__"):
        interrupt_message = result["__interrupt__"][0].value
        print(f"\n{'─' * 60}")
        print(interrupt_message)
        print('─' * 60)
        user_reply = input("Your reply: ").strip()
        result = trip_planner.invoke(Command(resume=user_reply), config=config)

    return result["messages"][-1].content


if __name__ == "__main__":
    query = " ".join(sys.argv[1:]) or "Plan a 5-day mid-range trip to Hawaii for me."
    print(run(query))
