"""MCP server exposing the three ops tools over stdio.

Run: uv run python -m src.server.mcp_server
"""

import sqlite3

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


@mcp.tool()
def query_database(sql_query: str) -> str:
    """Run a single read-only SQL SELECT against the enterprise operations SQLite database.

    Use this for inventory levels, orders, customers, and products.
    Tables: customers(id, name, email, city), products(id, sku, name, unit_price),
    orders(id, customer_id, sku, quantity, order_date, status, total),
    inventory(id, sku, warehouse_city, quantity).
    Only SELECT is allowed; any write or schema change is rejected.
    """
    try:
        return sql_tool.query_database(sql_query)
    except Exception as exc:
        return _error("query_database", exc)


@mcp.tool()
async def get_current_weather(city: str) -> str:
    """Get live current weather for a city: temperature, conditions, precipitation, wind speed.

    Use this to judge whether weather (e.g. rainfall) may delay ground dispatch.
    """
    try:
        return await weather_tool.get_current_weather(city)
    except Exception as exc:
        return _error("get_current_weather", exc)


@mcp.tool()
def calculate_expression(expression: str) -> str:
    """Evaluate an arithmetic expression exactly, e.g. '12800 * 0.035' or 'sqrt(2) + 3**2'.

    Supports + - * / ** %, parentheses, pi, e, and math functions
    (sqrt, sin, cos, tan, log, log10, exp, abs, round, floor, ceil, factorial).
    Use this for any calculation instead of doing math yourself.
    """
    try:
        return math_tool.calculate_expression(expression)
    except Exception as exc:
        return _error("calculate_expression", exc)


if __name__ == "__main__":
    mcp.run(transport="stdio")
