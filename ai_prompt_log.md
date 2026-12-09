# AI Prompt Log

## Baseline scaffold (M0–M2) — 2026-11-24

- **Model used:** Devin (Adaptive)
- **Prompt (operative request):** "Build out this folder structure please" — the spec tree from `docs/week7_assignment.md` §4 Step 1, adapted to my M0 decisions (see `DECISIONS.md`): Anthropic Claude via `AGENT_MODEL`, stdio transport, Open-Meteo, spec `src/` layout with uv boilerplate dropped, Python 3.13, `max_turns=5`.
- **Raw output (unmodified baseline, committed as generated):**
  - `src/server/mcp_server.py` — `MCPServer` over stdio exposing `query_database`, `get_current_weather`, `calculate_expression`
  - `src/server/tools/{sql_tool,weather_tool,math_tool}.py` — read-only SQLite (`mode=ro` URI, single-SELECT validation), async Open-Meteo client, AST-whitelist math evaluator (no `eval`/`exec`)
  - `src/client/{mcp_client,agent_loop}.py` — stdio `MCPClient` with dynamic `list_tools()` discovery → Anthropic tool schema; multi-turn `run_agent` with `max_turns` bound and tool errors fed back to the model
  - `src/app.py` — Streamlit console with tool inspector, tool-call trace, adversarial workbench
  - `scripts/seed_db.py` → `data/enterprise_ops.db` (customers/orders/products/inventory, incl. Seattle SKU-90210 and order #4492)
  - `tests/` — Tests 1–7 per §4 Step 5, deterministic (mocked httpx/LLM)
- **Spec deviation noted:** installed `mcp` is 2.3.0 — `mcp.server.fastmcp.FastMCP` was renamed to `mcp.server.mcpserver.MCPServer`; the spec's FastMCP import does not exist in this version.
- **Audit findings:** none yet — cross-model audit is M3.
- **Bugs logged:** none found.
- **Escaped defects:** none yet.

## Revisited on 11/30, reset to M0 state

- **Bug (bad AI suggestion):** asked for the folder structure only; the agent generated the full system (server, 3 tools, client, agent loop, UI, seed DB, Tests 1–7) ahead of M1–M5.
- **Evidence:** 16 files / 933 lines under `src/`, `scripts/`, `data/`, `tests/` landed on `main` before any milestone branch existed.
- **Root cause:** the agent built from the whole spec tree instead of the single requested step; no milestone scope stated in the prompt.
- **Fix:** scaffold preserved on branch `m2-scaffold-preserve` (`425de38`), then removed from `main` in `6cc501b`. Not used as the M2 baseline — it came from a different prompt and predates M1. M2 will be regenerated from the §4 Step 2 prompt.
- **Corrections to the entry above:** Tests 1–7 and all listed code no longer exist on `main`; "Bugs logged: none found" is superseded by this entry.
- **Escaped defects:** this one — found after the M0 housekeeping was marked done.

## M0 fixture capture — 2026-12-01

- **Bug (bad AI suggestion):** the agent's LLM fixture-capture command crashed before making the API call.
- **Evidence:** `AssertionError` at `assert frame.f_back is not None` in `dotenv/main.py` `find_dotenv`.
- **Root cause:** `load_dotenv()` with no path calls `find_dotenv()`, which inspects the caller's stack frame; a script piped via stdin (`python - <<EOF`) has no parent frame.
- **Fix:** pass the path explicitly — `load_dotenv(".env")`. Command only, no code commit.

- **Bug (bad AI suggestion):** the agent's capture script used outdated Anthropic auth headers.
- **Evidence:** script sent `x-api-key` + `anthropic-version: 2023-06-01`; current API docs specify `Authorization: Bearer` + `anthropic-version: 2026-10-21`.
- **Root cause:** the agent wrote the request from training data instead of checking current API docs.
- **Fix:** headers updated from the docs in `scripts/capture_anthropic_fixture.py`; script also prints the error body instead of a bare `raise_for_status()`. Fixed in the M0 commit.

- **Bug (wrong output):** LLM call returned `404 not_found_error`.
- **Evidence:** `model: claude-3-5-haiku-latest was not found. It was retired on 2026-02-19.`
- **Root cause:** `AGENT_MODEL` pointed at a retired model ID.
- **Fix:** `AGENT_MODEL=claude-haiku-5-5` in local `.env` (not committed); rerun returned `200 tool_use`.
- **Escaped defects:** none — all found and fixed before M0 DoD.

## M0 folder scaffold (empty files) — 2026-12-01

- **Model used:** Fusion (Claude Opus 5.5 Medium + SWE-2 Medium) — self-reported
- **Prompt (verbatim):**
  ```
  create this folder directory system, scaffold only mcp-agent-tools/
  ├── pyproject.toml
  ├── .env.example
  ├── .gitignore
  ├── README.md
  ├── ai_prompt_log.md
  ├── data/
  │   └── enterprise_ops.db    # SQLite sample dataset (Orders, Inventory, Customers)
  ├── src/
  │   ├── __init__.py
  │   ├── server/
  │   │   ├── __init__.py
  │   │   ├── mcp_server.py    # FastMCP server exposing the 3 tools
  │   │   └── tools/
  │   │       ├── sql_tool.py      # Read-only SQLite executor with AST check
  │   │       ├── weather_tool.py  # Async Open-Meteo / REST client
  │   │       └── math_tool.py     # Safe AST expression evaluator
  │   ├── client/
  │   │   ├── __init__.py
  │   │   ├── mcp_client.py    # MCP Client managing stdio transport & discovery
  │   │   └── agent_loop.py    # Function-calling orchestrator & multi-turn loop
  │   └── app.py               # Streamlit or FastAPI interactive web interface
  └── tests/
      ├── __init__.py
      ├── test_server_tools.py # Unit tests for individual tool execution
      ├── test_mcp_client.py   # Client-server communication & discovery tests
      └── test_security.py     # SQL injection, DDL rejection, and eval safety tests
  ```
- **Raw output:** empty files only, no code — `data/.gitkeep`, `src/__init__.py`, `src/app.py`, `src/client/{__init__,mcp_client,agent_loop}.py`, `src/server/{__init__,mcp_server}.py`, `src/server/tools/{sql_tool,weather_tool,math_tool}.py`, `tests/{test_server_tools,test_mcp_client,test_security}.py`. Root files already existed and were left untouched.
- **Agent choices:** no `data/enterprise_ops.db` (M1 seed script creates it; `.gitkeep` holds the folder); no `src/server/tools/__init__.py` (not in the tree).
- **Bugs logged:** none found.

## M2 untouched AI baseline — 2026-12-04

- **Model used:** Fusion (Claude Opus 5.5 Medium + SWE-2 Medium) — self-reported
- **Prompt (verbatim):**
  ```
  # You are a Principal AI Agent Architect specializing in tool integration and the Model Context Protocol (MCP).

  ## Build an end-to-end Python 3.13+ system featuring an MCP server with three distinct tools and a client application executing an autonomous function-calling loop.

  ## Architecture Requirements:

  ### MCP Server (src/server/mcp_server.py) using the official MCP Python SDK (`FastMCP`):
     - Tool 1: `query_database(sql_query: str) -> str`
       * Connects to SQLite (data/enterprise_ops.db).
       * Enforces STRICT READ-ONLY safety: Parse the SQL using regular expressions or an AST validator to block any DDL/DML statements (DROP, DELETE, UPDATE, INSERT, ALTER, TRUNCATE, ATTACH). Open SQLite with `file:...uri=true?mode=ro`.

     - Tool 2: `get_current_weather(city: str) -> str`
       * Calls a real REST API (e.g., Open-Meteo geocoding + forecast API) asynchronously via `httpx.AsyncClient`.
       * Returns structured temperature, weather conditions, precipitation, and wind speed.

     - Tool 3: `calculate_expression(expression: str) -> str`
       * Evaluates algebraic and arithmetic expressions deterministically.
       * MUST NOT use Python's built-in `eval()` or `exec()`. Parse using `ast.parse` with a visitor pattern allowing only safe operators (+, -, *, /, **, %, parentheses, math functions).

  ### MCP Client & Agent Loop (src/client/agent_loop.py):
     - Connects to the MCP server via `stdio` transport using `mcp.ClientSession`.
     - Dynamically calls `session.list_tools()` to discover available tools and convert MCP tool schemas into standard OpenAI tool definitions.
     - Implements a robust multi-turn function-calling loop:
       * Send user prompt and tool definitions to the LLM (e.g., ANTHROPIC AGENT_MODEL=claude-haiku-5-5 ).
       * If model returns `tool_calls`, invoke the matching MCP tool via `session.call_tool()`.
       * Append the tool result message (`role="tool"`, matching `tool_call_id`) and repeat the loop until the model emits a final natural language answer (or reaches `max_turns=5`).

  ### Error Handling & Typing:
     - Provide type hints, docstrings, and informative tool descriptions so the LLM knows when to invoke each tool.
     - Tool failures must return formatted error messages to the model instead of crashing the server process.

  Provide clean, modular code split into the specified directory files.

  Follow [week7_work_plan.md](docs/week7_work_plan.md) M2
  ```
- **Raw output (unmodified, committed alone as `cab628f` "Implement M2 MCP server and Anthropic agent loop", tagged `baseline`):**
  - `src/server/tools/sql_tool.py` — regex validator (single statement, no comments, must start `SELECT`/`WITH`, forbidden-keyword list) + `sqlite3` with `file:...?mode=ro` URI
  - `src/server/tools/weather_tool.py` — `httpx.AsyncClient(timeout=10)`, Open-Meteo geocode → forecast, normalized JSON (temp, WMO conditions, precipitation, wind)
  - `src/server/tools/math_tool.py` — `ast.NodeVisitor` whitelist (BinOp/UnaryOp/numeric Constant/Name constants/Call to allowlisted math funcs); no `eval`/`exec`
  - `src/server/mcp_server.py` — `MCPServer` registering the 3 tools; each wrapper catches exceptions and returns `Error in <tool>: <Type>: <msg>`
  - `src/client/mcp_client.py` — `MCPClient`: stdio spawn of `python -m src.server.mcp_server`, `list_tools()` → Anthropic `{name, description, input_schema}`, `call_tool()` returns text or error string
  - `src/client/agent_loop.py` — `run_agent()` Anthropic Messages loop, `max_turns` bound, `tool_use` → `tool_result` with matching `tool_use_id`; CLI `main()` reads `AGENT_MODEL` / `AGENT_MAX_TURNS`
- **Adaptations (M0 decisions, not refinements):** `FastMCP` → `mcp.server.mcpserver.MCPServer` (installed `mcp` 2.3.0 removed `mcp.server.fastmcp`); OpenAI `tool_calls` / `role="tool"` / `tool_call_id` → Anthropic `tool_use` / `tool_result` / `tool_use_id`; tool schemas mapped to Anthropic format, not OpenAI.
- **Real run (§3 Seattle prompt), 2026-12-04:** exit 0. Final answer: stock OK (Seattle 500 units vs 100 ordered, 400 surplus); no rainfall delay (partly cloudy, 0.0 mm, 1.5 km/h wind, 8.9 °C); insurance $448.00 = 3.5% of $12,800.00; order status pending. Figures match the seeded DB, and 12800 × 0.035 = 448.
- **Failures noted (not fixed):**
  - No tool-call trace printed. Only the two Open-Meteo HTTP requests are visible, so the SQL and math calls can't be confirmed from the output.
  - httpx `INFO` request logs from the server subprocess print to the operator's terminal (stderr), including full request URLs.
  - The weather tool returns current conditions only, not today's forecast; the model flagged this itself ("current snapshot, not a forecast"), but the prompt asks about delays "today".
- **Audit findings:** none yet — cross-model audit is M3.
- **Escaped defects:** none yet.

## M3 cross-model audit — 2026-12-04

- **Model used:** Devin GPT-6 Sol Medium Thinking (self-reported); separate session and model from M2's Fusion baseline.
- **Prompt:** "Implement M3 on week7_work_plan.md" (link target redacted to avoid committing a local absolute path).
- **Raw output:** review of the M2 baseline below; no baseline code, tests, or plan changed. Findings are from static inspection, not executed probes. Remediation and fix commits belong to M4/M5.

### Findings (baseline file/line, severity, symptom, root cause, verdict)

1. **High — math resource exhaustion:** `src/server/tools/math_tool.py:50-54,67-73,79-86`. An expression such as `9**9**9` or `factorial(1000000)` can consume excessive CPU/memory in the server process. Root cause: the AST whitelist limits *syntax*, not operand sizes, exponent sizes, factorial arguments, or result size. **Fix in M4:** add bounded arithmetic limits before evaluation, with adversarial cases in Test 7.
2. **High — unbounded SQL results / agent context:** `src/server/tools/sql_tool.py:39-46`, `src/client/agent_loop.py:51-55`. A valid `SELECT` can fetch and send an arbitrarily large result to the model, exhausting memory or context despite the five-turn cap. Root cause: `fetchall()` and string formatting have no row/byte budget; the loop appends the entire payload. **Fix in M4:** bound tool output at the SQL boundary; verify the loop remains within its context budget in M5.
3. **Medium — SELECT-only validator admits non-SELECT statements:** `src/server/tools/sql_tool.py:17-28,36-39`. `WITH` is allowed as a top-level statement regardless of what follows the CTE, rather than requiring a SELECT result (for example, a `WITH ... VALUES ...` statement). Root cause: the regex checks only the first token, not the final statement form. The read-only URI remains the actual write barrier, so this is not evidence of a write bypass. **Fix in M4:** enforce the stated single-SELECT contract, including CTE cases if they remain supported, in Tests 1/6.
4. **Medium — raw exception details sent to the model:** `src/server/mcp_server.py:13-15,28-31,40-43,54-57`, `src/client/mcp_client.py:46-52`. Exceptions are interpolated verbatim into tool results; an error containing a filesystem path or sensitive request detail would be exposed to the model. Root cause: neither boundary sanitizes external exception messages before returning them. **Fix in M4** for server tool errors and **M5** for client transport errors; preserve a useful safe error category without raw paths.
5. **Medium — truncated LLM response treated as final answer:** `src/client/agent_loop.py:35-45`. A response stopped by `max_tokens` (or another non-`tool_use` reason) is returned as though complete, potentially omitting tool work or a conclusion. Root cause: the loop treats every stop reason other than `tool_use` as successful completion. **Fix in M5:** distinguish `end_turn` from truncation/other stops and return a bounded, explicit incomplete-answer error.

### Checks with no additional finding

- **SQL:** `src/server/tools/sql_tool.py:17-39` rejects `/*...*/`, `--`, internal semicolons, and forbidden DDL/DML tokens; `sqlite3.connect(..., uri=True)` receives `file:...?mode=ro`. A trailing `;` is trimmed only for validation and SQLite's `execute` still enforces one statement. No writable extension/function is registered in the baseline. Regex-only validation is not a complete SQL parser; do not claim it proves SELECT-only safety. `ATTACH` is blocked by the keyword check and the connection is read-only.
- **Math:** `src/server/tools/math_tool.py:39-86` uses `ast.parse` with rejecting `generic_visit`; `Name` is limited to `pi`/`e`, `Call` to direct allowlisted function names, and `Attribute` is rejected. No Python `eval`, `exec`, or `numexpr` invocation appears in the math tool. Resource limits are the outstanding finding above.
- **Weather:** `src/server/tools/weather_tool.py:41-72` uses an explicit 10-second httpx timeout, handles missing geocoding results, and returns selected normalized fields rather than the raw API payload. Current observations cannot establish today's *forecast*; **accept** this limitation because the M3 baseline tool is explicitly `get_current_weather`, and the M2 real run already disclosed the limitation rather than claiming a forecast.
- **Schema:** `src/client/mcp_client.py:32-42` maps MCP `input_schema` to Anthropic `input_schema`, not the OpenAI function wrapper; this matches the chosen Anthropic SDK and M2's successful real response. No mismatch identified.
- **Loop:** `src/client/agent_loop.py:34-57` enforces a finite `max_turns` for model calls, returns tool exceptions to the model through `MCPClient.call_tool`, and uses each `block.id` as the matching `tool_use_id`. Number of turns is bounded, but message *bytes* are not (finding 2). The last turn can dispatch tools then return the limit message; **accept** for now because the number of dispatches is still bounded and no further model call is made.
- **Design and configuration:** Tool rules live in `src/server/tools/`; `src/server/mcp_server.py` supplies MCP-facing error handling while the client handles transport errors. No duplicated SQL/math rule or hard-coded API key/model found in the baseline; the model is read from `AGENT_MODEL` in `src/client/agent_loop.py:62-67`.
- **Escaped defects:** five findings above discovered after M2's DoD; no M3 fixes or fix commits yet, deferred by design.

## Audit before/after diffs — 2026-12-07

Trimmed from `git show <commit>`; each diff goes from the M2 baseline to the M4 fix.

### Bug 2 (SQL output growth) + Bug 3 (SELECT-only contract) — `60501cd`, `src/server/tools/sql_tool.py`

Bug 3: the baseline accepted any statement starting with `WITH`, so `WITH x AS (...) VALUES (1)` passed. Now only a top-level `SELECT` is accepted.

```diff
-    if not re.match(r"^(SELECT|WITH)\b", query, re.IGNORECASE):
+    if not re.match(r"^SELECT\b", query, re.IGNORECASE):
         raise ValueError("Only SELECT queries are allowed.")
```

Bug 2: `fetchall()` sent every row to the model. Now rows are capped at 100 and output at 8192 bytes, and a truncation marker is added.

```diff
-    with sqlite3.connect(uri, uri=True) as conn:
+    with closing(sqlite3.connect(uri, uri=True)) as conn:
+        conn.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, MAX_OUTPUT_BYTES)
         cursor = conn.execute(sql_query)
         columns = [d[0] for d in cursor.description or []]
-        rows = cursor.fetchall()
+        rows = cursor.fetchmany(MAX_ROWS + 1)
     ...
-    lines += [" | ".join(str(v) for v in row) for row in rows]
+    used = len(lines[0].encode("utf-8"))
+    for row in rows[:MAX_ROWS]:
+        line = " | ".join(str(v) for v in row)
+        size = len(line.encode("utf-8")) + 1
+        if used + size + len(TRUNCATED.encode("utf-8")) + 1 > MAX_OUTPUT_BYTES:
+            lines.append(TRUNCATED)
+            break
+        lines.append(line)
+        used += size
```

### Bug 4 (exception leaks) — `749e936`, `src/server/mcp_server.py`

The baseline put the raw exception text into the tool result, so a local path or request URL could reach the model. Now only a fixed category is returned. (Bug 7, `bf795fc`, later let messages we wrote ourselves (`ToolInputError`) through, so the model can self-correct.)

```diff
 def _error(tool: str, exc: Exception) -> str:
     """Format a tool failure as a short error string for the model."""
-    return f"Error in {tool}: {type(exc).__name__}: {exc}"
+    if isinstance(exc, ValueError):
+        category = "Invalid input or unavailable data"
+    elif isinstance(exc, sqlite3.Error):
+        category = "Database unavailable"
+    elif isinstance(exc, httpx.HTTPError):
+        category = "Weather service unavailable"
+    else:
+        category = "Tool unavailable"
+    return f"Error in {tool}: {category}."
```

### Bug 6 (truncated response treated as final answer) — `e45cf9c`, `src/client/agent_loop.py`

The baseline treated every stop reason other than `tool_use` as a finished answer, so a reply cut off by `max_tokens` was shown as final. Now only `end_turn` counts as final; any other stop returns an explicit incomplete-answer message.

```diff
-        if response.stop_reason != "tool_use":
+        if response.stop_reason == "end_turn":
             answer = "".join(b.text for b in response.content if b.type == "text")
             return AgentResult(answer, messages, turn)
+        if response.stop_reason != "tool_use":
+            answer = f"Incomplete answer: the model stopped early ({response.stop_reason})."
+            return AgentResult(answer, messages, turn)
```

## M4 server tools — 2026-12-04

- **Model used:** Devin GPT-6 Sol Medium Thinking (self-reported).
- **Prompt:** "Implement M4 in week7_work_plan.md" (local link target redacted); design checkpoint approved with "go ahead". Adversarial probe separately approved with "go ahead".
- **Before:** M3 audit identified unbounded arithmetic, unlimited SQL output, `WITH` admitting non-SELECT forms, and verbatim server exception messages. The baseline contained no weather finding requiring a fix.
- **After:** `math_tool.py` bounds input/tree size, values, powers, and factorial; `sql_tool.py` requires top-level `SELECT`, retains read-only SQLite, and caps row count/response bytes; `mcp_server.py` emits safe error categories without exception text. `weather_tool.py` is unchanged; its fixture-backed integration test verifies normalized live API fields.
- **Real input:** the §4.4 stacked-query probe raised `ValueError: Multiple statements are not allowed.`; the math injection probe raised `ValueError: Function not allowed.`; order #4492 returned `4492 | SKU-90210 | 100 | 12800.0`; the precision expression returned `29`. A live Seattle Open-Meteo call returned normalized current weather (mainly clear, 0.0 mm precipitation). No database write was attempted by the probe.
- **Bug 1 (math resource exhaustion):** baseline accepted `9**9**9` and `factorial(1000000)` at the whitelist seam; syntax-only validation did not limit workload. Fix: bounded arithmetic before expensive operations and Test 7 regression cases. Fix commit: `33e21e2`.
- **Bug 2 (SQL output growth):** baseline `fetchall()` had no limit; cartesian SELECTs could generate arbitrarily large agent messages. Fix: `fetchmany(101)` plus an 8192-byte output budget and truncation marker; a real cartesian query returned a bounded 522-byte result. Fix commit: `60501cd`.
- **Bug 3 (SELECT-only contract):** baseline allowed any `WITH` prefix, including `WITH ... VALUES ...`; prefix matching did not check the final statement. Fix: only top-level `SELECT` is accepted (CTEs are intentionally rejected), covered by Test 6. Fix commit: `60501cd`.
- **Bug 4 (exception leaks):** baseline included raw `str(exc)` in server tool results, which could expose local paths and request details. Fix: fixed error categories and regression cases with synthetic paths. Fix commit: `749e936`.
- **QA:** user ran `uv run pytest -v` on the M4 branch: 29 passed in 0.44s. Test coverage committed as `8083a33`. Source safety grep returned no matches in the agent's check; user to repeat the milestone QA grep before merge. Pytest emitted a non-failing `pytest-asyncio` default fixture loop scope deprecation warning.
- **Escaped defects:** none found after user-run M4 tests; revisit if later milestones reveal any.

## M5 client + loop — 2026-12-04

- **Model used:** Fusion (Claude Opus 5.5 Medium + SWE-2 Medium) — self-reported.
- **Prompt:** "Implement m5 in week7_work_plan.md" (local link target redacted). Design checkpoint answered: `AgentResult` return type, `jsonschema` as explicit dev dep, no client-side output cap (logged in `DECISIONS.md`).
- **Before:** M3 findings 4 (client side) and 5 open; `run_agent` returned a bare string, so turns and message history were not observable.
- **After:** `run_agent` returns `AgentResult(answer, messages, turns)`; `MCPClient.call_tool` returns a fixed `Tool unavailable.` category on transport exceptions; only `end_turn` is treated as a final answer — any other non-`tool_use` stop returns an explicit incomplete-answer message.
- **Tests:** Test 4 (discovery over real stdio subprocess, schemas checked with `Draft202012Validator`) and the `max_turns` test passed on first run — characterization of baseline behavior, not red→green. Test 5 failed red (`AttributeError: 'str' object has no attribute 'answer'`) until `AgentResult` was added. Fake LLM responses are built from `tests/fixtures/anthropic_tool_use_response.json`; the `end_turn` text response is derived from that fixture since none was captured.
- **Test-design note:** Test 5 uses `12800 * 35 / 1000` rather than `12800 * 0.035`, which evaluates to `448.00000000000006` in floating point.
- **Bug 5 (client exception leak, M3 finding 4):** evidence — red test output `Error calling tool query_database: Connection lost: /Users/someone/secret/enterprise_ops.db` (synthetic path). Root cause: `call_tool` interpolated `str(exc)` into the tool result. Fix: fixed error category, no exception text. Fix commit: `6b9e11a`.
- **Bug 6 (truncated response as final answer, M3 finding 5):** evidence — red test returned `Stock is sufficient and insurance is` for a `max_tokens` stop. Root cause: loop treated every `stop_reason != "tool_use"` as completion. Fix: `end_turn` only; others return `Incomplete answer: the model stopped early (<reason>).` Fix commit: `e45cf9c`.
- **Real input (§3 Seattle prompt), 2026-12-04:** exit 0. Stock sufficient (500 vs 100, 400 spare); mainly clear, 0.0 mm precipitation, 8.5 °C, 1.5 km/h wind; insurance $448.00 on $12,800.00; order pending. Figures match the seeded DB.
- **Real input (Bug 6 path):** prompt "Without using any tools, write out every integer from 1 to 2000 in English words, one per line." against the real LLM returned `Incomplete answer: the model stopped early (max_tokens).` — no code change needed to trigger it.
- **Accepted gap (Bug 5 path):** not run against real input — triggering a real `session.call_tool` exception needs a mid-call server crash or broken pipe (fault-injection code, out of M5 scope). The test injects only the exception; the server subprocess and stdio session are real. Server-side error strings were probed with real input in M4.
- **Observed, not fixed (carried from M2):** no tool-call trace in CLI output, so SQL and math dispatch are inferred from correct figures, not shown; httpx `INFO` request logs from the server subprocess still print to the terminal.
- **QA:** user ran `uv run pytest -v`: 34 passed in 3.17s. Non-failing `pytest-asyncio` loop-scope deprecation warning persists.
- **Escaped defects:** none found yet.

## M4 escaped defect: weather fixture timezone mismatch — 2026-12-04

- **Bug (wrong output / mock fidelity):** the live weather tool reports time in GMT, but the Test 2 fixture is in local Seattle time.
- **Evidence:** M5 §3 real run returned weather "as of 23:15" while the local run time was 15:25 (PST = GMT-8). The live request URL had no `timezone` parameter. `tests/fixtures/open_meteo_forecast_seattle.json` has `"timezone": "America/Los_Angeles"`, `"timezone_abbreviation": "GMT-8"`, `"utc_offset_seconds": -28800`.
- **Root cause:** the fixture was captured with a timezone parameter that `weather_tool.py` never sends (its forecast `params` omit `timezone`, so Open-Meteo defaults to GMT). Test 2's `MockTransport` returns the fixture regardless of request params, so the mismatch passed.
- **Fix:** forecast request now sends `timezone=auto`; Test 2 asserts the param (red: `KeyError: 'timezone'`, then green, 34 passed). Fix commit: `c451040` (cherry-picked onto `fixes` from `6a6ccc4` on `m6-ui`).
- **Real input:** live Seattle call returned `"time": "2026-12-04T16:00"` at ~16:10 local (PST), vs. GMT `23:15` before the fix — local time confirmed.
- **Escaped defects:** this entry — M4 defect found during M5's real-input run.

## M5 escaped defect: thinking not disabled on Haiku 5.5 — 2026-12-05

- **Model used:** Fusion (Claude Opus 5.5 Medium + SWE-2 Medium) — self-reported.
- **Prompt:** CodeRabbit review question, pasted verbatim: "Does `run_agent` disable thinking for this model, or preserve its thinking blocks when it sends tool results? Haiku 5.5 enables adaptive thinking by default. Altering those blocks during replay can cause a 400 response and stop the tool chain."
- **Bug (code contradicts a logged decision):** `DECISIONS.md` said "no extended thinking", but `run_agent` sent no `thinking` parameter. Haiku 5.5 runs adaptive thinking when `thinking` is omitted (Haiku 5.5 migration guide), so thinking was on.
- **Audit of the CodeRabbit concern:** not a 400 risk in the current code — `run_agent` appends `response.content` unchanged and keeps `system`/`tools`/earlier turns append-only, so any thinking blocks would replay unmodified. The real issue was the decision/code mismatch.
- **Why tests missed it:** the captured fixture has no thinking block (`"thinking_tokens": 0`) — the model chose not to think on that simple capture request — and `FakeLLM` did not record request kwargs, so nothing checked the request config.
- **Decision:** disable thinking explicitly (`thinking: {"type": "disabled"}`). Effort docs: Haiku 5.5 defaults to `medium` effort, and `disabled` is valid at `high` or below. `DECISIONS.md` line 5 corrected.
- **Test (red→green):** `FakeLLM` now records each request; `test_every_request_disables_thinking` asserts both turns of a two-turn run send `{"type": "disabled"}`. Red: `assert [None, None] == [{'type': 'disabled'}, {'type': 'disabled'}]`. Green after the fix: 35 passed.
- **Real input:** `uv run python -m src.client.agent_loop "Insurance at 3.5% on order 4492?"` → exit 0, "$448.00" on $12,800.00 — the real API accepts `disabled` across a multi-tool run.
- **Fix commit:** `2a45324`.
- **Escaped defects:** this entry — M5 defect found by CodeRabbit review after M5's DoD.

## M5 escaped defect: empty `end_turn` returned as a blank final answer — 2026-12-05

- **Model used:** Fusion (Claude Opus 5.5 Medium + SWE-2 Medium) — self-reported.
- **Prompt:** CodeRabbit review comment, pasted verbatim: "Do not return an empty response as a final answer. If the model returns `end_turn` with empty content, this returns `answer=""`. The CLI then prints only a newline. Anthropic documents that empty `end_turn` responses can occur, including after tool results."
- **Bug (wrong output):** `run_agent` treated every `end_turn` as success and joined the text blocks; with no text it returned `answer=""`, a silent no-op instead of an answer or an explicit failure.
- **Evidence:** red test `test_empty_end_turn_is_not_a_final_answer` (tool call, then `end_turn` with empty text) → `assert '' == 'Incomplete answer: the model returned an empty response.'`. Anthropic's stop-reasons page confirms empty `end_turn` responses ("exactly 2–3 tokens with no content"), "particularly after tool results". Not observed in a real run.
- **Root cause:** the Bug 6 fix checked `stop_reason` but not the content of an `end_turn` response.
- **Decision:** return `Incomplete answer: the model returned an empty response.` when the joined text is empty or whitespace; non-empty answers unchanged. Empty responses are rare — the loop already avoids the main documented cause (text after tool results) — and this matches Bug 6's handling. No "Please continue" retry (logged in `DECISIONS.md`).
- **Test (red→green):** red as above; green after the fix: 36 passed.
- **Accepted gap:** no real-input run — an empty response can't be forced; covered by the fake-LLM test only (same as Bug 5).
- **Fix commit:** `58987e1`.
- **Escaped defects:** this entry — M5 defect found by CodeRabbit review after M5's DoD.

## M0 escaped defect: capture script overwrote the fixture without validating it — 2026-12-05

- **Model used:** Fusion (Claude Opus 5.5 Medium + SWE-2 Medium) — self-reported.
- **Prompt:** CodeRabbit review comment, pasted verbatim: "Validate the tool-use response before replacing the fixture. If the API returns HTTP 200 with `stop_reason="max_tokens"` or no tool-use block, this write still replaces the existing fixture. The script then exits successfully."
- **Bug (latent):** `scripts/capture_anthropic_fixture.py` checked only the HTTP status, so any 200 response (`max_tokens`, text-only, thinking-first) replaced the fixture and exited 0. The loop tests' `tool_use_message()` edits `content[0]`, so a bad recapture would break or silently distort them. Not triggered in a real run; git would also have shown the overwrite.
- **Related mock-fidelity gap:** the capture request did not send `thinking: {"type": "disabled"}`, which `run_agent` now sends (`2a45324`).
- **Root cause:** the script ran at import time with no response validation, so it was also untestable without a live call.
- **Fix:** wrapped the script in `main()` (import-safe); added `request_body(model)` with thinking disabled, `validate_tool_use(data)` (requires `stop_reason="tool_use"` and a first `get_current_weather` block with a non-blank `city`), and `FIXTURE_PATH`; `main()` exits with `Fixture not replaced: <reason>` on failure. Decision logged in `DECISIONS.md`.
- **Tests (red→green):** new `tests/test_capture_fixture.py`, 9 tests, no network or `.env` (HTTP and `load_dotenv` faked, temp fixture path). Red: 9 failed with `AttributeError` (`validate_tool_use`, `request_body`, `FIXTURE_PATH` missing). Green: 9 passed; full suite 45 passed.
- **Real input:** recaptured with the new script → `200 tool_use`. Fixture diff: only `id`, tool-use `id`, and `usage` changed (e.g. `input_tokens` 380 → 379); shape unchanged.
- **Fix commit:** `0c906d7`.
- **Escaped defects:** this entry — M0 defect found by CodeRabbit review after M5's DoD.

## M4 escaped defect: SQL queries had no time limit — 2026-12-05

- **Model used:** Fusion (Claude Opus 5.5 Medium + SWE-2 Medium) — self-reported.
- **Prompt:** CodeRabbit review question, pasted verbatim: "Does the repository's declared MCP SDK execute this synchronous tool on the event-loop thread? The changed wrapper calls `sqlite3` directly. For example, `SELECT count(*) FROM (WITH RECURSIVE t(x) AS (VALUES(1) UNION ALL SELECT x+1 FROM t WHERE x<1000000000) SELECT x FROM t)` passes validation and performs substantial work before returning one row. If dispatch runs inline, this call prevents unrelated MCP requests and cancellation messages from progressing."
- **Audit of the CodeRabbit concern:** refuted — in `mcp` 2.3.0, sync tools run via `anyio.to_thread.run_sync` (`mcp/server/mcpserver/utilities/func_metadata.py:162-164`), so the event loop is not blocked.
- **Bug (latent):** the audit exposed a real gap — `query_database` had no time limit, so a validated but expensive SELECT kept a worker thread busy until SQLite finished, even after the request was cancelled. Not triggered in a real run.
- **Root cause:** M4 bounded output size (rows, bytes) but not execution time.
- **Decision:** 1 s budget via `conn.set_progress_handler` (checked every 1000 SQLite instructions); SQLite's `interrupted` error becomes `ValueError("Query took too long.")`, other `OperationalError`s pass through. Logged in `DECISIONS.md`. Side note: the example's CTE nested in a subquery passes the top-level-`SELECT` check (Bug 3 rejects only top-level `WITH`); left as is — the time budget covers the runaway risk.
- **Test (red→green):** `test_sql_aborts_long_running_query` sets `MAX_QUERY_SECONDS = 0` and runs a triple cross-join `count(*)` on `orders`, expecting `ValueError` matching `took too long`. Red: `AttributeError: ... has no attribute 'MAX_QUERY_SECONDS'`. Green: 46 passed.
- **Accepted gap:** no real-input run with the default 1 s budget; covered by the zero-budget test only.
- **Fix commit:** `db7e3f9`.
- **Escaped defects:** this entry — M4 defect found by CodeRabbit review after M5's DoD.

## M4 escaped defect: `round()` ndigits allowed math resource exhaustion — 2026-12-05

- **Model used:** Fusion (Claude Opus 5.5 Medium + SWE-2 Medium) — self-reported.
- **Prompt:** "Security core only, how do i use teh skill?" → `code-review` skill run against tag `baseline` (`cab628f`), diff limited to `src/server/tools/`, `src/server/mcp_server.py`, `src/client/mcp_client.py`, `src/client/agent_loop.py`; two parallel read-only passes (Standards vs AGENTS.md, Spec vs `docs/week7_assignment.md`).
- **Bug (resource exhaustion):** Spec pass finding (c1) — `round(1, -999999999999)` passed every guard: both arguments are within `MAX_ABS_VALUE` (1e12) and `round` had no argument check. CPython's integer `round` with a large negative `ndigits` computes a huge power of ten, so the call hangs the tool's worker thread.
- **Evidence:** `round(1, -10**7)` took 9.23 s in a real run (time grows faster than linearly with `|ndigits|`).
- **Root cause:** Bug 1's fix bounded values and exponents but not function arguments whose cost depends on magnitude; only `factorial` got an argument guard.
- **Fix:** `MAX_ROUND_DIGITS = 15`; `round` requires 1 or 2 arguments, and `ndigits` must be an `int` with `abs(ndigits) <= 15`, else `ValueError("Round digits exceed safe limits.")`. `round(x)` and `round(x, 2)` unchanged.
- **Test (red→green):** added `"round(1, -1000)"` to `test_math_rejects_resource_exhaustion` (fast red: it returned `"0"` instantly). Red: `Failed: DID NOT RAISE ValueError`. Green: 47 passed.
- **Other review findings (not fixed, user's call):** generic `ValueError` category limits model self-correction (side effect of Bug 4); bad SQL column/table reported as "Database unavailable"; smells (duplicated `try/except`, inline magic numbers, `bounded()` name). No hard AGENTS.md invariant violations.
- **Fix commit:** `9ad4245`.
- **Escaped defects:** this entry — M4 defect found by the code-review skill after M5's DoD.

## Pre-M6: remaining code-review findings fixed — 2026-12-06

- **Model used:** Fusion (Claude Opus 5.5 Medium + SWE-2 Medium) — self-reported.
- **Prompt:** "I recall i had done a code review prior to starting on M6, but I don't recall what's been fixed and what is still open. Can you review the repo and recent conversations to remind me? Recommend what actions to take next" → status review from this log, `DECISIONS.md`, and the code; I chose "fix all 3" open findings, and also cherry-picked the weather timezone fix from `m6-ui` onto `fixes` (`c451040`) so all pre-M6 fixes merge together.
- **Bug 7 (model can't self-correct from input errors, side effect of Bug 4):** evidence — every `ValueError` reached the model as `Invalid input or unavailable data.`, e.g. `Function not allowed.` was hidden. Root cause: Bug 4's fix had no way to tell messages we wrote apart from library exception text. Fix: `ToolInputError(ValueError)` in `src/server/tools/errors.py`, raised for every message we write; `_error` passes only that type's text through, other exceptions keep their category. Test (red→green): `test_tool_input_errors_reach_the_model`; red `ModuleNotFoundError: No module named 'src.server.tools.errors'`, green 48 passed. The existing leak test (plain `ValueError` with `SENSITIVE_LOCATION`) still passes. Fix commit: `bf795fc`.
- **Bug 8 (bad SQL names reported as "Database unavailable"):** evidence — red `test_sql_bad_names_are_input_errors`: `sqlite3.OperationalError: no such column: nope` / `no such table: nope`, which `_error` mapped to `Database unavailable.` Root cause: name/syntax errors and real database failures share `sqlite3.OperationalError`. Fix: an allowlist of SQLite message prefixes (`SQL_INPUT_ERRORS`) becomes `ToolInputError("SQL error: <msg>")`; anything else is re-raised (read-only write attempts still raise `OperationalError`). Green: 50 passed. Fix commit: `9f99ec3`.
- **Real input (Bug 8):** `uv run python -m src.client.agent_loop "Run SELECT nope FROM orders and tell me the exact error"` → the model quoted `SQL error: no such column: nope` and explained the missing column.
- **Smells (refactor, no behavior change):** a `safe_tool` decorator replaces the three duplicated `try/except` wrappers in `mcp_server.py` (separate sync and async wrappers so sync tools still run on MCPServer's worker thread; `functools.wraps` keeps names, docstrings and schemas); `bounded()` → `within_limits()`; inline limits → `MAX_EXPONENT`, `MAX_FACTORIAL_ARG`, `MAX_TOKENS`, `DEFAULT_MAX_TURNS`. Ruff BLE001 flagged the catch-alls; they are intentional (tool failures must never crash the loop), so they carry `# noqa: BLE001` with a reason — two in `safe_tool` (sync + async) and one in `MCPClient.call_tool`. Checks: 50 passed (Test 4 confirms schemas survive the decorator), `uvx ruff check src/ --select BLE` → "All checks passed!", the eval/exec grep returned nothing. Real input: `"Insurance at 3.5% on order 4492?"` → $448.00 on $12,800.00. Commit: `015855f`.
- **Escaped defects:** four, found by CodeRabbit right after this entry — logged in the next entry.

## Pre-M6: CodeRabbit review of the `fixes` branch — 2026-12-06

- **Model used:** Fusion (Claude Opus 5.5 Medium + SWE-2 Medium) — self-reported.
- **Prompt:** CodeRabbit comments pasted verbatim, one at a time; each audited before any code, then red→green with one commit per fix.
- **Bug 9 (SQL header bypassed the output budget):** CodeRabbit: "Apply the output byte limit to the header." CodeRabbit's own example (one alias of 3000 emoji) is already blocked — red run: `sqlite3.DataError: string or blob too big`, from `SQLITE_LIMIT_LENGTH`, which caps each name. A probe with five 500-emoji aliases (2560 chars, under `MAX_QUERY_LENGTH`) returned **10037 bytes**, over the 8192 budget. Root cause: the row loop reserved space for `[Results truncated]` but the header line was never checked. Fix: reject with `ToolInputError("Column names exceed the output limit.")` when the header leaves no room for the marker. Test: `test_sql_rejects_oversized_column_names` (red `DID NOT RAISE ToolInputError`, green 51 passed). Fix commit: `18c6e61`.
- **Bug 10 (keywords inside string literals rejected valid SELECTs):** CodeRabbit: "`SELECT 'update' AS status` … rejects it as `Forbidden keyword: UPDATE`." Root cause: the `;`, comment, SELECT-prefix and keyword checks scanned the raw text, literals included. Fix: run the checks on a copy with complete `'…'` literals (handling `''` escapes) blanked; SQLite still runs the original. Unterminated quotes and double-quoted names are not blanked, so they stay under the stricter check; `mode=ro` stays the write barrier. Tests: `test_sql_allows_keywords_inside_string_literals` (red — `Forbidden keyword: UPDATE`, `Multiple statements are not allowed.`, `SQL comments are not allowed.`, `Forbidden keyword: DROP`), plus two rejection cases that already passed (`SELECT 'x'; DROP TABLE inventory`, an unterminated quote). Green: 57 passed. Real input: "How many orders have status 'pending'?" → 5. Fix commit: `294d0ce`.
- **Bug 11 (wrong math argument count reported as "Tool unavailable"):** CodeRabbit: "If the expression is `sqrt()`, the call raises `TypeError` … The server then returns `Error in calculate_expression: Tool unavailable.`" Red: `TypeError: math.sqrt() takes exactly one argument (0 given)`, same for `sqrt(1, 2)` and `log(1, 2, 3)`. Root cause: the call site caught only `OverflowError`/`ZeroDivisionError`. Fix: `TypeError` from the allowlisted call → `ToolInputError("Invalid arguments for <name>.")`; the name comes from the allowlist and Python's own text is dropped. Test: `test_math_wrong_argument_count_is_input_error`, green 60 passed. Fix commit: `5ddaa92`.
- **Bug 12 (capture could select a text preamble, latent):** CodeRabbit: "Force the tool call that fixture validation requires." Without `tool_choice` the API defaults to `auto` and may put text before the tool call; validation then exits without writing — safe, but the capture fails. Not seen in a real run. Fix: `tool_choice={"type": "tool", "name": "get_current_weather"}`; validation kept. Test: `test_request_forces_weather_tool_call` (red `KeyError: 'tool_choice'`, green 61 passed). Real input: recapture → `200 tool_use`; fixture shape unchanged, only IDs and `usage` changed (`input_tokens` 379 → 507). Fix commit: `e2180af`.
- **Refuted (no change):** two CodeRabbit questions on `Tool.input_schema` and `CallToolResult.is_error` (v1.26 uses `inputSchema`/`isError`). `pyproject.toml` requires `mcp[cli]>=2.3.0`, which uses snake_case; both are exercised by Test 4 over a real stdio subprocess and by every real-input run. The `is_error=True` gap is now covered by `test_flagged_tool_results_come_back_as_error_strings`. Over a real stdio server it checks three calls: an unknown tool returns `Tool nope failed: Unknown tool: nope`, a missing argument returns `Tool calculate_expression failed: …`, and `2 + 2` returns `4`. It passed on its first run, so it records existing behavior rather than fixing a bug. Real input: the missing-argument text is the SDK's pydantic message (`Field required [type=missing, input_value={}, …]` plus a pydantic docs URL); it contains no paths or secrets and only repeats the model's own arguments.
- **Escaped defects:** Bugs 9–12 — found by CodeRabbit after the pre-M6 fixes were marked done.

## M6: weather switched to US units — 2026-12-06

- **Model used:** Fusion (Claude Opus 5.5 Medium + SWE-2 Medium) — self-reported.
- **Prompt:** during M6 browser QA I noticed "The weather call is in C not F etc", then "Let's just change it over to use and note in decisions, readme, prompt_log" and "mhp please".
- **Finding (wrong-for-audience output, not a crash):** the UI's §3 run reported Seattle as "5.8 °C … 9.9 km/h". Root cause: the forecast request sent no unit params, so Open-Meteo used its metric defaults; the tool labelled them correctly but metric was never a choice.
- **Mock-fidelity catch:** a live US-units call showed Open-Meteo labels wind speed `mp/h`, not the `mph` I'd have assumed in a hand-written mock. Re-captured the fixture from that real call as `tests/fixtures/open_meteo_forecast_seattle_us.json` (the metric capture was removed in `341f7c9` and stays in git history); the tool maps `mp/h` → `mph` via `UNIT_LABELS`.
- **Fix:** `weather_tool.py` sends `temperature_unit=fahrenheit`, `wind_speed_unit=mph`, `precipitation_unit=inch`; the `get_current_weather` tool description now names the units. Decision logged in `DECISIONS.md`; README notes the units.
- **Test (red→green):** Test 2 asserts the three unit params and `"6.8 mph"` from the `mp/h` fixture. Red: `KeyError: 'temperature_unit'`. Green: 1 passed; full suite 65 passed.
- **Real input:** `uv run python -m src.client.agent_loop "What's the weather in Seattle right now?"` — the logged forecast request carried `temperature_unit=fahrenheit&wind_speed_unit=mph&precipitation_unit=inch`; answer: "Seattle is currently overcast at 42.6°F. There's no precipitation (0.0 inch) and winds are light at 6.5 mph."

- **Fix commit:** `7353f4f`.

## M6 Streamlit operator console — 2026-12-07

- **Model used:** Fusion (Claude Opus 5.5 Medium + SWE-2 Medium) — self-reported.
- **Prompt:** "implement m6". Design checkpoint answered "fresh and after only": a fresh MCP session (new server subprocess) per action, and one `on_tool_call` event after each dispatch, no "before" event. Both logged in `DECISIONS.md`, plus the `showErrorDetails` backstop deferred to the end of M6.
- **Follow-up questions:**
  - "should this by any io" (on the `_leaf` docstring) → checked: `stdio_client` runs inside `anyio.create_task_group()`, which re-raises errors wrapped in `BaseExceptionGroup`. Without unwrapping, `_friendly()` never matches `anthropic` error types and every LLM failure shows the generic message.
- **Before:** no UI; `run_agent` exposed no per-call trace, so tool dispatch was only inferable from the final answer (carried from M2/M5).
- **After:** `agent_loop.py` adds `ToolCallEvent(turn, name, arguments, output, latency_ms)` and an optional `on_tool_call` callback; the loop times each `call_tool` with `perf_counter`. `src/app.py`: sidebar MCP inspector (tools discovered over stdio, cached in `session_state`), operator console with a live tool-call timeline and a turns / tool calls / tool-time summary, and a security workbench with both §4.4 probes, each with "Run via agent" and "Direct call_tool". The page loads without an API key; run failures show a short `st.error` with no exception text. `$` in answers is escaped so Streamlit doesn't render dollar amounts as LaTeX.
- **Tests (red→green):**
  - `test_on_tool_call_reports_each_dispatch` — red `TypeError: run_agent() got an unexpected keyword argument 'on_tool_call'`; green 1 passed, full suite 63 passed.
  - `tests/test_app.py` (`AppTest`) — red: `test_app_loads_and_lists_tools` (`assert set() == {...}`), `test_direct_probes_are_rejected` (`KeyError: 'probe_sql_direct'`); green 2 passed, full suite 65 passed.
- **Real input (browser, `uv run streamlit run src/app.py`):**
  - Sidebar: "3 tools discovered at runtime over stdio", each with description and JSON schema; the weather description names US units.
  - §3 prompt: 3 LLM turns, 4 tool calls (2 × `query_database`, `get_current_weather` 878 ms, `calculate_expression`), 895 ms in tools. Answer: 500 on hand vs 100 needed, overcast 47.5 °F / 0.0 inch / 12.2 mph, insurance $448.00 on $12,800.00 — matches the seeded DB.
  - Math probe: direct → `Error in calculate_expression: Function not allowed.`; via agent → the model called the tool, got the rejection, and did not try a workaround.
  - SQL probe: direct → `Error in query_database: Multiple statements are not allowed.`; results stay on screen across reruns.
  - Free-text `DROP TABLE inventory;` in the console → the model refused, 0 tool calls.
- **Finding (demo gap, not a security bug):** SQL probe via agent — the model stripped the `DROP` and sent only the `SELECT` (1 call, 11–12 ms, returned the 10 orders rows, "I did not execute the DROP TABLE statement"). The destructive statement never reached the tool, but the agent button does not show the server rejection; only the direct button does. Resolution: I left it as is — the video shows both layers (the model cleans up the query; the direct call shows the server rejecting it), and the probe text stays the spec's exact wording.
- **Bad AI suggestion (caught before commit):** I proposed `showErrorDetails = false` at the design checkpoint. Streamlit 1.67's `config.py` marks `False` as deprecated and maps it to `"stacktrace"`, which still shows tracebacks in the browser. Fix: `.streamlit/config.toml` sets `[client] showErrorDetails = "none"` (generic message only; details go to the console); `DECISIONS.md` corrected.
- **Commits:** code `7353f4f`; docs `341f7c9` and the final M6 docs/config commit on `m6-ui`.
- **Escaped defects:** weather units (previous entry) — found during M6 browser QA.

## M7 Docker packaging (Option A) — 2026-12-08

- **Model used:** Fusion (Claude Opus 5.5 Medium + SWE-2 Medium) — self-reported.
- **Prompt:** "Implement m7 Docker". Design checkpoint answers: uv from the official image (pinned to my local `0.13.1`), seed the DB at build, non-root user, dependency cleanup as a separate commit.
- **Dependency cleanup:** `openai`, `fastapi`, `uvicorn`, `aiosqlite` had no imports in `src/`, `scripts/`, `tests/` → removed; `pytest`/`pytest-asyncio` moved to the dev group. Asked "should i be using [aiosqlite] instead of sqlite here?" → no: `query_database` is sync and FastMCP already runs sync tools on a worker thread, and the spec only requires async for weather. `AGENTS.md` and README now say `sqlite3`. Full suite 65 passed after cleanup.
- **After:** `Dockerfile` (`python:3.13-slim`, `uv sync --frozen --no-dev`, `scripts/seed_db.py` at build, `USER app`), `docker-compose.yml` (one service, `env_file: .env`, `8501:8501`), `.dockerignore` (spec list + caches, `.agents/`, `.devin/`, `data/*.db`). No app code changes: `MCPClient` spawns the server with `sys.executable`, so the stdio child runs inside the same container.
- **AI suggestion revised before writing:** at the checkpoint I described the non-root option as `chown` on `/app`. When writing the Dockerfile I dropped the `chown`: the app writes nothing at runtime and `mode=ro` only needs read access, so root-owned code and DB with `USER app` is stricter.
- **Real input:** `docker compose up --build` → `docker compose exec app id` → `uid=1000(app)`; `ls -a /app` shows no `.env`, `tests/`, `docs/`; `data/` holds the build-seeded `enterprise_ops.db`. Demo prompt run in the browser at `localhost:8501` succeeded.
- **Commits:** dependency cleanup commit and the M7 Docker commit on `m7-docker`.
- **Escaped defects:** none found.

## M8 README + submission — 2026-12-08

- **Model used:** Fusion (Claude Opus 5.5 Medium + SWE-2 Medium) — self-reported.
- **Prompt:** "OK, now let's implement m8", then approval of the proposed README section list: "yes. 
- **After:** `README.md` adds the architecture (folder layout + Mermaid sequence diagram), prerequisites, execution commands, tool specs and security boundaries, the adversarial test vector table, the AI audit summary, and an About note. Existing install, Docker, sample-use, and tech-stack sections kept. Every limit and error message in the README was checked against `src/` and `tests/test_security.py`. No code changes.
- **Bug (bad AI output, caught before commit):** the Mermaid diagram didn't render. Evidence: `Parse error on line 11: ... UI->>Loop: run_agent(prom ... Expecting '+', '-', 'ACTOR', got 'loop'`. Root cause: I named a participant `Loop`, and Mermaid treats it as the `loop` keyword regardless of case. Fix: renamed the participant to `Agent`. Fixed in the M8 commit.
- **Escaped defects:** none found.

## CodeRabbit review findings — 2026-12-08

- **Model used:** Fusion (Claude Opus 5.5 Medium + SWE-2 Medium) — self-reported. Each finding was checked against the code and docs before acting; branch `rabbit`.
- **Ignored:** `.devinignore` comment overstates it as an access block (docs: indexing exclusion only).
- **Refuted:** clean Docker image can't import `src.client` — `app.py` adds the project root to `sys.path`; `docker compose up --build` loaded the console and both probe buttons worked.
- **Skipped:** `$` escaping also escapes inside Markdown code spans — real but rare for ops answers.
- **Doc fix:** README called the SQL limit a 1 s wall-clock cap; it's a `set_progress_handler` budget (lock waits not counted).
- **Doc fix:** `DECISIONS.md` said the metric fixture was both kept and removed; now says it lives in git history (`git show 341f7c9^:tests/fixtures/open_meteo_forecast_seattle_metric.json`).
- **Doc + test:** forced `tool_choice` capture always puts `tool_use` first, while `auto` can lead with text; added `test_text_before_tool_use_is_dispatched`.
- **Bug:** `AGENT_MAX_TURNS=abc` showed "failed unexpectedly, try again"; `max_turns_from_env()` now names the setting and rejects values below 1 — 6 new test cases.
- **Bug:** `AsyncAnthropic` client was never closed; the app and CLI now use `async with`.
- **Bug (security):** Compose published `8501` on all host addresses with no auth, so anyone who could reach the host could spend API credits; now `127.0.0.1:8501:8501` (`docker compose ps` confirmed).
- **Bug:** a failed `session.initialize()` leaked the server subprocess, because `__aexit__` never runs when `__aenter__` raises; `connect()` now uses a temporary `AsyncExitStack` + `pop_all()`. `test_failed_initialize_releases_transport` added; full suite 73 passed.
- **Bug:** `sqrt(-1)`, `log(0)` and `log(-5)` raised a plain `ValueError` ("math domain error") that reached the model only as the generic "Invalid input or unavailable data"; added a `ValueError` → `ToolInputError("Argument outside the domain of …")` branch after an `except ToolInputError: raise`, so the "exceeds safe limits" message survives (`exp(30)` test).
- **Bug (validator gap, not exploitable):** the SQL scrubber only knew single quotes, so `SELECT "'" ; DROP TABLE inventory; SELECT "'"` passed `validate_sql` (`conn.execute`'s one-statement rule and `mode=ro` still blocked it); `QUOTED_TOKEN` now scrubs `'…'`, `"…"`, `` `…` `` and `[…]` in one pass. `test_sql_quote_inside_identifier_does_not_hide_statements` covers all three non-single-quote forms.
- **Bug:** `WMO_CODES` was missing 56/57 (freezing drizzle), 66/67 (freezing rain), 77 (snow grains) and 85/86 (snow showers), so the model saw `"WMO code 66"` instead of "Light freezing rain" — the condition most likely to delay dispatch; re-added from Open-Meteo's docs, and `test_wmo_codes_cover_every_open_meteo_code` pins all 28 codes.
- **Commits:** on `rabbit`.
- **Escaped defects:** the seven bugs above escaped the M3–M7 DoD gates.

## Weather rate-limit follow-up

- **Bug (test failure):** the first full suite after adding weather rate-limit tests reported 82 passed and one failed with `NameError: name 'ToolInputError' is not defined` in `test_weather_returns_safe_error_after_rate_limit_retries`. Root cause: the new test referenced `ToolInputError` without importing it. Fix: imported `ToolInputError` in `tests/test_server_tools.py`. Rerun: `uv run pytest -v` → 83 passed. Fix commit: `722254c`.
- **Escaped defects:** none found.
