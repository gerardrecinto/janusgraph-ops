"""Start the MCP server over stdio and call each tool once."""
import asyncio
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    params = StdioServerParameters(command=sys.executable, args=["-m", "janusops.mcp_server"])
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            tools = [t.name for t in (await s.list_tools()).tools]
            print("tools:", tools)
            for name, args in [("search_docs", {"term": "failover"}), ("related_docs", {"term": "failover"}), ("graph_stats", {})]:
                out = await s.call_tool(name, args)
                print(name, "->", out.content[0].text[:120].replace("\n", " "))


asyncio.run(main())
