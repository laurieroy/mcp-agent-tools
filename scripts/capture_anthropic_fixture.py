import json
import os
from pathlib import Path

import httpx
from dotenv import load_dotenv

FIXTURE_PATH = Path("tests/fixtures/anthropic_tool_use_response.json")


def request_body(model: str) -> dict:
    return {
        "model": model,
        "max_tokens": 512,
        "thinking": {"type": "disabled"},
        "tools": [
            {
                "name": "get_current_weather",
                "description": "Get current weather for a city.",
                "input_schema": {
                    "type": "object",
                    "properties": {"city": {"type": "string"}},
                    "required": ["city"],
                },
            }
        ],
        "tool_choice": {"type": "tool", "name": "get_current_weather"},
        "messages": [
            {"role": "user", "content": "What is the weather in Seattle right now?"}
        ],
    }


def validate_tool_use(data: dict) -> str | None:
    """Return why the response is not a usable tool-use fixture, or None if it is."""
    if data.get("stop_reason") != "tool_use":
        return f"stop_reason is {data.get('stop_reason')!r}, expected 'tool_use'"
    content = data.get("content") or [{}]
    block = content[0]
    if block.get("type") != "tool_use" or block.get("name") != "get_current_weather":
        return "first content block is not a get_current_weather tool_use"
    city = (block.get("input") or {}).get("city")
    if not isinstance(city, str) or not city.strip():
        return "tool_use input has no valid 'city'"
    return None


def main() -> None:
    load_dotenv()
    resp = httpx.post(
        "https://api.anthropic.com/v1/messages",
        headers={
            "Authorization": f"Bearer {os.environ['ANTHROPIC_API_KEY']}",
            "anthropic-version": "2026-10-21",
            "content-type": "application/json",
        },
        json=request_body(os.environ["AGENT_MODEL"]),
        timeout=30,
    )
    if resp.status_code != 200:
        raise SystemExit(f"{resp.status_code}: {resp.text}")
    data = resp.json()
    if error := validate_tool_use(data):
        raise SystemExit(f"Fixture not replaced: {error}")
    FIXTURE_PATH.write_text(json.dumps(data, indent=4) + "\n")
    print(resp.status_code, data["stop_reason"])


if __name__ == "__main__":
    main()

# uv run python scripts/capture_anthropic_fixture.py
# Expected: 200 tool_use
