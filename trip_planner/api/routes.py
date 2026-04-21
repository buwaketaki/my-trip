import json
from uuid import uuid4

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from langchain_core.messages import HumanMessage
from langgraph.types import Command
from pydantic import BaseModel

from ..graph import trip_planner
from ..monitor import make_callback

router = APIRouter()

# ── Friendly status messages shown to the user (no agent names exposed) ────────
_STATUS = {
    "rag_agent":           "Searching your travel history…",
    "research_agent":      "Researching your destination…",
    "budget_confirmation": "Preparing budget details…",
    "budget_agent":        "Analysing costs and flights…",
    "writer_agent":        "Writing your itinerary…",
}


class ChatRequest(BaseModel):
    message: str
    thread_id: str | None = None


class ReplyRequest(BaseModel):
    reply: str


def _stream_events(state_or_command, config: dict, thread_id: str, monitor=None):
    """Yields SSE events to the frontend.

    Frontend only ever sees:
      status       — friendly progress text, no agent names
      interrupt    — graph paused for budget confirmation
      final_answer — writer_agent's output (the trip plan)
      done         — graph reached END
      error        — something went wrong

    Everything else (agent messages, routing) is printed to the terminal.
    """
    import sys
    print(f"[GRAPH] Starting stream...", flush=True)
    run_config = {**config}
    if monitor:
        run_config["callbacks"] = [monitor]
    try:
        for chunk in trip_planner.stream(
            state_or_command, config=run_config, stream_mode="updates"
        ):
            print(f"[GRAPH] chunk keys: {list(chunk.keys())}", flush=True)

            # ── Interrupt — pause and ask the user ────────────────────────────
            if "__interrupt__" in chunk:
                interrupt_obj = chunk["__interrupt__"][0]
                print(f"\n[INTERRUPT] Budget confirmation requested\n{'─'*60}", flush=True)
                yield f"data: {json.dumps({'type': 'interrupt', 'thread_id': thread_id, 'message': interrupt_obj.value})}\n\n"
                return   # stop streaming; caller resumes via /reply

            for node_name, update in chunk.items():
                if node_name.startswith("_"):
                    continue

                print(f"[NODE] {node_name} → update keys: {list(update.keys()) if isinstance(update, dict) else type(update)}", flush=True)

                messages = update.get("messages", []) if isinstance(update, dict) else []
                content  = ""
                if messages:
                    content = getattr(messages[-1], "content", "") or ""

                # ── Terminal log (full agent output) ──────────────────────────
                if content and isinstance(content, str):
                    bar = "─" * 60
                    print(f"\n{bar}\n[{node_name.upper()}]\n{content}\n{bar}", flush=True)

                # ── Frontend: friendly status only ────────────────────────────
                if node_name in _STATUS:
                    yield f"data: {json.dumps({'type': 'status', 'message': _STATUS[node_name]})}\n\n"

                # ── Frontend: final answer from writer ────────────────────────
                if node_name == "writer_agent" and content and isinstance(content, str):
                    yield f"data: {json.dumps({'type': 'final_answer', 'content': content})}\n\n"

    except Exception as exc:
        import traceback
        print(f"\n[ERROR] {exc}", flush=True)
        traceback.print_exc()
        yield f"data: {json.dumps({'type': 'error', 'message': str(exc)})}\n\n"

    print("[GRAPH] Stream complete", flush=True)
    yield f"data: {json.dumps({'type': 'done'})}\n\n"


@router.post("/chat")
def chat(req: ChatRequest):
    thread_id = req.thread_id or str(uuid4())
    config    = {"configurable": {"thread_id": thread_id}}
    state = {
        "messages":          [HumanMessage(content=req.message)],
        "next":              "",
        "query":             req.message,
        "documents":         [],
        "final_answer":      "",
        "budget_confirmed":  False,
        "budget_preference": "",
        "called_agents":     [],
    }
    print(f"\n{'='*60}\n[NEW REQUEST] thread={thread_id}\n{req.message}\n{'='*60}")
    monitor = make_callback(thread_id)
    return StreamingResponse(
        _stream_events(state, config, thread_id, monitor),
        media_type="text/event-stream",
        headers={
            "X-Thread-Id":       thread_id,
            "Cache-Control":     "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/chat/{thread_id}/reply")
def resume(thread_id: str, req: ReplyRequest):
    config = {"configurable": {"thread_id": thread_id}}
    print(f"\n[RESUME] thread={thread_id} reply='{req.reply}'")
    monitor = make_callback(thread_id)
    return StreamingResponse(
        _stream_events(Command(resume=req.reply), config, thread_id, monitor),
        media_type="text/event-stream",
        headers={
            "Cache-Control":     "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
