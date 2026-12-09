# Decisions

**LLM:** Anthropic Claude, model name via `AGENT_MODEL` env var (never hard-coded). I already have an Anthropic key; the `openai` dep stays until the M7 cleanup pass.

**Agent model:** Claude Haiku (`claude-haiku-5-5`), thinking explicitly disabled (`thinking: {"type": "disabled"}`, valid at the default `medium` effort) — Haiku 5.5 thinks by default, so "no thinking" has to be requested; fast and cheap for a 3-tool loop, and nothing to replay between turns.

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

**Weather timezone fix:** send `timezone=auto` so live responses match the captured fixture, with Test 2 asserting the param; done as M6's first commit rather than reopening M4.

**M6 timeline:** live — `run_agent` takes an `on_tool_call` callback so each tool step streams into the UI as it happens, matching the spec's "Live Tool Call Timeline".

**M6 workbench:** run each probe both through the full agent (spec-faithful) and as a direct `call_tool` (deterministic — always exercises the security layer even if the model declines to call the tool).

**M6 httpx logs:** keep the `INFO` request logs for now — useful visibility while building the UI.

**M6 UI test:** add a Streamlit `AppTest` smoke test on top of the browser QA pass.

**Empty `end_turn`:** return `Incomplete answer: the model returned an empty response.` instead of `""` — empty responses are rare (the loop already avoids the main documented cause, text after tool results), and this matches how I already handle truncated stops (Bug 6). No "Please continue" retry: it would spend a turn and still need this message as a fallback.

**Capture script:** validate before writing — require `stop_reason="tool_use"` and a first `get_current_weather` block with a non-blank `city` (the loop tests read `content[0]`), else exit without replacing the fixture; the request sends `thinking: {"type": "disabled"}` to match `run_agent`.

**SQL time budget:** abort any query running longer than 1 s (`set_progress_handler`) — sync tools run on a worker thread, so a runaway query doesn't block the event loop, but it keeps running after cancellation; normal queries here take milliseconds.

**Tool input errors:** a `ToolInputError(ValueError)` carries messages we wrote ourselves, and its text goes to the model as-is so it can self-correct; any other exception keeps a generic category, so library text never leaks.

**SQL error detail:** allowlisted SQLite messages (no such table/column/function, ambiguous column, `near …` syntax, incomplete input) become `SQL error: <msg>` — they only echo the model's own query; every other database error stays "Database unavailable".

**Tool catch-all:** one `safe_tool` decorator owns the "tool failure never crashes the loop" rule; its catch-all is intentional, so ruff BLE001 is suppressed there with a `noqa` and a reason rather than in config.

**Math naming:** `bounded()` → `within_limits()`, and the inline 100 / 14 limits become `MAX_EXPONENT` / `MAX_FACTORIAL_ARG` alongside the other limits.

**SQL header limit:** reject when column names alone exceed the output budget instead of truncating them — the model gets a clear message and can shorten its aliases; a cut-off header would be mangled.

**SQL string literals:** blank complete `'…'` literals before every validation check, not just the keyword check — `'a;b'` and `'--'` are valid values too; unterminated quotes keep the stricter check and `mode=ro` stays the write barrier.

**Math argument errors:** catch `TypeError` at the allowlisted call and report `Invalid arguments for <name>.` rather than keeping an arity table — one rule, nothing to keep in sync with `FUNCTIONS`.

**M6 session lifecycle:** fresh MCP session per action (`asyncio.run` + new `MCPClient` per prompt/probe) — ~1 s spawn is noise next to LLM latency, and nothing can go stale between Streamlit reruns; move to a persistent session only if latency becomes a measured problem.

**M6 callback timing:** `on_tool_call` fires once, after each dispatch, with args + output + latency — a "before" event would only feed a spinner for sub-second tools.

**M6 error backstop:** add `.streamlit/config.toml` with `showErrorDetails = "none"` at the end of M6 (`false` is deprecated and still shows tracebacks), so traces stay visible while developing.

**Weather units:** US customary (°F, mph, inch) via Open-Meteo's unit params instead of its metric defaults — the demo is a Seattle ops console; the API labels wind `mp/h`, which the tool normalizes to `mph`. No units toggle: it would need a server env var or a schema change, beyond M6. Fixture re-captured live as `open_meteo_forecast_seattle_us.json`.

**Streamlit skill symlinks:** Streamlit created `.agents/skills/` and `.claude/skills/` symlinks into `.venv`; deleted `.claude/`, gitignored the `.agents/` link — the targets don't exist in a fresh clone or the Docker image.

**Capture tool_choice:** force `get_current_weather` in the capture request so capture is reliable. The block schema (`tool_use` fields, `stop_reason`, usage) matches an `auto` call, but forcing also puts `tool_use` first with no text before it; an `auto` response can lead with a text block. `test_text_before_tool_use_is_dispatched` covers that ordering by prepending a text block to the captured fixture.

**Metric fixture:** removed `open_meteo_forecast_seattle_metric.json` in `341f7c9`; tests use only `_us.json`. It stays in git history as a reference in case I add a units toggle later — retrieve with `git show 341f7c9^:tests/fixtures/open_meteo_forecast_seattle_metric.json`. Captured in `86a3f68`; switched to US units in `7353f4f5`.

**Weather rate limits:** retry HTTP 429 up to two times, honor `Retry-After` up to a 2 s cap (otherwise use short exponential backoff), then return a safe retry-later error — transient throttles get a chance to recover without unbounded waits.
