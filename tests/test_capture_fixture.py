"""Capture script: validate the tool-use response before replacing the fixture."""

import copy
import json
from pathlib import Path

import httpx
import pytest

from scripts import capture_anthropic_fixture as capture

FIXTURES = Path(__file__).parent / "fixtures"
TOOL_USE_FIXTURE = json.loads((FIXTURES / "anthropic_tool_use_response.json").read_text())


def mutated(**changes) -> dict:
    data = copy.deepcopy(TOOL_USE_FIXTURE)
    data.update(changes)
    return data


def with_block(**changes) -> dict:
    data = copy.deepcopy(TOOL_USE_FIXTURE)
    data["content"][0].update(changes)
    return data


def test_captured_fixture_is_valid():
    assert capture.validate_tool_use(TOOL_USE_FIXTURE) is None


@pytest.mark.parametrize(
    "data",
    [
        mutated(stop_reason="max_tokens"),
        mutated(content=[{"type": "text", "text": "It is sunny."}]),
        mutated(content=[{"type": "thinking", "thinking": "", "signature": "sig"}]
                + TOOL_USE_FIXTURE["content"]),
        with_block(name="query_database"),
        with_block(input={}),
        with_block(input={"city": "  "}),
    ],
    ids=["max_tokens", "text_only", "thinking_first", "wrong_tool", "no_city", "blank_city"],
)
def test_invalid_responses_are_rejected(data):
    assert capture.validate_tool_use(data) is not None


def test_request_disables_thinking():
    assert capture.request_body("test-model")["thinking"] == {"type": "disabled"}


def test_request_forces_weather_tool_call():
    assert capture.request_body("test-model")["tool_choice"] == {
        "type": "tool",
        "name": "get_current_weather",
    }


def test_invalid_response_does_not_replace_fixture(monkeypatch, tmp_path):
    fixture = tmp_path / "fixture.json"
    fixture.write_text("original")
    monkeypatch.setattr(capture, "FIXTURE_PATH", fixture)
    monkeypatch.setattr(capture, "load_dotenv", lambda: None)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setenv("AGENT_MODEL", "test-model")
    response = httpx.Response(
        200, json=mutated(stop_reason="max_tokens"), request=httpx.Request("POST", "https://test")
    )
    monkeypatch.setattr(capture.httpx, "post", lambda *args, **kwargs: response)

    with pytest.raises(SystemExit):
        capture.main()

    assert fixture.read_text() == "original"
