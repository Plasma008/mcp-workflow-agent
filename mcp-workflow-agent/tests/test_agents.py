import json
import sqlite3
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace

import pytest

from agent import loop
from agent.direct_agent import TOOLS, call_tool
from bench.run_bench import _ground_truth, is_correct
from servers.sqlite_server import DB_PATH

TASKS = json.loads(Path("bench/tasks.json").read_text(encoding="utf-8"))


async def test_direct_call_tool_returns_json_and_flags_errors():
    text, err = await call_tool("run_query", {"sql": "SELECT COUNT(*) FROM customers"})
    assert not err and json.loads(text)["rows"] == [[40]]
    text, err = await call_tool("run_query", {"sql": "DELETE FROM orders"})
    assert err and "SELECT" in text


@pytest.mark.parametrize("task", [t for t in TASKS if "expect_sql" in t], ids=lambda t: t["id"])
def test_ground_truth_queries_run(task):
    assert _ground_truth(task["expect_sql"])


@pytest.mark.parametrize("sql", [
    "SELECT SUM(o.total) FROM orders o GROUP BY o.customer_id ORDER BY 1 DESC LIMIT 2",
    "SELECT SUM(i.quantity * i.unit_price) FROM order_items i GROUP BY i.product_id ORDER BY 1 DESC LIMIT 2",
], ids=["customer", "product"])
def test_top_answers_are_not_tied(sql):
    with closing(sqlite3.connect(f"file:{DB_PATH.as_posix()}?mode=ro", uri=True)) as c:
        first, second = [r[0] for r in c.execute(sql).fetchall()]
    assert first > second


def test_is_correct_checks_text_and_sql():
    task = {"expect_text": ["30 days"], "expect_sql": "SELECT COUNT(*) FROM customers"}
    assert is_correct(task, "Refund window is 30 days and there are 40 customers.")
    assert not is_correct(task, "Refund window is 14 days and there are 40 customers.")
    assert not is_correct(task, "Refund window is 30 days and there are 41 customers.")


async def test_agent_loop_executes_tool_then_answers(monkeypatch):
    block = lambda **kw: SimpleNamespace(**kw)
    script = [
        SimpleNamespace(content=[block(type="tool_use", id="t1", name="run_query",
                                       input={"sql": "SELECT COUNT(*) FROM orders"})],
                        usage=SimpleNamespace(input_tokens=100, output_tokens=10)),
        SimpleNamespace(content=[block(type="text", text="There are 200 orders.")],
                        usage=SimpleNamespace(input_tokens=150, output_tokens=8)),
    ]
    seen = []

    class FakeMessages:
        async def create(self, **kwargs):
            seen.append(kwargs["messages"][-1])
            return script.pop(0)

    monkeypatch.setattr(loop.anthropic, "AsyncAnthropic", lambda: SimpleNamespace(messages=FakeMessages()))
    out = await loop.run_agent("How many orders?", TOOLS, call_tool)
    assert out["answer"] == "There are 200 orders."
    assert (out["tool_calls"], out["turns"]) == (1, 2)
    assert (out["input_tokens"], out["output_tokens"]) == (250, 18)
    result = seen[1]["content"][0]
    assert result["type"] == "tool_result" and "200" in result["content"] and not result["is_error"]
