"""Run every task through the MCP agent and the direct agent; report tokens, calls, latency, accuracy.

Usage: python -m bench.run_bench [--runs 3] [--tasks bench/tasks.json]
Requires ANTHROPIC_API_KEY. Ground truth for expect_sql is computed live from the database.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sqlite3
import statistics as st
from contextlib import closing
from pathlib import Path

from agent.direct_agent import run_direct
from agent.loop import MODEL
from agent.mcp_agent import run_with_mcp
from servers.sqlite_server import DB_PATH

MODES = {"direct": run_direct, "mcp": run_with_mcp}


def _ground_truth(sql: str) -> str:
    with closing(sqlite3.connect(f"file:{DB_PATH.as_posix()}?mode=ro", uri=True)) as conn:
        value = conn.execute(sql).fetchone()[0]
    return str(value)


def is_correct(task: dict, answer: str) -> bool:
    normalized = answer.lower().replace(",", "")
    if any(t.lower() not in normalized for t in task.get("expect_text", [])):
        return False
    if "expect_sql" in task and _ground_truth(task["expect_sql"]).lower() not in normalized:
        return False
    return True


async def main(runs: int, tasks_path: str) -> None:
    tasks = json.loads(Path(tasks_path).read_text(encoding="utf-8"))
    rows: dict[str, list[dict]] = {m: [] for m in MODES}
    for task in tasks:
        for mode, fn in MODES.items():
            for i in range(runs):
                try:
                    out = await fn(task["prompt"])
                except Exception as exc:
                    out = {"answer": "", "error": repr(exc), "input_tokens": 0, "output_tokens": 0,
                           "tool_calls": 0, "latency_s": 0.0, "tool_def_chars": 0}
                out.update(task=task["id"], mode=mode, run=i, correct=is_correct(task, out["answer"]) if out["answer"] else False)
                rows[mode].append(out)
                print(f"{task['id']:<20} {mode:<7} run {i}: correct={out['correct']} "
                      f"in={out['input_tokens']} out={out['output_tokens']} calls={out['tool_calls']}")

    Path("bench/results.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")

    print(f"\nModel: {MODEL} | tasks: {len(tasks)} | runs per task: {runs}\n")
    print("| Mode | Accuracy | Avg input tok | Avg output tok | Avg tool calls | Avg latency (s) | Tool-def chars |")
    print("|---|---|---|---|---|---|---|")
    for mode, rs in rows.items():
        print(f"| {mode} | {sum(r['correct'] for r in rs) / len(rs):.0%} "
              f"| {st.mean(r['input_tokens'] for r in rs):.0f} "
              f"| {st.mean(r['output_tokens'] for r in rs):.0f} "
              f"| {st.mean(r['tool_calls'] for r in rs):.1f} "
              f"| {st.mean(r['latency_s'] for r in rs):.2f} "
              f"| {rs[0].get('tool_def_chars', 0)} |")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--tasks", default="bench/tasks.json")
    args = ap.parse_args()
    asyncio.run(main(args.runs, args.tasks))
