"""MCP server over the graph. Read-only: three tools, no writes.

Run:  python -m janusops.mcp_server      (stdio)
"""
import asyncio
from mcp.server.fastmcp import FastMCP
from .conn import connect, run
from . import retrieve

mcp = FastMCP("janusgraph-ops")


def _with_client(fn):
    c = connect()
    try:
        return fn(c)
    finally:
        c.close()


def _clamp(n):
    return min(max(n, 1), 20)


@mcp.tool()
async def search_docs(term: str, limit: int = 5) -> list[str]:
    """Doc ids whose text contains the term (Elasticsearch-backed mixed index)."""
    return await asyncio.to_thread(_with_client, lambda c: retrieve.search(c, term, _clamp(limit)))


@mcp.tool()
async def related_docs(term: str, limit: int = 5) -> list[str]:
    """Docs that share an entity with the docs matching term (2-hop graph walk)."""
    return await asyncio.to_thread(_with_client, lambda c: retrieve.neighbors(c, term, _clamp(limit)))


@mcp.tool()
async def graph_stats() -> dict:
    """Vertex and edge counts by label."""
    def go(c):
        def counts(step):
            out = run(c, f"g.{step}().groupCount().by(label).next().collectEntries{{k,v->[(k.toString()):v]}}")
            return {k: v for d in out for k, v in d.items()}  # server streams a map one entry at a time
        return {"vertices": counts("V"), "edges": counts("E")}
    return await asyncio.to_thread(_with_client, go)


if __name__ == "__main__":
    mcp.run()
