
import asyncio
import getpass

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


async def main():
    token = getpass.getpass("Enter your evaluation Bearer token: ")
    order_id = input("Enter your order ID: ").strip()

    if not token.strip() or not order_id:
        print("Token and order ID cannot be empty.")
        return

    headers = {
        "Authorization": f"Bearer {token.strip()}"
    }

    url = "http://127.0.0.1:8000/mcp"

    print("\nConnecting with authentication...")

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

                print("MCP connection successful!")

                # Test Tool 8: cancel_order
                result = await session.call_tool(
                    "cancel_order",
                    {"order_id": int(order_id)}
                )

                print("\nTool execution result:")

                for item in result.content:
                    if hasattr(item, "text"):
                        print(item.text)

                if result.isError:
                    print("\nTool returned an error.")

    except Exception as error:
        print("\nAuthentication or connection failed:")
        print(type(error).__name__, str(error))


if __name__ == "__main__":
    asyncio.run(main())
