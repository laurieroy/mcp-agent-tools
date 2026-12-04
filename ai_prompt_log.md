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

