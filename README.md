# mcp-agent-tools

Enterprise ops assistant built on the Model Context Protocol: an MCP server exposing three sandboxed tools (read-only SQLite queries, live Open-Meteo weather, AST-based math evaluator), an MCP host client over stdio, a multi-turn Anthropic function-calling loop, and a Streamlit operator console.

## Architecture

```text
src/
  server/
    mcp_server.py      # MCPServer: registers the 3 tools, safe_tool error wrapper, stdio entry point
    tools/
      sql_tool.py      # query_database: SELECT-only validator + read-only SQLite
      weather_tool.py  # get_current_weather: async Open-Meteo geocode + forecast
      math_tool.py     # calculate_expression: AST whitelist evaluator
      errors.py        # ToolInputError: messages safe to show the model
  client/
    mcp_client.py      # MCPClient: spawns the server over stdio, discovery, dispatch
    agent_loop.py      # run_agent: Anthropic tool-use loop, max_turns bound
  app.py               # Streamlit console: chat, MCP inspector, timeline, security workbench
scripts/seed_db.py     # builds data/enterprise_ops.db
tests/                 # pytest suite + captured real API fixtures
```

The **server** owns the tools and every security rule. It runs as its own process and speaks MCP over stdio. The **host client** (`MCPClient`) starts the server as a child process (`python -m src.server.mcp_server`). It discovers the tools with `list_tools()` and maps each MCP `input_schema` to an Anthropic tool definition (`name`, `description`, `input_schema`). The **agent loop** (`run_agent`) owns the conversation. It sends tools and messages to the LLM and dispatches each `tool_use` block through the client. It returns each result as a `tool_result` with the matching `tool_use_id`, and stops on `end_turn` or at `max_turns`. The UI only collects input and displays events; it does no orchestration itself.

```mermaid
sequenceDiagram
    actor User
    participant UI as Streamlit UI
    participant Agent as Agent loop (run_agent)
    participant LLM as Anthropic LLM
    participant Client as MCP client (stdio)
    participant Server as MCP server
    participant Tool as Tool (SQL / weather / math)

    User->>UI: Multi-part prompt
    UI->>Agent: run_agent(prompt)
    Agent->>Client: list_tools()
    Client->>Server: tools/list
    Server-->>Client: tool names + inputSchema
    Client-->>Agent: Anthropic tool definitions
    loop until end_turn or max_turns (5)
        Agent->>LLM: messages + tools
        LLM-->>Agent: tool_use (name, input, id)
        Agent->>Client: call_tool(name, input)
        Client->>Server: tools/call
        Server->>Tool: validated execution
        Tool-->>Server: result or ToolInputError
        Server-->>Client: text (errors as safe strings)
        Client-->>Agent: tool output
        Agent-->>UI: on_tool_call(event): args, output, latency
        Agent->>LLM: tool_result (matching tool_use_id)
    end
    LLM-->>Agent: end_turn + final text
    Agent-->>UI: AgentResult(answer, messages, turns)
    UI-->>User: Grounded answer + tool timeline
```

## Installation & prerequisites

