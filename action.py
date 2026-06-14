from __future__ import annotations

from schemas import ToolAction, ToolResult

from mcp_client import MCPClient


class ActionLayer:
    def __init__(self):
        self.client = MCPClient()

    async def initialize(self):
        await self.client.connect()

    async def execute(self, action: ToolAction) -> ToolResult:
        try:
            result = await self.client.call_tool(
                action.tool_name.value,
                action.arguments,
            )

            return ToolResult(
                tool_name=action.tool_name.value,
                success=True,
                output=result,
            )

        except Exception as e:
            return ToolResult(
                tool_name=action.tool_name.value,
                success=False,
                output=str(e),
            )

    async def shutdown(self):
        await self.client.close()
