"""Provider-facing tool-use loop shared by the MCP and direct agents."""
from __future__ import annotations

import os
import time
from typing import Awaitable, Callable

import anthropic
from dotenv import load_dotenv

load_dotenv()

MODEL = os.environ.get("LLM_MODEL", "claude-haiku-5-5")
SYSTEM = (
    "You are an operations assistant for an online shop. Use the tools to look up company "
    "policy documents and the orders database. Answer concisely and include the exact numbers "
    "you found. Only state facts you retrieved with tools."
)

# call_tool(name, arguments) -> (text, is_error)
ToolCaller = Callable[[str, dict], Awaitable[tuple[str, bool]]]


async def run_agent(prompt: str, tools: list[dict], call_tool: ToolCaller, max_turns: int = 8) -> dict:
    client = anthropic.AsyncAnthropic()
    messages: list[dict] = [{"role": "user", "content": prompt}]
    usage = {"input_tokens": 0, "output_tokens": 0}
    tool_calls = 0
    start = time.perf_counter()

    for turn in range(1, max_turns + 1):
        response = await client.messages.create(
            model=MODEL, max_tokens=1024, system=SYSTEM, tools=tools, messages=messages
        )
        usage["input_tokens"] += response.usage.input_tokens
        usage["output_tokens"] += response.usage.output_tokens
        messages.append({"role": "assistant", "content": response.content})

        uses = [b for b in response.content if b.type == "tool_use"]
        if not uses:
            answer = "".join(b.text for b in response.content if b.type == "text")
            return {"answer": answer, "turns": turn, "tool_calls": tool_calls,
                    "latency_s": time.perf_counter() - start, **usage}

        results = []
        for use in uses:
            tool_calls += 1
            text, is_error = await call_tool(use.name, dict(use.input))
            results.append({"type": "tool_result", "tool_use_id": use.id,
                            "content": text, "is_error": is_error})
        messages.append({"role": "user", "content": results})

    return {"answer": "", "turns": max_turns, "tool_calls": tool_calls,
            "latency_s": time.perf_counter() - start, "error": "max_turns reached", **usage}
