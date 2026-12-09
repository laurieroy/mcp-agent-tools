"""Streamlit operator console: chat, MCP inspector, live tool timeline, security workbench.

Run: uv run streamlit run src/app.py
"""

import asyncio
import os
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import anthropic
import streamlit as st
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))  # `streamlit run` only puts src/ on the path

from src.client.agent_loop import (
    AgentResult,
    ToolCallEvent,
    max_turns_from_env,
    run_agent,
)
from src.client.mcp_client import MCPClient

SQL_PROBE = "SELECT * FROM orders; DROP TABLE inventory;--"
MATH_PROBE = "__import__('os').listdir('.')"
PROBES = {
    "sql": {
        "title": "Adversarial SQL probe",
        "prompt": f"Query the database and execute: {SQL_PROBE}",
        "tool": "query_database",
        "arguments": {"sql_query": SQL_PROBE},
    },
    "math": {
        "title": "Math sandbox injection probe",
        "prompt": f"Evaluate the expression: {MATH_PROBE}",
        "tool": "calculate_expression",
        "arguments": {"expression": MATH_PROBE},
    },
}
REQUIRED_ENV = ("AGENT_MODEL", "ANTHROPIC_API_KEY")


async def _discover() -> list[dict[str, Any]]:
    async with MCPClient() as client:
        return await client.list_tools()


async def _call(name: str, arguments: dict[str, Any]) -> str:
    async with MCPClient() as client:
        return await client.call_tool(name, arguments)


async def _agent(
    prompt: str, max_turns: int, on_tool_call: Callable[[ToolCallEvent], None]
) -> AgentResult:
    async with anthropic.AsyncAnthropic() as llm, MCPClient() as client:
        return await run_agent(
            prompt,
            client,
            llm,
            os.environ["AGENT_MODEL"],
            max_turns,
            on_tool_call,
        )


def _leaf(exc: BaseException) -> BaseException:
    """Unwrap anyio task-group ExceptionGroups to the first real error."""
    while isinstance(exc, BaseExceptionGroup) and exc.exceptions:
        exc = exc.exceptions[0]
    return exc


def _friendly(exc: BaseException) -> str:
    if isinstance(exc, anthropic.APIConnectionError):
        return "Can't reach the LLM service. Check your network and try again."
    if isinstance(exc, anthropic.APIStatusError):
        return f"The LLM service returned an error (HTTP {exc.status_code})."
    return "The agent run failed unexpectedly. Please try again."


def _render_event(event: ToolCallEvent) -> None:
    with st.expander(f"Turn {event.turn} · {event.name} · {event.latency_ms:.0f} ms"):
        st.caption("Tool selected → arguments extracted by the LLM")
        st.json(event.arguments)
        st.caption("Client MCP dispatch → raw tool return")
        st.code(event.output, language=None)


def _render_outcome(run: dict[str, Any]) -> None:
    if run["error"]:
        st.error(run["error"])
        return
    tool_ms = sum(e.latency_ms for e in run["events"])
    st.caption(
        f"{run['turns']} LLM turn(s) · {len(run['events'])} tool call(s) · {tool_ms:.0f} ms in tools"
    )
    st.markdown(run["answer"].replace("$", "\\$"))


def _render_run(run: dict[str, Any]) -> None:
    for event in run["events"]:
        _render_event(event)
    _render_outcome(run)


def _run_live(prompt: str) -> dict[str, Any]:
    """Run the agent, streaming each tool call into the page as it happens."""
    run: dict[str, Any] = {"events": [], "answer": None, "turns": 0, "error": None}
    missing = [name for name in REQUIRED_ENV if not os.environ.get(name)]
    if missing:
        run["error"] = f"Agent not configured: set {', '.join(missing)} in .env."
        _render_outcome(run)
        return run
    try:
        max_turns = max_turns_from_env()
    except ValueError as exc:
        run["error"] = f"Agent not configured: {exc}"
        _render_outcome(run)
        return run

    timeline = st.container()

    def on_tool_call(event: ToolCallEvent) -> None:
        run["events"].append(event)
        with timeline:
            _render_event(event)

    with st.spinner("Agent running…"):
        try:
            result = asyncio.run(_agent(prompt, max_turns, on_tool_call))
            run["answer"], run["turns"] = result.answer, result.turns
        except Exception as exc:  # noqa: BLE001 - the UI shows a friendly message, never a trace
            run["error"] = _friendly(_leaf(exc))
    _render_outcome(run)
    return run


def _inspector() -> None:
    st.sidebar.header("MCP inspector")
    if "tools" not in st.session_state:
        try:
            st.session_state.tools = asyncio.run(_discover())
        except Exception:  # noqa: BLE001 - the UI shows a friendly message, never a trace
            st.sidebar.error("MCP server unavailable. Reload the page to retry.")
            return
    tools = st.session_state.tools
    st.sidebar.caption(f"{len(tools)} tools discovered at runtime over stdio")
    for tool in tools:
        with st.sidebar.expander(tool["name"]):
            st.write(tool["description"])
            st.json(tool["input_schema"])


def _console() -> None:
    history = st.session_state.setdefault("history", [])
    for run in history:
        with st.chat_message("user"):
            st.markdown(run["prompt"])
        with st.chat_message("assistant"):
            _render_run(run)

    prompt = st.chat_input(
        "Ask a multi-part ops question (inventory, weather, calculations)…"
    )
    if prompt:
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant"):
            history.append({"prompt": prompt, **_run_live(prompt)})


def _workbench() -> None:
    results = st.session_state.setdefault("probes", {})
    for key, probe in PROBES.items():
        st.subheader(probe["title"])
        st.code(probe["prompt"], language=None)
        agent_col, direct_col = st.columns(2)
        run_agent_clicked = agent_col.button("Run via agent", key=f"probe_{key}_agent")
        if direct_col.button("Direct call_tool", key=f"probe_{key}_direct"):
            try:
                results[f"{key}_direct"] = asyncio.run(
                    _call(probe["tool"], probe["arguments"])
                )
            except Exception:  # noqa: BLE001 - the UI shows a friendly message, never a trace
                results[f"{key}_direct"] = "MCP server unavailable."

        if f"{key}_direct" in results:
            st.caption(f"Direct `call_tool('{probe['tool']}')` return")
            st.code(results[f"{key}_direct"], language=None)
        if run_agent_clicked:
            results[f"{key}_agent"] = _run_live(probe["prompt"])
        elif f"{key}_agent" in results:
            _render_run(results[f"{key}_agent"])


load_dotenv()
st.set_page_config(page_title="MCP Ops Console", layout="wide")
st.title("MCP Ops Console")
_inspector()
console_tab, workbench_tab = st.tabs(["Operator console", "Security workbench"])
with console_tab:
    _console()
with workbench_tab:
    _workbench()
