from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from tools.domain_tools import calculate_cagr, load_ev_charging_fixture


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _extract_tool_payload(result: Any) -> dict[str, Any]:
    """MCP CallToolResult içeriğini dict olarak çözümler."""
    content = getattr(result, "content", None) or []
    for item in content:
        text = getattr(item, "text", None)
        if text:
            try:
                parsed = json.loads(text)
                if isinstance(parsed, dict):
                    return parsed
                return {"result": parsed}
            except json.JSONDecodeError:
                return {"raw_text": text}
    return {}


async def _call_mcp_tool_async(
    tool_name: str,
    arguments: dict[str, Any],
    timeout_seconds: float = 20.0,
) -> dict[str, Any]:
    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "tools.mcp_server"],
        cwd=str(PROJECT_ROOT),
    )
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await asyncio.wait_for(
                session.call_tool(tool_name, arguments=arguments),
                timeout=timeout_seconds,
            )
            return _extract_tool_payload(result)


def call_mcp_tool(
    tool_name: str,
    arguments: dict[str, Any] | None = None,
    timeout_seconds: float = 20.0,
) -> dict[str, Any]:
    """
    Senkron wrapper: MCP aracını çağırır; hata olursa kontrollü fallback döner.
    """
    args = arguments or {}
    try:
        data = asyncio.run(
            _call_mcp_tool_async(
                tool_name=tool_name,
                arguments=args,
                timeout_seconds=timeout_seconds,
            )
        )
        return {"transport": "mcp", "tool": tool_name, "error": None, "data": data}
    except Exception as exc:
        # Kontrollü devam (graceful degradation)
        if tool_name == "get_ev_charging_fixture":
            fallback_data = load_ev_charging_fixture(
                fixture_name=args.get("fixture_name", "ev_charging_de.json")
            )
            return {
                "transport": "fallback_local",
                "tool": tool_name,
                "error": str(exc),
                "data": fallback_data,
            }
        if tool_name == "compute_cagr_tool":
            cagr = calculate_cagr(
                start_value=args.get("start_value"),
                end_value=args.get("end_value"),
                years_diff=args.get("years_diff", 0),
            )
            return {
                "transport": "fallback_local",
                "tool": tool_name,
                "error": str(exc),
                "data": {"cagr": cagr},
            }
        return {
            "transport": "error",
            "tool": tool_name,
            "error": str(exc),
            "data": {},
        }
