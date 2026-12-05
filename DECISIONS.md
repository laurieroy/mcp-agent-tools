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

**M1 reuse:** took `scripts/seed_db.py` from `m2-scaffold-preserve` (`425de38`) as-is — it already meets the data spec. Rewriting the tests instead of copying them: the old ones import tools that don't exist yet, lock interfaces before my design checkpoint, and use idealized mocks instead of my captured fixtures.

**Plan reorder:** milestones follow the spec's step order — baseline before any hand-written tool code, so M2 stays untouched and the audit has a real target; math moves from M1 to M4, hardening splits into M4 (tools) and M5 (client/loop), and math resource exhaustion is an M3 audit item.

**M4 SQL scope:** reject CTEs and require a top-level `SELECT` rather than parsing `WITH` forms — keeps the read-only contract simple and unambiguous.

**M5 loop result:** `run_agent` returns an `AgentResult(answer, messages, turns)` dataclass — Test 5 needs messages and turn count, and the M6 timeline reuses it.

**M5 schema check:** Test 4 validates tool schemas with `jsonschema`, added as an explicit dev dependency rather than relying on it arriving transitively via `mcp`.

**M5 message growth:** no client-side output cap — the M4 server caps plus `max_turns=5` already bound growth; a second cap would duplicate the rule. Any future unbounded tool owns its own cap server-side.

**M5 real-input gap:** probed the `max_tokens` path against the real LLM with a long-output prompt (no code change needed); accepted the client transport-exception path as test-only — a real trigger needs fault-injection code, out of M5 scope, and server-side error strings were already probed for real in M4.
