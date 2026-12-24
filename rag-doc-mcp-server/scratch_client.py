# scratch_client.py
import asyncio

from fastmcp import Client


async def main():
    async with Client("main.py") as client:
        tools = await client.list_tools()
        print("Tools:", [t.name for t in tools])

        r = await client.call_tool("upload_document", {"source": "sample.txt"})
        print("\nUPLOAD:", r.content[0].text)

        r = await client.call_tool("search_document", {"query": "What is the default password?"})
        print("\nSEARCH:\n", r.content[0].text)

        try:
            await client.call_tool("upload_document", {"source": "missing.pdf"})
        except Exception as e:
            print("\nExpected error:", e)


asyncio.run(main())