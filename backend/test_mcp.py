
import asyncio

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


async def main():
    url = "http://127.0.0.1:8000/mcp"

    print("Connecting to Twiggy Genie MCP server...")

    async with streamablehttp_client(url) as (read_stream, write_stream, _):
        async with ClientSession(read_stream, write_stream) as session:

            await session.initialize()

            print("\nMCP connection successful!")

            result = await session.list_tools()

            print("\nAvailable MCP tools:")

            for tool in result.tools:
                print("-", tool.name)


if __name__ == "__main__":
    asyncio.run(main())
