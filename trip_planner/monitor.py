"""
Agent monitoring via LangChain callbacks.

What gets logged (terminal + logs/run_<timestamp>.jsonl):
  • Every LLM call: which agent, prompt token count, response preview, latency
  • Every tool call: tool name, input args, output preview, latency
  • Every chain start/end: agent name, total duration
  • Errors: full exception with context

Usage:
    from trip_planner.monitor import make_callback
    config = {"configurable": {...}, "callbacks": [make_callback(thread_id)]}
"""

import json
import time
import sys
from pathlib import Path
from datetime import datetime, timezone
from typing import Any, Union
from uuid import UUID

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.outputs import LLMResult

# ── Log directory ──────────────────────────────────────────────────────────────

_LOGS_DIR = Path(__file__).parent.parent / "logs"
_LOGS_DIR.mkdir(exist_ok=True)

# ── ANSI colours for terminal ──────────────────────────────────────────────────

_C = {
    "reset":  "\033[0m",
    "bold":   "\033[1m",
    "dim":    "\033[2m",
    "cyan":   "\033[36m",
    "yellow": "\033[33m",
    "green":  "\033[32m",
    "red":    "\033[31m",
    "blue":   "\033[34m",
    "magenta":"\033[35m",
}

def _c(color: str, text: str) -> str:
    return f"{_C.get(color,'')}{text}{_C['reset']}"

# ── Pretty terminal printer ────────────────────────────────────────────────────

def _print(tag: str, color: str, msg: str, extra: str = "") -> None:
    ts = datetime.now().strftime("%H:%M:%S")
    line = f"{_c('dim', ts)}  {_c(color, f'[{tag}]'):30s}  {msg}"
    if extra:
        line += f"\n{_c('dim', '  ' + extra)}"
    print(line, flush=True)

def _preview(text: Any, max_chars: int = 120) -> str:
    s = str(text).replace("\n", " ").strip()
    return s[:max_chars] + ("…" if len(s) > max_chars else "")

# ── Callback handler ───────────────────────────────────────────────────────────

class AgentMonitor(BaseCallbackHandler):
    """Logs every LLM call and tool call for the trip-planner graph."""

    def __init__(self, thread_id: str):
        super().__init__()
        self.thread_id = thread_id
        ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        self._log_file = _LOGS_DIR / f"run_{ts}_{thread_id[:8]}.jsonl"
        self._timers: dict[str, float] = {}   # run_id → start_time

        _print("MONITOR", "cyan", f"Session started  thread={thread_id}")
        _print("MONITOR", "dim",  f"Log file → {self._log_file.name}")

    # ── helpers ────────────────────────────────────────────────────────────────

    def _write(self, record: dict) -> None:
        record["thread_id"] = self.thread_id
        record["ts"] = datetime.now(timezone.utc).isoformat()
        with self._log_file.open("a") as f:
            f.write(json.dumps(record) + "\n")

    def _elapsed(self, run_id: UUID) -> float:
        key = str(run_id)
        elapsed = round(time.perf_counter() - self._timers.pop(key, time.perf_counter()), 3)
        return elapsed

    # ── LLM events ────────────────────────────────────────────────────────────

    def on_llm_start(
        self, serialized: dict, prompts: list[str], *, run_id: UUID, **kwargs: Any
    ) -> None:
        self._timers[str(run_id)] = time.perf_counter()
        model = serialized.get("kwargs", {}).get("model_name", "unknown")
        _print("LLM  →", "blue", f"model={model}   input={_preview(prompts[-1])}")

    def on_llm_end(self, response: LLMResult, *, run_id: UUID, **kwargs: Any) -> None:
        elapsed = self._elapsed(run_id)
        text = ""
        if response.generations:
            text = getattr(response.generations[0][0], "text", "") or ""
        usage = response.llm_output or {}
        tokens = usage.get("token_usage", {})
        _print(
            "LLM  ←", "green",
            f"{elapsed}s   "
            f"in={tokens.get('prompt_tokens','?')} "
            f"out={tokens.get('completion_tokens','?')} tokens",
            _preview(text),
        )
        self._write({
            "event": "llm",
            "elapsed_s": elapsed,
            "output_preview": _preview(text, 300),
            "tokens": tokens,
        })

    def on_llm_error(
        self, error: BaseException, *, run_id: UUID, **kwargs: Any
    ) -> None:
        elapsed = self._elapsed(run_id)
        _print("LLM ERR", "red", f"{elapsed}s   {type(error).__name__}: {error}")
        self._write({"event": "llm_error", "elapsed_s": elapsed, "error": str(error)})

    # ── Tool events ───────────────────────────────────────────────────────────

    def on_tool_start(
        self,
        serialized: dict,
        input_str: str,
        *,
        run_id: UUID,
        **kwargs: Any,
    ) -> None:
        self._timers[str(run_id)] = time.perf_counter()
        name = serialized.get("name", "?")
        _print("TOOL →", "yellow", f"{name}   input={_preview(input_str)}")

    def on_tool_end(
        self, output: Any, *, run_id: UUID, **kwargs: Any
    ) -> None:
        elapsed = self._elapsed(run_id)
        _print("TOOL ←", "green", f"{elapsed}s   output={_preview(output)}")
        self._write({
            "event": "tool",
            "elapsed_s": elapsed,
            "output_preview": _preview(str(output), 300),
        })

    def on_tool_error(
        self, error: BaseException, *, run_id: UUID, **kwargs: Any
    ) -> None:
        elapsed = self._elapsed(run_id)
        _print("TOOL ERR", "red", f"{elapsed}s   {type(error).__name__}: {error}")
        self._write({"event": "tool_error", "elapsed_s": elapsed, "error": str(error)})

    # ── Chain (agent) events ──────────────────────────────────────────────────

    def on_chain_start(
        self,
        serialized: dict,
        inputs: dict,
        *,
        run_id: UUID,
        name: str | None = None,
        **kwargs: Any,
    ) -> None:
        self._timers[str(run_id)] = time.perf_counter()
        label = name or serialized.get("id", ["?"])[-1]
        if label not in ("RunnableSequence", "RunnableLambda", "ChannelWrite"):
            _print("CHAIN →", "magenta", label)

    def on_chain_end(
        self, outputs: dict, *, run_id: UUID, name: str | None = None, **kwargs: Any
    ) -> None:
        elapsed = self._elapsed(run_id)
        label = name or "chain"
        if label not in ("RunnableSequence", "RunnableLambda", "ChannelWrite"):
            _print("CHAIN ←", "magenta", f"{label}   {elapsed}s")
            self._write({"event": "chain_end", "chain": label, "elapsed_s": elapsed})

    def on_chain_error(
        self,
        error: BaseException,
        *,
        run_id: UUID,
        name: str | None = None,
        **kwargs: Any,
    ) -> None:
        elapsed = self._elapsed(run_id)
        label = name or "chain"
        _print("CHAIN ERR", "red", f"{label}   {elapsed}s   {type(error).__name__}: {error}")
        self._write({
            "event": "chain_error",
            "chain": label,
            "elapsed_s": elapsed,
            "error": str(error),
        })


# ── Public factory ─────────────────────────────────────────────────────────────

def make_callback(thread_id: str) -> AgentMonitor:
    """Return a fresh AgentMonitor for a single graph run."""
    return AgentMonitor(thread_id)
