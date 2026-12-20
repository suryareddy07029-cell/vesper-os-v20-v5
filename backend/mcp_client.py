"""Live MCP Client Bridge with Tool Discovery (tools/list) and Tool Execution (tools/call)."""

from typing import Any, Dict
import httpx
from backend.config import settings


class MCPBridge:
    def _headers(self) -> Dict[str, str]:
        h = {"Content-Type": "application/json"}
        if settings.MCP_API_KEY:
            h["Authorization"] = f"Bearer {settings.MCP_API_KEY}"
        return h

    async def list_tools(self) -> Dict[str, Any]:
        if not settings.MCP_SERVER_URL:
            return {"status": "offline_or_unconfigured", "tools": []}
        async with httpx.AsyncClient(timeout=20.0) as client:
            r = await client.post(settings.MCP_SERVER_URL, headers=self._headers(), json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}})
            r.raise_for_status()
            return {"status": "ok", "tools": r.json().get("result", {}).get("tools", [])}

    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        if not settings.MCP_SERVER_URL:
            return {"status": "offline_or_unconfigured", "message": f"MCP tool '{tool_name}' requires MCP_SERVER_URL in .env."}
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.post(settings.MCP_SERVER_URL, headers=self._headers(), json={"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": tool_name, "arguments": arguments}})
            r.raise_for_status()
            return {"status": "ok", "result": r.json()}
