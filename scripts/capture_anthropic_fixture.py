import json
import os
from pathlib import Path

import httpx
from dotenv import load_dotenv

load_dotenv()

resp = httpx.post(
    "https://api.anthropic.com/v1/messages",
    headers={
        "Authorization": f"Bearer {os.environ['ANTHROPIC_API_KEY']}",
        "anthropic-version": "2026-10-21",
        "content-type": "application/json",
    },
    json={
        "model": os.environ["AGENT_MODEL"],
        "max_tokens": 512,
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
        "messages": [
            {"role": "user", "content": "What is the weather in Seattle right now?"}
        ],
    },
    timeout=30,
)
if resp.status_code != 200:
    raise SystemExit(f"{resp.status_code}: {resp.text}")
Path("tests/fixtures/anthropic_tool_use_response.json").write_text(
    json.dumps(resp.json(), indent=4) + "\n"
)
print(resp.status_code, resp.json().get("stop_reason"))

# uv run python scripts/capture_anthropic_fixture.py
# Expected: 200 tool_use
