import os
from langchain_core.tools import tool
from langchain_community.tools.tavily_search import TavilySearchResults

from .config import llm
from .rag import retriever


# ── General-purpose ────────────────────────────────────────────────────────────

@tool
def search_web(query: str) -> str:
    """Search the web for up-to-date information.
    Use for current prices, travel advisories, events, or anything time-sensitive.
    Requires TAVILY_API_KEY in .env."""
    tavily = TavilySearchResults(max_results=2)
    results = tavily.invoke(query)
    if not results:
        return "No results found."
    return "\n\n".join([f"[{r['url']}]\n{r['content'][:300]}" for r in results])


@tool
def write_summary(content: str) -> str:
    """Summarize a block of text into 3-5 concise bullet points."""
    response = llm.invoke(
        f"Summarize the following into 3-5 concise bullet points:\n\n{content}"
    )
    return response.content


# ── RAG ────────────────────────────────────────────────────────────────────────

@tool
def search_travel_docs(query: str) -> str:
    """Search the user's personal travel documents: past trip itineraries,
    travel profile, and historical budget data.
    Use this BEFORE the web when the question is about personal history or preferences."""
    results = retriever.invoke(query)
    if not results:
        return "No relevant documents found in the travel knowledge base."
    return "\n---\n".join([
        f"[{os.path.basename(doc.metadata.get('source', 'unknown'))}] {doc.page_content[:250]}"
        for doc in results
    ])


# ── Trip-planner specific ──────────────────────────────────────────────────────

@tool
def check_weather(location: str, travel_dates: str) -> str:
    """Get the weather forecast for a destination during specific travel dates.
    Inputs: location (city/region), travel_dates (e.g. 'July 4-10 2025')."""
    return search_web.invoke(f"weather forecast {location} {travel_dates}")


@tool
def estimate_budget(destination: str, days: int, travel_style: str = "mid-range") -> str:
    """Estimate the total trip cost for a destination.
    travel_style must be one of: budget | mid-range | luxury.
    Combines the user's personal budget history with current web estimates."""
    # 1. Personal history from RAG
    personal_data = ""
    try:
        docs = retriever.invoke(f"budget cost spending {destination} trip expenses")
        if docs:
            personal_data = "\n\n".join([
                f"[{os.path.basename(d.metadata.get('source', 'unknown'))}] {d.page_content}"
                for d in docs
            ])
    except Exception:
        personal_data = ""

    # 2. Current web estimates
    web_data = search_web.invoke(
        f"average daily travel cost {destination} {travel_style} traveler "
        f"{days} days full budget breakdown 2025"
    )

    # 3. LLM synthesis
    context = ""
    if personal_data:
        context += f"## User's past trip budget data:\n{personal_data}\n\n"
    context += f"## Current web estimates:\n{web_data}"

    response = llm.invoke(
        f"Using the data below, give a concise budget estimate for a {days}-day "
        f"{travel_style} trip to {destination}. Break it down by accommodation, food, "
        f"transport, and activities. If personal data is available, highlight how it "
        f"compares to current estimates.\n\n{context}"
    )
    return response.content


@tool
def find_attractions(destination: str, interests: str = "general sightseeing") -> str:
    """Find top attractions and activities at a destination.
    Provide interests like 'hiking', 'food', 'history', 'family' for personalized results."""
    return search_web.invoke(
        f"top attractions things to do {destination} for {interests} travelers"
    )


@tool
def get_travel_tips(destination: str) -> str:
    """Get practical travel tips: visa requirements, vaccinations, safety, best time to visit,
    local customs, and packing advice for a destination."""
    return search_web.invoke(
        f"{destination} travel tips visa requirements safety health packing advice 2025"
    )


@tool
def search_flights(origin: str, destination: str, date: str) -> str:
    """Look up flight route options and typical price ranges between two cities.
    Inputs: origin/destination (city or airport), date (e.g. 'June 15 2025')."""
    tavily = TavilySearchResults(max_results=2)
    results = tavily.invoke(
        f"flights from {origin} to {destination} on {date} cheapest options airlines"
    )
    if not results:
        return "No flight results found."
    return "\n\n".join([f"[{r['url']}]\n{r['content']}" for r in results])


# ── Master list ────────────────────────────────────────────────────────────────

ALL_TOOLS = [
    search_travel_docs,
    search_web,
    write_summary,
    check_weather,
    estimate_budget,
    find_attractions,
    get_travel_tips,
    search_flights,
]
