"""MCP server exposing the three ops tools over stdio.

Run: uv run python -m src.server.mcp_server
"""

import functools
import inspect
import sqlite3
from collections.abc import Callable
from typing import Any

import httpx
from mcp.server.mcpserver import MCPServer

from src.server.tools import math_tool, sql_tool, weather_tool
from src.server.tools.errors import ToolInputError

mcp = MCPServer("enterprise-ops-tools")


def _error(tool: str, exc: Exception) -> str:
    """Format a tool failure as a short error string for the model."""
    if isinstance(exc, ToolInputError):
        return f"Error in {tool}: {exc}"
    if isinstance(exc, ValueError):
        category = "Invalid input or unavailable data"
    elif isinstance(exc, sqlite3.Error):
        category = "Database unavailable"
    elif isinstance(exc, httpx.HTTPError):
        category = "Weather service unavailable"
    else:
        category = "Tool unavailable"
    return f"Error in {tool}: {category}."


def safe_tool(fn: Callable[..., Any]) -> Callable[..., Any]:
    """Return tool failures to the model as error strings instead of raising.

    Keeps sync tools sync (MCPServer runs them on a worker thread) and async tools async.
    """
    if inspect.iscoroutinefunction(fn):

        @functools.wraps(fn)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            try:
                return await fn(*args, **kwargs)
            except Exception as exc:  # noqa: BLE001 - a tool failure must never crash the loop
                return _error(fn.__name__, exc)

        return async_wrapper

    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return fn(*args, **kwargs)
        except Exception as exc:  # noqa: BLE001 - a tool failure must never crash the loop
            return _error(fn.__name__, exc)

    return wrapper


@mcp.tool()
@safe_tool
def query_database(sql_query: str) -> str:
    """Run a single read-only SQL SELECT against the enterprise operations SQLite database.

    Use this for inventory levels, orders, customers, and products.
    Tables: customers(id, name, email, city), products(id, sku, name, unit_price),
    orders(id, customer_id, sku, quantity, order_date, status, total),
    inventory(id, sku, warehouse_city, quantity).
    Only SELECT is allowed; any write or schema change is rejected.
    """
    return sql_tool.query_database(sql_query)


@mcp.tool()
@safe_tool
async def get_current_weather(city: str) -> str:
    """Get live current weather for a city in US units: temperature (°F), conditions,
    precipitation (inch), wind speed (mph).

    Use this to judge whether weather (e.g. rainfall) may delay ground dispatch.
    """
    return await weather_tool.get_current_weather(city)


@mcp.tool()
@safe_tool
def calculate_expression(expression: str) -> str:
    """Evaluate an arithmetic expression exactly, e.g. '12800 * 0.035' or 'sqrt(2) + 3**2'.

    Supports + - * / ** %, parentheses, pi, e, and math functions
    (sqrt, sin, cos, tan, log, log10, exp, abs, round, floor, ceil, factorial).
    Use this for any calculation instead of doing math yourself.
    """
    return math_tool.calculate_expression(expression)


if __name__ == "__main__":
    mcp.run(transport="stdio")
