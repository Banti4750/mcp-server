"""Use the tools in a fixed order and choose a guide by hand."""

import asyncio
from pathlib import Path
import sys

PROJECT_DIR = Path(__file__).resolve().parent

from fastmcp import Client
SERVER_FILE = PROJECT_DIR / "docs.py"

if not SERVER_FILE.exists():
    raise FileNotFoundError(f"Server file not found: {SERVER_FILE}")

print(f"Starting MCP server: {SERVER_FILE}")


async def main():
    async with Client(transport=SERVER_FILE) as client:
        tools = await client.list_tools()
        for tool in tools:
            print(tool.name)

        search_result = await client.call_tool(
            name="search_docs", arguments={"query": "python/langchain/mcp"}
        )
        for url in search_result.data:
            print(url)

        guide_url = input("Paste a URL from the results: ").strip()
        page = await client.call_tool(name="read_doc", arguments={"url": guide_url})
        print(page.data)

if __name__ == "__main__":
    asyncio.run(main())