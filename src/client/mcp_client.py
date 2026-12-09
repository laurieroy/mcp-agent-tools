"""MCP client: stdio transport, tool discovery, and tool dispatch."""

import sys
from contextlib import AsyncExitStack
from pathlib import Path
from typing import Any

from mcp import ClientSession, StdioServerParameters, stdio_client
from mcp.types import TextContent

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class MCPClient:
    """Spawns the MCP server as a child process and talks to it over stdio."""

    def __init__(self) -> None:
        self._stack = AsyncExitStack()
        self.session: ClientSession | None = None

    async def connect(self) -> None:
        """Start the server subprocess and initialize the MCP session."""
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "src.server.mcp_server"],
            cwd=str(PROJECT_ROOT),
        )
        async with AsyncExitStack() as stack:
            read, write = await stack.enter_async_context(stdio_client(params))
            session = await stack.enter_async_context(ClientSession(read, write))
            await session.initialize()
            self._stack = stack.pop_all()
        self.session = session

    async def list_tools(self) -> list[dict[str, Any]]:
        """Discover server tools and convert them to Anthropic tool definitions."""
        result = await self.session.list_tools()
        return [
            {
                "name": tool.name,
                "description": tool.description or "",
                "input_schema": tool.input_schema,
            }
            for tool in result.tools
        ]

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> str:
        """Invoke a tool and return its text output (errors returned as strings)."""
        try:
            result = await self.session.call_tool(name, arguments)
        except Exception:  # noqa: BLE001 - a transport failure must never crash the loop
            return f"Error calling tool {name}: Tool unavailable."
        text = "\n".join(c.text for c in result.content if isinstance(c, TextContent))
        if result.is_error:
            return f"Tool {name} failed: {text}"
        return text

    async def close(self) -> None:
        """Shut down the session and the server subprocess."""
        await self._stack.aclose()

    async def __aenter__(self) -> "MCPClient":
        await self.connect()
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.close()
