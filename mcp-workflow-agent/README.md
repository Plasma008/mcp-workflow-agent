# MCP Workflow Agent

![Python](https://img.shields.io/badge/Python-3.11+-blue)
![MCP](https://img.shields.io/badge/Protocol-MCP-purple)
![SQLite](https://img.shields.io/badge/DB-SQLite-lightgrey)
![LLM](https://img.shields.io/badge/LLM-Claude-orange)
![Tests](https://img.shields.io/badge/tests-21%20passing-brightgreen)

Two [Model Context Protocol](https://modelcontextprotocol.io) servers (a **docs** server and a read-only **SQLite** server), a Claude agent that discovers and uses their tools at runtime, and a benchmark that compares it with a baseline agent wired to the same functions through plain in-process calls.

```
                    stdio                     +--------------------+
   +--------------+ -------------------------> | docs MCP server    |  list_docs / read_doc / search_docs
   |  Claude      |                            +--------------------+
   |  agent loop  | -------------------------> +--------------------+
   +--------------+ stdio                      | SQLite MCP server  |  list_tables / describe_table / run_query
          ^                                    +--------------------+   (read-only)
          |  same tool-use loop
   +--------------+   in-process calls
   | direct agent | ---> the same Python functions, hand-written tool definitions
   +--------------+
```

## What it demonstrates

- Building MCP servers with the official Python SDK (v2, `MCPServer`)
- A client that spawns servers over stdio, discovers tools with `list_tools`, and routes calls
- **Safe tool design**: the SQL server opens the database with `mode=ro` plus `PRAGMA query_only`, accepts only a single `SELECT`/`WITH` statement, and caps rows; the docs server rejects path traversal. Both are covered by tests.
- A reproducible benchmark: tasks need both servers, and correctness is checked against ground truth computed from the database

## Quick start

```powershell
pip install -e ".[dev]"
python scripts/seed_db.py            # creates data/shop.db (deterministic demo data)
python -m pytest                     # 21 tests, no API key needed
Copy-Item .env.example .env          # add ANTHROPIC_API_KEY
python -m agent.mcp_agent "Which product has generated the most revenue?"
python -m bench.run_bench --runs 3   # MCP vs direct benchmark
```

## Benchmark

`bench/tasks.json` holds 6 tasks, some needing only docs, some only the database, some both (for example: *"what order total needs manager approval per policy, and how many orders exceed it?"*). Each task is run `--runs` times in both modes.

| Mode | Accuracy | Avg input tok | Avg output tok | Avg tool calls | Avg latency (s) |
|---|---|---|---|---|---|
| direct | TBD | TBD | TBD | TBD | TBD |
| mcp | TBD | TBD | TBD | TBD | TBD |

*Fill in from the output of `python -m bench.run_bench`.*

**Measured without the API** (tool definitions sent to the model on every request, same 6 capabilities):

| Mode | Tools | Tool-definition size |
|---|---|---|
| direct (hand-written, terse) | 6 | 960 chars |
| MCP (auto-generated from type hints and docstrings) | 6 | 1,458 chars |

### How to read the comparison

MCP does not make a model call cheaper by itself: the tokens that differ come from how the tool definitions are written (auto-generated schemas carry titles and fuller descriptions), not from the protocol. What MCP buys is reuse and interoperability. The same servers work unchanged in Claude Desktop, Claude Code, or any MCP client, and the agent discovers tools at runtime instead of hard-coding them. The benchmark quantifies the cost side of that trade, so take the numbers as specific to this tool set and model.

## Project structure

```
servers/    docs_server.py, sqlite_server.py   (MCP servers, runnable with python -m servers.<name>)
agent/      loop.py (shared tool-use loop), mcp_agent.py, direct_agent.py
bench/      tasks.json, run_bench.py
scripts/    seed_db.py
data/docs/  policy and runbook markdown used by the docs server
tests/      server behaviour, safety checks, agent loop (stubbed model)
```

## Use the servers from Claude Desktop / Claude Code

Add to your MCP config (adjust the path):

```json
{
  "mcpServers": {
    "shop-db": { "command": "python", "args": ["-m", "servers.sqlite_server"], "cwd": "D:/path/to/mcp-workflow-agent" },
    "shop-docs": { "command": "python", "args": ["-m", "servers.docs_server"], "cwd": "D:/path/to/mcp-workflow-agent" }
  }
}
```

## Configuration

`ANTHROPIC_API_KEY`, `LLM_MODEL` (default `claude-haiku-5-5`), optional `SHOP_DB` and `DOCS_DIR` to point the servers at your own data.

## Roadmap

- GitHub and Postgres servers alongside the demo ones
- Token-cost accounting in dollars per task
- Streamable HTTP transport and auth for remote servers
