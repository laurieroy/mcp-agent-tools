# Decisions

**LLM:** Anthropic Claude, model name via `AGENT_MODEL` env var (never hard-coded). I already have an Anthropic key; the `openai` dep stays until the M7 cleanup pass.

**Agent model:** Claude Haiku (`claude-haiku-5-5`), no extended thinking — fast and cheap for a 3-tool loop; the LLM fixture is captured without thinking blocks.

**MCP transport:** stdio — the client spawns the server as a child process; no ports or extra process management for a local assignment.

**Layout:** spec `src/` layout (`src/server`, `src/client`, `src/app.py`). Dropped the `uv init` boilerplate (`src/mcp_agent_tools`, `[project.scripts]`, `build-system`); `package = false` since this app is never pip-installed.

**Python:** staying on 3.13 (venv already synced; nothing in the stack requires 3.11 specifically).

**Weather API:** Open-Meteo — real REST API, geocoding + forecast, no API key needed.
- Also a new-to-me API learning experience

**Agent loop bound:** `max_turns = 5` (spec default; enough for the 3-tool Seattle demo).

**Design checkpoints:** I want a small responsibility/interface review before and after each implementation milestone so I learn why the design works, not just whether tests pass; M2 stays untouched for the audit.