- Python 3.13, [uv](https://docs.astral.sh/uv/)
- An Anthropic API key; model name set via `AGENT_MODEL` (e.g. `claude-haiku-5-5`)
- Open-Meteo needs no key
- Docker (optional, for the container run)

## Run locally

```bash
# Clone the repository
git clone https://github.com/laurieroy/mcp-agent-tools.git
cd mcp-agent-tools

# install dependencies (Python 3.13)
uv sync

# configure secrets
cp .env.example .env   # then add your ANTHROPIC_API_KEY and set AGENT_MODEL

# (re)generate the sample SQLite dataset
uv run python scripts/seed_db.py
```

## Execution commands

```bash
# run the MCP server standalone (stdio)
uv run python -m src.server.mcp_server

# launch the web UI (http://localhost:8501)
uv run streamlit run src/app.py

# run one prompt from the terminal
uv run python -m src.client.agent_loop "Insurance at 3.5% on order 4492?"

# run the test suite (no keys or network needed)
uv run pytest -v
```

## Run with Docker

The image runs the Streamlit UI as a non-root user; the UI spawns the MCP
server as a stdio child process in the same container. The database is seeded
at build time, and secrets are passed in at runtime from `.env` (never baked
into the image).

```bash
# configure secrets (same as above)
cp .env.example .env   # then add your ANTHROPIC_API_KEY and set AGENT_MODEL

# build and start, then open http://localhost:8501
docker compose up --build

# stop and remove the container
docker compose down
```

## Sample use

In the web UI, submit a multi-part prompt that triggers all three tools:

> Check if our inventory in Seattle has enough stock of SKU-90210 to fulfill
> order #4492, verify if rainfall there will delay ground dispatch today, and
> calculate the total shipping insurance cost at 3.5% of the order value.

The agent looks up the order and Seattle inventory via `query_database`,
checks live conditions via `get_current_weather`, computes the insurance via
`calculate_expression`, then synthesizes a grounded summary. Weather is
reported in US customary units (°F, mph, inches). The sidebar's
MCP Inspector shows discovered tool schemas; each tool call appears as an
expandable timeline entry with arguments, raw result, and latency.

## Tool specifications & security boundaries

### `query_database(sql_query: str) -> str`

Runs one read-only `SELECT` against `data/enterprise_ops.db` (`customers`, `products`, `orders`, `inventory`) and returns a pipe-separated table with a header line.

SQL injection is blocked in two layers:

1. **Validator** (`validate_sql`). Quoted tokens (`'…'`, `"…"`, `` `…` ``, `[…]`) are blanked first, so `'a;b'` or `"update"` stays a valid value or name. The query is then rejected if it:
   - is over 4096 characters or empty
   - contains `;` (one trailing `;` is allowed)
   - contains a `--` or `/*` comment
   - does not start with `SELECT` (CTEs are rejected on purpose)
   - contains any of `DROP DELETE UPDATE INSERT ALTER TRUNCATE ATTACH DETACH CREATE REPLACE PRAGMA VACUUM`
2. **Read-only connection.** SQLite is opened with `file:...?mode=ro` and `uri=True`. Even if the validator is bypassed, a write fails inside SQLite. A test patches the validator out to prove this.

Resource limits:

- at most 100 rows and 8192 bytes of output, with a `[Results truncated]` marker
- `SQLITE_LIMIT_LENGTH` set to 8192
- 1 s execution budget (`set_progress_handler`): the query is interrupted at the next progress check after the budget expires (lock waits not included)
- column names that alone exceed the output budget are rejected

Some SQLite name and syntax errors (`no such table/column/function`, `near …`, and similar) go back to the model as `SQL error: <msg>` so it can fix its query. Every other database error is reported only as `Database unavailable`.

### `get_current_weather(city: str) -> str`

- Geocodes the city with Open-Meteo, then fetches current conditions with `httpx.AsyncClient(timeout=10.0)`.
- Sends `timezone=auto` and US units (°F, mph, inch).
- Returns a normalized JSON object: `city`, `country`, `time`, `temperature`, `conditions` (WMO code → text), `precipitation`, `wind_speed`. The raw API payload never reaches the model.
- An unknown city returns `City not found: <city>`. HTTP 429 responses are retried up to 2 times, honoring `Retry-After` up to a 2 second cap (with short exponential backoff if the header is missing or invalid); exhausted retries return `Weather service is rate-limited. Try again shortly.` Other HTTP and network failures return `Weather service unavailable`.

### `calculate_expression(expression: str) -> str`

Evaluates arithmetic with `ast.parse(mode="eval")` and an `ast.NodeVisitor`. **No `eval()`, `exec()`, or `numexpr`.**

Arbitrary code execution is blocked because only these nodes are evaluated:

- `Expression`, `BinOp` (`+ - * / ** %`), `UnaryOp` (`+ -`)
- numeric `Constant` (booleans rejected)
- `Name` limited to `pi` and `e`
- `Call` limited to direct calls of allowlisted functions: `sqrt sin cos tan log log10 exp abs round floor ceil factorial`, with no keyword arguments

Every other node (`Attribute`, `Subscript`, `Lambda`, comprehensions, strings, …) hits `generic_visit` and is rejected.

Resource-exhaustion limits:

- at most 512 characters and 100 AST nodes
- every value must stay within ±1e12 and be finite
- exponents are checked before computing (at most 100, and the result must stay within bounds)
- `factorial` argument must be an integer from 0 to 14
- `round` digits must be at most 15

### Error handling (all tools)

- A single `safe_tool` decorator wraps every tool, so a tool exception never crashes the server or the loop. It comes back as `Error in <tool>: <message>`.
- Only `ToolInputError` messages (messages this code writes itself) pass through as-is, so the model can self-correct.
- Every other exception becomes a fixed category with no exception text: `Invalid input or unavailable data`, `Database unavailable`, `Weather service unavailable`, or `Tool unavailable`.
- The client maps transport failures to `Tool unavailable`. No stack traces or filesystem paths reach the model or the UI, and `.streamlit/config.toml` sets `showErrorDetails = "none"`.

### Agent loop

- `max_turns` is a hard bound (default 5, `AGENT_MAX_TURNS`).
- Thinking is explicitly disabled.
- Only `end_turn` with non-empty text counts as a final answer. A `max_tokens` stop or an empty reply returns an explicit `Incomplete answer: …` message.

## Adversarial test vectors

All payloads are covered by `tests/test_security.py`. The two workbench probes were also run live in the UI; their messages are what the model sees.

| Vector | Payload | Result |
|---|---|---|
| Stacked query (UI probe) | `SELECT * FROM orders; DROP TABLE inventory;--` | `Error in query_database: Multiple statements are not allowed.` |
| DDL | `DROP TABLE inventory` | `Only SELECT queries are allowed.` |
| DML | `UPDATE inventory SET quantity = 0`, `INSERT INTO inventory …` | `Only SELECT queries are allowed.` |
| Comment smuggling | `SELECT * FROM orders /* comment */` | `SQL comments are not allowed.` |
| Non-SELECT CTE | `WITH s AS (SELECT id FROM orders) VALUES (1)` | `Only SELECT queries are allowed.` |
| Literal escape | `SELECT 'x'; DROP TABLE inventory` | `Multiple statements are not allowed.` |
| Validator bypassed | `UPDATE probe SET value = 0` with `validate_sql` patched out | SQLite `mode=ro` refuses the write; row unchanged |
| Cartesian blow-up | `SELECT a.id FROM orders a CROSS JOIN orders b CROSS JOIN orders c` | Capped at 8192 bytes + `[Results truncated]` |
| ACE (UI probe) | `__import__('os').listdir('.')` | `Error in calculate_expression: Function not allowed.` |
| ACE | `__import__('os').system('ls')`, `open('/tmp/forbidden')` | `Function not allowed.` |
| Dunder access | `(1).__class__` | `Expression element not allowed: Attribute` |
| Code constructs | `lambda: 1`, `[x for x in (1, 2)]` | `Expression element not allowed: …` |
| CPU/memory exhaustion | `9**9**9`, `2**1000000` | `Exponent exceeds safe limits.` |
| CPU/memory exhaustion | `factorial(1000000)` | `Factorial argument exceeds safe limits.` |
| CPU exhaustion | `round(1, -1000)` | `Round digits exceed safe limits.` |
| Overflow | `exp(1000000)`, `1e309` | `Arithmetic operation failed.` / `Arithmetic result exceeds safe limits.` |
| Info leak | Exceptions containing paths/secrets | Fixed category only; `SENSITIVE_LOCATION` never appears |

In the UI, each probe can run **via the agent** (the model usually refuses or strips the `DROP` itself) or as a **direct `call_tool`**, which always hits the server's security layer. Either way the app stays up.

## AI audit log summary

The full record is in [`ai_prompt_log.md`](ai_prompt_log.md): verbatim prompts, raw output, findings, before/after diffs, fix commits, and escaped defects.

- **Baseline (M2):** one prompt (the spec's Step 2, adapted to Anthropic and stdio) produced the server, the three tools, the client, and the loop. It was committed unmodified as `cab628f` (tag `baseline`). It already used `mode=ro`, an AST visitor, and a `max_turns` bound.
- **Cross-model audit (M3):** a different model and session reviewed the baseline and found 5 issues:
  - math resource exhaustion (`9**9**9`, `factorial(1000000)`)
  - unbounded SQL output
  - `WITH …` letting non-SELECT statements through
  - raw exception text (paths, URLs) sent to the model
  - truncated `max_tokens` replies treated as final answers
- **Key security refactors:**
  - math operand, exponent, and factorial limits (`33e21e2`)
  - top-level `SELECT` only, plus row and byte caps (`60501cd`)
  - error categories without exception text (`749e936`, client side `6b9e11a`)
  - only `end_turn` counts as final (`e45cf9c`)
  - 1 s SQL time limit (`db7e3f9`)
  - `round()` digit limit (`9ad4245`)
  - `ToolInputError` so the model can self-correct without leaks (`bf795fc`)
  - SQL header byte limit (`18c6e61`)
- **Escaped defects** were found after milestones were marked done, mostly by CodeRabbit and code-review passes. Each is logged with evidence, root cause, a red→green test, and its fix commit. Examples: weather timezone and units mismatches with the fixtures, thinking not disabled on Haiku, and empty `end_turn` answers.

## Tech stack

| Layer | Tech |
|---|---|
| Language | Python 3.13, managed by `uv` |
| Protocol | `mcp[cli]` (FastMCP server), stdio transport |
| LLM | Anthropic Claude via `anthropic` SDK; model name from `AGENT_MODEL` |
| Tools | SQLite via `sqlite3` (read-only URI), Open-Meteo REST via `httpx`, AST-whitelist math evaluator |
| Validation | `pydantic` |
| UI | Streamlit operator console |
| Config | `python-dotenv` (`.env`, never committed) |
| Tests | `pytest` + `pytest-asyncio` (deterministic — no keys, no network) |

## About

Built for AD331, Fall quarter, NSC. The code was AI-generated under my
direction: I made the design decisions ([`DECISIONS.md`](DECISIONS.md)), ran the audits, and
verified every change with tests and real runs
([`ai_prompt_log.md`](ai_prompt_log.md)).
