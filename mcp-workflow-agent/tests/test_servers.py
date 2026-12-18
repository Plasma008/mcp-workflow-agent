import json
import sys

import pytest
from mcp import Client
from mcp.client.stdio import StdioServerParameters

from scripts import seed_db
from servers import docs_server, sqlite_server


@pytest.fixture(scope="session", autouse=True)
def seeded_db():
    seed_db.main()


async def call(server, tool, args=None):
    async with Client(server) as c:
        return await c.call_tool(tool, args or {})


def payload(result):
    return json.loads(result.content[0].text)


async def test_docs_lists_all_documents():
    r = await call(docs_server.mcp, "list_docs")
    assert "returns_policy.md" in str(r.structured_content)
    assert not r.is_error


async def test_docs_search_finds_refund_window():
    hits = docs_server.search_docs("refund window days")
    assert hits[0]["source"] == "returns_policy.md"
    assert "30 days" in hits[0]["text"]


async def test_docs_read_rejects_path_traversal():
    r = await call(docs_server.mcp, "read_doc", {"name": "../../pyproject.toml"})
    assert r.is_error


async def test_sqlite_counts_orders():
    r = await call(sqlite_server.mcp, "run_query", {"sql": "SELECT COUNT(*) FROM orders"})
    assert payload(r)["rows"] == [[200]]


async def test_sqlite_describe_table():
    cols = sqlite_server.describe_table("orders")
    assert {"id", "status", "total"} <= {c["name"] for c in cols}


@pytest.mark.parametrize("sql", [
    "DELETE FROM orders",
    "DROP TABLE orders",
    "SELECT 1; DROP TABLE orders",
    "INSERT INTO orders VALUES (1,1,'x','x',1)",
])
async def test_sqlite_rejects_writes(sql):
    r = await call(sqlite_server.mcp, "run_query", {"sql": sql})
    assert r.is_error


async def test_sqlite_rejects_write_hidden_in_cte():
    r = await call(sqlite_server.mcp, "run_query",
                   {"sql": "WITH x AS (SELECT 1) DELETE FROM orders"})
    assert r.is_error
    assert sqlite_server.run_query("SELECT COUNT(*) FROM orders")["rows"] == [[200]]


async def test_sqlite_server_over_real_stdio():
    params = StdioServerParameters(command=sys.executable, args=["-m", "servers.sqlite_server"])
    async with Client(params) as c:
        tools = {t.name for t in (await c.list_tools()).tools}
        assert tools == {"list_tables", "describe_table", "run_query"}
        r = await c.call_tool("run_query", {"sql": "SELECT COUNT(*) FROM customers"})
        assert payload(r)["rows"] == [[40]]
