"""Baseline agent: the same capabilities as the MCP agent, wired as in-process Python calls.

Tool definitions are hand-written and terse, which is how most direct integrations ship.
"""
from __future__ import annotations

import asyncio
import json
import sys

from agent.loop import run_agent
from servers import docs_server, sqlite_server

TOOLS = [
    {"name": "list_docs", "description": "List document names.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "read_doc", "description": "Read a document by file name.",
     "input_schema": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}},
    {"name": "search_docs", "description": "Keyword search over documents.",
     "input_schema": {"type": "object", "properties": {"query": {"type": "string"}, "limit": {"type": "integer"}},
                      "required": ["query"]}},
    {"name": "list_tables", "description": "List database tables.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "describe_table", "description": "Show a table's columns.",
     "input_schema": {"type": "object", "properties": {"table": {"type": "string"}}, "required": ["table"]}},
    {"name": "run_query", "description": "Run a read-only SELECT query.",
     "input_schema": {"type": "object", "properties": {"sql": {"type": "string"}}, "required": ["sql"]}},
]

FUNCTIONS = {
    "list_docs": docs_server.list_docs,
    "read_doc": docs_server.read_doc,
    "search_docs": docs_server.search_docs,
    "list_tables": sqlite_server.list_tables,
    "describe_table": sqlite_server.describe_table,
    "run_query": sqlite_server.run_query,
}


async def call_tool(name: str, args: dict) -> tuple[str, bool]:
    try:
        return json.dumps(FUNCTIONS[name](**args)), False
    except Exception as exc:
        return str(exc), True


async def run_direct(prompt: str) -> dict:
    out = await run_agent(prompt, TOOLS, call_tool)
    out["tool_def_chars"] = len(json.dumps(TOOLS))
    return out


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "How many orders are in 'shipped' status?"
    print(asyncio.run(run_direct(question)))
