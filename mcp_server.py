from __future__ import annotations

import json
import os
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx
import mcp.types as types
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server

STATE_DIR = Path("state")
STATE_DIR.mkdir(exist_ok=True)

ROOT_DIR = Path.cwd()


def build_tool_definitions() -> list[types.Tool]:
    return [
        types.Tool(
            name="web_search",
            description="Search the web and return relevant snippets and URLs.",
            inputSchema={
                "type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"],
                "additionalProperties": False,
            },
            outputSchema={
                "type": "object",
                "properties": {
                    "results": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "title": {"type": "string"},
                                "snippet": {"type": "string"},
                                "url": {"type": "string"},
                            },
                            "required": ["title", "snippet", "url"],
                            "additionalProperties": True,
                        },
                    }
                },
                "required": ["results"],
                "additionalProperties": False,
            },
        ),
        types.Tool(
            name="fetch_url",
            description="Fetch the content of a public URL and return the page text.",
            inputSchema={
                "type": "object",
                "properties": {"url": {"type": "string"}},
                "required": ["url"],
                "additionalProperties": False,
            },
            outputSchema={
                "type": "object",
                "properties": {"content": {"type": "string"}},
                "required": ["content"],
                "additionalProperties": False,
            },
        ),
        types.Tool(
            name="read_file",
            description="Read a local file from the agent workspace.",
            inputSchema={
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
                "additionalProperties": False,
            },
            outputSchema={"type": "object", "properties": {"content": {"type": "string"}}, "required": ["content"], "additionalProperties": False},
        ),
        types.Tool(
            name="list_dir",
            description="List directory contents at a path relative to the workspace.",
            inputSchema={
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
                "additionalProperties": False,
            },
            outputSchema={
                "type": "object",
                "properties": {"entries": {"type": "array", "items": {"type": "string"}}},
                "required": ["entries"],
                "additionalProperties": False,
            },
        ),
        types.Tool(
            name="create_file",
            description="Create a file with content, creating parent directories as needed.",
            inputSchema={
                "type": "object",
                "properties": {"path": {"type": "string"}, "content": {"type": "string"}},
                "required": ["path", "content"],
                "additionalProperties": False,
            },
            outputSchema={"type": "object", "properties": {"message": {"type": "string"}}, "required": ["message"], "additionalProperties": False},
        ),
        types.Tool(
            name="update_file",
            description="Overwrite an existing file with new content.",
            inputSchema={
                "type": "object",
                "properties": {"path": {"type": "string"}, "content": {"type": "string"}},
                "required": ["path", "content"],
                "additionalProperties": False,
            },
            outputSchema={"type": "object", "properties": {"message": {"type": "string"}}, "required": ["message"], "additionalProperties": False},
        ),
        types.Tool(
            name="edit_file",
            description="Edit an existing file using a search and replacement pattern.",
            inputSchema={
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "search_text": {"type": "string"},
                    "replacement_text": {"type": "string"},
                },
                "required": ["path", "search_text", "replacement_text"],
                "additionalProperties": False,
            },
            outputSchema={"type": "object", "properties": {"message": {"type": "string"}}, "required": ["message"], "additionalProperties": False},
        ),
        types.Tool(
            name="get_time",
            description="Return the current time for an optional IANA timezone.",
            inputSchema={
                "type": "object",
                "properties": {"timezone": {"type": "string"}},
                "required": [],
                "additionalProperties": False,
            },
            outputSchema={"type": "object", "properties": {"timestamp": {"type": "string"}}, "required": ["timestamp"], "additionalProperties": False},
        ),
        types.Tool(
            name="currency_convert",
            description="Convert currency values between two currency codes.",
            inputSchema={
                "type": "object",
                "properties": {
                    "amount": {"type": "number"},
                    "from_currency": {"type": "string"},
                    "to_currency": {"type": "string"},
                },
                "required": ["amount", "from_currency", "to_currency"],
                "additionalProperties": False,
            },
            outputSchema={
                "type": "object",
                "properties": {
                    "amount": {"type": "number"},
                    "from_currency": {"type": "string"},
                    "to_currency": {"type": "string"},
                    "converted_amount": {"type": "number"},
                    "rate": {"type": "number"},
                },
                "required": ["amount", "from_currency", "to_currency", "converted_amount", "rate"],
                "additionalProperties": False,
            },
        ),
    ]


