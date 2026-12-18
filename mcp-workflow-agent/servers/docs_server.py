"""MCP server exposing a folder of markdown docs: list, read, and keyword search."""
from __future__ import annotations

import os
import re
from pathlib import Path

from mcp.server.mcpserver import MCPServer

DOCS_DIR = Path(os.environ.get("DOCS_DIR", Path(__file__).resolve().parent.parent / "data" / "docs"))

mcp = MCPServer("docs")


def _doc_names() -> list[str]:
    return sorted(p.name for p in DOCS_DIR.glob("*.md"))


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9$%]+", text.lower())


@mcp.tool()
def list_docs() -> list[str]:
    """List the names of all available documents."""
    return _doc_names()


@mcp.tool()
def read_doc(name: str) -> str:
    """Return the full text of one document by file name (e.g. 'returns_policy.md')."""
    if name not in _doc_names():
        raise ValueError(f"Unknown document '{name}'. Available: {', '.join(_doc_names())}")
    return (DOCS_DIR / name).read_text(encoding="utf-8")


@mcp.tool()
def search_docs(query: str, limit: int = 3) -> list[dict]:
    """Keyword-search all documents and return the best-matching paragraphs with their source file."""
    q = set(_tokens(query))
    if not q:
        return []
    hits = []
    for name in _doc_names():
        for para in (DOCS_DIR / name).read_text(encoding="utf-8").split("\n\n"):
            para = para.strip()
            if not para:
                continue
            overlap = len(q & set(_tokens(para)))
            if overlap:
                hits.append({"source": name, "score": overlap, "text": para})
    hits.sort(key=lambda h: h["score"], reverse=True)
    return hits[: max(1, min(limit, 10))]


if __name__ == "__main__":
    mcp.run("stdio")
