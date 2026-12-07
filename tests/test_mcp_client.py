"""Tests 4-5: MCP client discovery and the agent loop."""

import copy
import json
from pathlib import Path

from anthropic.types import Message
from jsonschema import Draft202012Validator

from src.client.agent_loop import run_agent
from src.client.mcp_client import MCPClient

FIXTURES = Path(__file__).parent / "fixtures"
TOOL_USE_FIXTURE = json.loads((FIXTURES / "anthropic_tool_use_response.json").read_text())

EXPECTED_PARAMS = {
    "query_database": "sql_query",
    "get_current_weather": "city",
    "calculate_expression": "expression",
}


def tool_use_message(tool_id: str, name: str, tool_input: dict) -> Message:
    data = copy.deepcopy(TOOL_USE_FIXTURE)
    data["content"][0].update(id=tool_id, name=name, input=tool_input)
    return Message.model_validate(data)


def final_message(text: str, stop_reason: str = "end_turn") -> Message:
    data = copy.deepcopy(TOOL_USE_FIXTURE)
    data["content"] = [{"type": "text", "text": text}]
    data["stop_reason"] = stop_reason
    return Message.model_validate(data)


class FakeLLM:
    """Stands in for AsyncAnthropic: returns scripted Messages in order."""

    def __init__(self, responses: list[Message]) -> None:
        self.messages = self
        self.calls = 0
        self.requests: list[dict] = []
        self._responses = iter(responses)

    async def create(self, **kwargs) -> Message:
        self.calls += 1
        self.requests.append(kwargs)
        return next(self._responses)


async def test_dynamic_tool_discovery():
    async with MCPClient() as client:
        tools = await client.list_tools()

    assert {tool["name"] for tool in tools} == set(EXPECTED_PARAMS)
    for tool in tools:
        schema = tool["input_schema"]
        Draft202012Validator.check_schema(schema)
        assert tool["description"]
        assert schema["type"] == "object"
        assert schema["required"] == [EXPECTED_PARAMS[tool["name"]]]
        assert schema["properties"][EXPECTED_PARAMS[tool["name"]]]["type"] == "string"


async def test_flagged_tool_results_come_back_as_error_strings():
    async with MCPClient() as client:
        unknown = await client.call_tool("nope", {})
        missing_arg = await client.call_tool("calculate_expression", {})
        ok = await client.call_tool("calculate_expression", {"expression": "2 + 2"})

    assert unknown == "Tool nope failed: Unknown tool: nope"
    assert missing_arg.startswith("Tool calculate_expression failed: ")
    assert ok == "4"


async def test_multi_step_chained_loop():
    llm = FakeLLM([
        tool_use_message(
            "toolu_sql", "query_database", {"sql_query": "SELECT total FROM orders WHERE id = 4492"}
        ),
        tool_use_message("toolu_math", "calculate_expression", {"expression": "12800 * 35 / 1000"}),
        final_message("Insurance on order 4492 is $448.00."),
    ])

    async with MCPClient() as client:
        result = await run_agent("Insurance at 3.5% on order 4492?", client, llm, "test-model")

    assert result.answer == "Insurance on order 4492 is $448.00."
    assert result.turns <= 3
    assert llm.calls == result.turns
    assert result.messages[-1]["role"] == "assistant"
    tool_results = [
        block
        for message in result.messages
        if message["role"] == "user" and isinstance(message["content"], list)
        for block in message["content"]
    ]
    assert [(r["tool_use_id"], r["content"]) for r in tool_results] == [
        ("toolu_sql", "total\n12800.0"),
        ("toolu_math", "448.0"),
    ]


async def test_on_tool_call_reports_each_dispatch():
    sql_args = {"sql_query": "SELECT total FROM orders WHERE id = 4492"}
    math_args = {"expression": "12800 * 35 / 1000"}
    llm = FakeLLM([
        tool_use_message("toolu_sql", "query_database", sql_args),
        tool_use_message("toolu_math", "calculate_expression", math_args),
        final_message("Insurance on order 4492 is $448.00."),
    ])
    events = []

    async with MCPClient() as client:
        await run_agent(
            "Insurance at 3.5% on order 4492?", client, llm, "test-model", on_tool_call=events.append
        )

    assert [(e.turn, e.name, e.arguments, e.output) for e in events] == [
        (1, "query_database", sql_args, "total\n12800.0"),
        (2, "calculate_expression", math_args, "448.0"),
    ]
    assert all(e.latency_ms >= 0 for e in events)


async def test_loop_stops_at_max_turns():
    llm = FakeLLM([
        tool_use_message(f"toolu_{i}", "calculate_expression", {"expression": "1 + 1"})
        for i in range(3)
    ])

    async with MCPClient() as client:
        result = await run_agent("Loop forever", client, llm, "test-model", max_turns=2)

    assert llm.calls == 2
    assert result.turns == 2
    assert result.answer == "Stopped after reaching max_turns=2 without a final answer."


async def test_raising_tool_returns_safe_error_string(monkeypatch):
    llm = FakeLLM([
        tool_use_message("toolu_boom", "query_database", {"sql_query": "SELECT 1"}),
        final_message("The database is unavailable."),
    ])

    async def raise_error(*args, **kwargs):
        raise RuntimeError("Connection lost: /Users/someone/secret/enterprise_ops.db")

    async with MCPClient() as client:
        monkeypatch.setattr(client.session, "call_tool", raise_error)
        result = await run_agent("Check the database", client, llm, "test-model")

    assert result.answer == "The database is unavailable."
    tool_result = result.messages[2]["content"][0]
    assert tool_result["tool_use_id"] == "toolu_boom"
    assert tool_result["content"] == "Error calling tool query_database: Tool unavailable."


async def test_truncated_response_is_not_a_final_answer():
    llm = FakeLLM([final_message("Stock is sufficient and insurance is", "max_tokens")])

    async with MCPClient() as client:
        result = await run_agent("Summarize order 4492", client, llm, "test-model")

    assert llm.calls == 1
    assert result.turns == 1
    assert result.answer == "Incomplete answer: the model stopped early (max_tokens)."


async def test_every_request_disables_thinking():
    llm = FakeLLM([
        tool_use_message("toolu_math", "calculate_expression", {"expression": "1 + 1"}),
        final_message("2"),
    ])

    async with MCPClient() as client:
        await run_agent("What is 1 + 1?", client, llm, "test-model")

    assert [r.get("thinking") for r in llm.requests] == [{"type": "disabled"}] * 2


async def test_empty_end_turn_is_not_a_final_answer():
    llm = FakeLLM([
        tool_use_message("toolu_math", "calculate_expression", {"expression": "1 + 1"}),
        final_message(""),
    ])

    async with MCPClient() as client:
        result = await run_agent("What is 1 + 1?", client, llm, "test-model")

    assert result.answer == "Incomplete answer: the model returned an empty response."