async def run_web_search(query: str) -> dict[str, list[dict[str, str]]]:
    query_text = query.strip()
    results: list[dict[str, str]] = []

    try:
        from ddgs import DDGS

        with DDGS() as ddgs:
            for item in ddgs.search(query_text, safesearch="Off", timelimit="y", max_results=6):
                title = item.get("title") or item.get("text") or ""
                href = item.get("href") or item.get("url") or ""
                body = item.get("body") or item.get("snippet") or ""
                results.append({"title": title, "snippet": body, "url": href})
                if len(results) >= 6:
                    break

    except Exception:
        search_url = "https://html.duckduckgo.com/html/"
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.post(search_url, data={"q": query_text})
            text = response.text
            entries = re.findall(r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>', text, re.S)
            for href, html_title in entries[:6]:
                title = re.sub(r'<.*?>', '', html_title).strip()
                snippet_match = re.search(rf'<a[^>]+href="{re.escape(href)}"[^>]*>.*?</a>.*?<a[^>]+class="result__snippet"[^>]*>(.*?)</a>', text, re.S)
                snippet = re.sub(r'<.*?>', '', snippet_match.group(1)).strip() if snippet_match else ''
                results.append({'title': title, 'snippet': snippet, 'url': href})

    return {"results": results}


async def run_fetch_url(url: str) -> dict[str, str]:
    try:
        from crawl4ai import Client as Crawl4AIClient

        client = Crawl4AIClient(api_key=os.environ.get("TAVILY_API_KEY", ""))
        page = client.crawl_one(url=url)
        return {"content": page.text}
    except Exception:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url)
            response.raise_for_status()
            return {"content": response.text}


def to_workspace_path(path: str) -> Path:
    target = (ROOT_DIR / path).resolve()
    if ROOT_DIR not in target.parents and target != ROOT_DIR:
        raise ValueError("Path outside workspace is not allowed")
    return target


async def run_tool(tool_name: str, arguments: dict) -> dict:
    if tool_name == "web_search":
        return await run_web_search(arguments["query"])

    if tool_name == "fetch_url":
        return await run_fetch_url(arguments["url"])

    if tool_name == "read_file":
        path = to_workspace_path(arguments["path"])
        return {"content": path.read_text(encoding="utf-8")}

    if tool_name == "list_dir":
        path = to_workspace_path(arguments["path"])
        return {"entries": [entry.name for entry in path.iterdir()]}

    if tool_name == "create_file":
        path = to_workspace_path(arguments["path"])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(arguments["content"], encoding="utf-8")
        return {"message": f"Created file {path}"}

    if tool_name == "update_file":
        path = to_workspace_path(arguments["path"])
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")
        path.write_text(arguments["content"], encoding="utf-8")
        return {"message": f"Updated file {path}"}

    if tool_name == "edit_file":
        path = to_workspace_path(arguments["path"])
        content = path.read_text(encoding="utf-8")
        search_text = arguments["search_text"]
        replacement_text = arguments["replacement_text"]
        if search_text not in content:
            raise ValueError("Search text not found in file")
        path.write_text(content.replace(search_text, replacement_text), encoding="utf-8")
        return {"message": f"Edited file {path}"}

    if tool_name == "get_time":
        timezone = arguments.get("timezone", "UTC")
        tz = ZoneInfo(timezone) if timezone else ZoneInfo("UTC")
        return {"timestamp": datetime.now(tz).isoformat()}

    if tool_name == "currency_convert":
        amount = float(arguments["amount"])
        source = arguments["from_currency"].upper()
        target = arguments["to_currency"].upper()
        if source == target:
            return {"amount": amount, "from_currency": source, "to_currency": target, "converted_amount": amount, "rate": 1.0}

        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.get(
                "https://api.exchangerate.host/convert",
                params={"from": source, "to": target, "amount": amount},
            )
            data = response.json()
            converted = data.get("result", amount)
            rate = data.get("info", {}).get("rate", converted / amount if amount != 0 else 0)
            return {
                "amount": amount,
                "from_currency": source,
                "to_currency": target,
                "converted_amount": converted,
                "rate": rate,
            }

    raise ValueError(f"Unsupported tool: {tool_name}")


def create_server() -> Server[None, types.ServerRequest]:
    server = Server(
        name="research-agent-mcp-server",
        version="0.1.0",
        instructions="MCP stdio server powering the autonomous research agent.",
    )

    @server.list_tools()
    async def list_tools(_: types.ListToolsRequest | None = None):
        return types.ListToolsResult(tools=build_tool_definitions())

    @server.call_tool()
    async def handle_call(tool_name: str, arguments: dict):
        result = await run_tool(tool_name, arguments)
        return {"structuredContent": result, "content": json.dumps(result)}

    return server


async def main():
    server = create_server()
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options(),
            raise_exceptions=True,
        )


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
