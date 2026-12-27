
import asyncio
import getpass

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


async def main():
    token = getpass.getpass("Enter your Bearer token: ").strip()

    if not token:
        print("Token cannot be empty.")
        return

    headers = {
        "Authorization": f"Bearer {token}"
    }

    url = "http://127.0.0.1:8000/mcp"

    print("\nConnecting to Twiggy Genie MCP...")

    try:
        async with streamablehttp_client(
            url,
            headers=headers
        ) as (read_stream, write_stream, _):

            async with ClientSession(
                read_stream,
                write_stream
            ) as session:

                await session.initialize()

                print("\nMCP connected successfully!")

                result = await session.list_tools()

                print("\nAVAILABLE MCP TOOLS:\n")

                for tool in result.tools:
                    print("--------------------------------")
                    print("Tool name:", tool.name)
                    print("Description:", tool.description)
                    print("Input schema:", tool.inputSchema)

                print("\nTotal tools:", len(result.tools))

    except Exception as error:
        print("\nMCP connection failed:")
        print(type(error).__name__, str(error))


if __name__ == "__main__":
    asyncio.run(main())
