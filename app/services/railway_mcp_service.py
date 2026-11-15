"""HTTP MCP client for the hosted Indian Railways Live Status server."""

import asyncio
from datetime import date

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from app.config import get_settings


async def _call_tool(name: str, arguments: dict) -> str:
    """Call a read-only tool on the hosted MCP server and collect text output."""
    async with streamable_http_client(get_settings().railway_mcp_url) as (
        read_stream,
        write_stream,
        _get_session_id,
    ):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            result = await session.call_tool(name, arguments)

    if result.isError:
        raise RuntimeError("The railway MCP server could not complete the request.")
    return "\n".join(
        item.text for item in result.content if getattr(item, "text", None)
    ).strip()


def call_railway_tool(name: str, arguments: dict) -> str:
    """Synchronous wrapper for the hosted MCP client, used by FastAPI routes."""
    return asyncio.run(_call_tool(name, arguments))


def get_train_live_status(train_number: str, travel_date: str | None = None) -> str:
    """Fetch live train status via the hosted Indian Railways MCP server."""
    start_day = 0
    if travel_date:
        try:
            journey_date = date.fromisoformat(travel_date)
            start_day = max(0, (date.today() - journey_date).days)
        except ValueError:
            start_day = 0

    return call_railway_tool(
        "get_live_train_status",
        {"train_number": train_number, "start_day": start_day},
    )
