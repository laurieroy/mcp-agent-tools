"""Multi-turn Anthropic function-calling loop over MCP tools.

Run: uv run python -m src.client.agent_loop "your question"
"""

import asyncio
import os
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from anthropic import AsyncAnthropic
from dotenv import load_dotenv

from src.client.mcp_client import MCPClient

SYSTEM_PROMPT = (
    "You are an enterprise logistics operations assistant. Use the available tools "
    "for database lookups, live weather, and all arithmetic. Never guess numbers. "
    "When you have the information you need, give a concise operational summary."
)
MAX_TOKENS = 1024
DEFAULT_MAX_TURNS = 5


def max_turns_from_env() -> int:
    """Read AGENT_MAX_TURNS; default when unset, ValueError naming it when invalid."""
    raw = os.environ.get("AGENT_MAX_TURNS")
    if not raw:
        return DEFAULT_MAX_TURNS
    if not raw.strip().isdigit() or int(raw) < 1:
        raise ValueError("AGENT_MAX_TURNS must be a positive integer.")
    return int(raw)


@dataclass
class AgentResult:
    """Final answer plus the full message history and number of LLM turns used."""

    answer: str
    messages: list[dict[str, Any]]
    turns: int


@dataclass
class ToolCallEvent:
    """One tool dispatch: which turn, what was called, the raw return, and how long it took."""

    turn: int
    name: str
    arguments: dict[str, Any]
    output: str
    latency_ms: float


async def run_agent(
    prompt: str,
    client: MCPClient,
    llm: AsyncAnthropic,
    model: str,
    max_turns: int = DEFAULT_MAX_TURNS,
    on_tool_call: Callable[[ToolCallEvent], None] | None = None,
) -> AgentResult:
    """Run the tool-calling loop until the model gives a final answer or max_turns is hit."""
    tools = await client.list_tools()
    messages: list[dict[str, Any]] = [{"role": "user", "content": prompt}]

    for turn in range(1, max_turns + 1):
        response = await llm.messages.create(
            model=model,
            max_tokens=MAX_TOKENS,
            system=SYSTEM_PROMPT,
            thinking={"type": "disabled"},
            tools=tools,
            messages=messages,
        )
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "end_turn":
            answer = "".join(b.text for b in response.content if b.type == "text")
            if not answer.strip():
                answer = "Incomplete answer: the model returned an empty response."
            return AgentResult(answer, messages, turn)
        if response.stop_reason != "tool_use":
            answer = f"Incomplete answer: the model stopped early ({response.stop_reason})."
            return AgentResult(answer, messages, turn)

        tool_results = []
        for block in response.content:
            if block.type != "tool_use":
                continue
            start = time.perf_counter()
            output = await client.call_tool(block.name, block.input)
            latency_ms = (time.perf_counter() - start) * 1000
            if on_tool_call:
                on_tool_call(ToolCallEvent(turn, block.name, block.input, output, latency_ms))
            tool_results.append(
                {"type": "tool_result", "tool_use_id": block.id, "content": output}
            )
        messages.append({"role": "user", "content": tool_results})

    return AgentResult(
        f"Stopped after reaching max_turns={max_turns} without a final answer.",
        messages,
        max_turns,
    )


async def main(prompt: str) -> None:
    """CLI entry point: connect to the server and run one prompt."""
    load_dotenv()
    model = os.environ["AGENT_MODEL"]
    max_turns = max_turns_from_env()
    async with AsyncAnthropic() as llm, MCPClient() as client:
        result = await run_agent(prompt, client, llm, model, max_turns)
    print(result.answer)


if __name__ == "__main__":
    asyncio.run(main(" ".join(sys.argv[1:])))
