from __future__ import annotations

import sys
from contextlib import AsyncExitStack
from pathlib import Path

from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client


class MCPClient:
    def __init__(self):
        self.session = None
        self.exit_stack = AsyncExitStack()

    async def connect(self):
        # Use the current Python executable to spawn the MCP server process
        # This avoids requiring the `uv` binary to be installed on the host.
        server_params = StdioServerParameters(
            command=sys.executable,
            args=["mcp_server.py"],
            cwd=str(Path.cwd()),
        )

        read, write = await self.exit_stack.enter_async_context(
            stdio_client(server_params)
        )

        self.session = await self.exit_stack.enter_async_context(
            ClientSession(read, write)
        )

        await self.session.initialize()

    async def call_tool(self, tool_name: str, arguments: dict):
        if self.session is None:
            raise RuntimeError("MCP client is not connected")

        return await self.session.call_tool(tool_name, arguments)

    async def close(self):
        await self.exit_stack.aclose()
