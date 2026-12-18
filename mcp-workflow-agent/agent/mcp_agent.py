"""Agent whose tools come from MCP servers discovered at runtime over stdio."""
from __future__ import annotations

import asyncio
import json
import sys
from contextlib import AsyncExitStack

from mcp import Client
from mcp.client.stdio import StdioServerParameters

from agent.loop import run_agent

SERVER_MODULES = ["servers.docs_server", "servers.sqlite_server"]


async def run_with_mcp(prompt: str) -> dict:
    async with AsyncExitStack() as stack:
        routes: dict[str, Client] = {}
        tools: list[dict] = []
        for module in SERVER_MODULES:
            params = StdioServerParameters(command=sys.executable, args=["-m", module])
            client = await stack.enter_async_context(Client(params))
            for t in (await client.list_tools()).tools:
                routes[t.name] = client
                tools.append({"name": t.name, "description": t.description or "",
                              "input_schema": t.input_schema})

        async def call_tool(name: str, args: dict) -> tuple[str, bool]:
            result = await routes[name].call_tool(name, args)
            text = "\n".join(c.text for c in result.content if c.type == "text")
            return text, bool(result.is_error)

        out = await run_agent(prompt, tools, call_tool)
        out["tool_def_chars"] = len(json.dumps(tools))
        return out


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "How many orders are in 'shipped' status?"
    print(asyncio.run(run_with_mcp(question)))
