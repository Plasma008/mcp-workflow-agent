"""MCP server exposing a read-only SQLite database: schema inspection and SELECT queries."""
from __future__ import annotations

import os
import re
import sqlite3
from contextlib import closing
from pathlib import Path

from mcp.server.mcpserver import MCPServer

DB_PATH = Path(os.environ.get("SHOP_DB", Path(__file__).resolve().parent.parent / "data" / "shop.db"))
MAX_ROWS = 50

mcp = MCPServer("sqlite")

_READ_ONLY = re.compile(r"^\s*(select|with)\b", re.IGNORECASE)


def _connect() -> sqlite3.Connection:
    # mode=ro makes writes impossible at the driver level, even if the keyword check were bypassed.
    conn = sqlite3.connect(f"file:{DB_PATH.as_posix()}?mode=ro", uri=True)
    conn.execute("PRAGMA query_only = ON")
    return conn


@mcp.tool()
def list_tables() -> list[str]:
    """List all tables in the database."""
    with closing(_connect()) as conn:
        rows = conn.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()
    return [r[0] for r in rows]


@mcp.tool()
def describe_table(table: str) -> list[dict]:
    """Return the columns (name, type) of a table."""
    if table not in list_tables():
        raise ValueError(f"Unknown table '{table}'")
    with closing(_connect()) as conn:
        rows = conn.execute(f'PRAGMA table_info("{table}")').fetchall()
    return [{"name": r[1], "type": r[2]} for r in rows]


@mcp.tool()
def run_query(sql: str) -> dict:
    """Run a read-only SELECT query. Returns column names and up to 50 rows."""
    if not _READ_ONLY.match(sql) or ";" in sql.strip().rstrip(";"):
        raise ValueError("Only a single SELECT (or WITH ... SELECT) statement is allowed.")
    with closing(_connect()) as conn:
        cur = conn.execute(sql)
        columns = [d[0] for d in cur.description]
        rows = cur.fetchmany(MAX_ROWS)
    return {"columns": columns, "rows": [list(r) for r in rows], "truncated": len(rows) == MAX_ROWS}


if __name__ == "__main__":
    mcp.run("stdio")
