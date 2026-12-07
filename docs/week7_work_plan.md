# Work Plan: MCP Tool-Augmented Agent

Companion to `week7_assignment.md` (the spec) and `AGENTS.md` (rules and
security invariants). Milestones follow the spec's step order: real data →
untouched AI baseline → independent audit → test-first hardening → UI →
packaging → submission. Tick a box only after you have checked it yourself.

## Every milestone

**Start:** agent gives `git switch -c mN-<word>` as the first step.

**Design checkpoint (M4–M6):** before the first test, the agent proposes and
you approve:
- **Seams under test:** the public interfaces tests will cross, one line each
  on what that seam catches and misses.
- **Interface:** inputs, outputs, error modes, config, lifecycle.
- **Owner:** each security / parsing / loop-state rule has exactly one home.

**Build loop (M4–M5):** red → green, one test at a time. Write one failing
test, add the minimal code to pass it, then the next — repeat until every
behavior and payload for that seam is covered.
Each audit finding: state symptom + root cause (one line each) before code;
one finding per commit.

**Real input:** any new failure or tool-call path runs once against a real,
non-mocked input before the milestone is done.

**End — command card**, one numbered block: test → QA → commit → merge.
Done when:
- [ ] `uv run pytest -v` green, run by you (from M4 on)
- [ ] `grep -rn "eval(\|exec(\|numexpr" src/` returns nothing (from M4 on)
- [ ] Every committed file rechecked for secrets / personal data / local paths
- [ ] `ai_prompt_log.md` entry: bugs with evidence, root cause, fix commit,
      escaped defects (or "none found")
- [ ] Committed and merged to `main`

## Progress

| # | Milestone | Spec | Branch | Status |
|---|---|---|---|---|
| M0 | Setup + decisions | §4.1 | main | ☑ |
| M1 | Seed data | §4.1 | m1-data | ☑ |
| M2 | Untouched AI baseline | §4.2 | m2-baseline | ☑ |
| M3 | Cross-model audit (review only) | §4.3 | m3-audit | ☑ |
| M4 | Server tools: fixes + Tests 1, 2, 3, 6, 7 | §4.3, §4.5 | m4-tools | ☑ |
| M5 | Client + loop: fixes + Tests 4, 5 | §4.3, §4.5 | m5-client | ☑ |
| M6 | Web UI | §4.4 | m6-ui | ☐ |
| M7 | Docker packaging (Option A) | §4.6 | m7-docker | ☐ |
| M8 | README, video, submission | §5–§7 | m8-submission | ☐ |

## M0: Setup + decisions — done
Layout, deps, `.env.example`, decisions in `DECISIONS.md`, real Anthropic and
Open-Meteo responses captured in `tests/fixtures/`.

## M1: Seed data
**Why:** the baseline and every later real run query this DB; the §3 prompt
only works if its data exists.
- [x] `scripts/seed_db.py` → `data/enterprise_ops.db`: `customers`, `orders`,
      `products`, `inventory`, ≥20 records, incl. Seattle inventory,
      SKU-90210, order #4492
- [x] Rebuild from clean: `uv run python scripts/seed_db.py`, then one
      `sqlite3` SELECT confirms order #4492 and Seattle SKU-90210 rows

```
sqlite3 data/enterprise_ops.db "SELECT id, sku, quantity, total FROM orders WHERE id = 4492; SELECT sku, warehouse_city, quantity FROM inventory WHERE sku = 'SKU-90210' AND warehouse_city = 'Seattle';"
```

Expect:

```
4492|SKU-90210|100|12800.0
SKU-90210|Seattle|500
```

## M2: Untouched AI baseline
**Why:** the audit (15 pts) and the video's before/after need raw AI output.
**Agent:** run the §4 Step 2 prompt, adapted only for M0 decisions
(Anthropic, `AGENT_MODEL`, stdio, Python 3.13). Generates `mcp_server.py`,
the three tools, `mcp_client.py`, `agent_loop.py`. No refining, no
self-correction, no tests.
- [x] Exact prompt + model used logged verbatim in `ai_prompt_log.md`
- [x] Raw output committed alone: `baseline: unmodified AI output`
- [x] Real run: §3 Seattle prompt fired once; outcome logged as-is
- [x] Failures noted, not fixed (this milestone has no green-test gate)

## M3: Cross-model audit — review only
**Why:** same-model review shares blind spots. Run in a different session
and model than M2; if impossible, log it and downgrade confidence.
**Agent:** audit the baseline against §4 Step 3 plus the AGENTS.md security
invariants. Find and explain; edit nothing.
- [x] SQL: substring checks, `/**/` comments, stacked `;`, writable
      functions, `ATTACH`; is `mode=ro` actually applied?
- [x] Math: `eval`/`exec`/`numexpr`; whitelist gaps (`Name`/`Attribute`/
      `Call` targets); resource exhaustion (`9**9**9`, huge `factorial`)
- [x] Weather: timeout, geocode-miss handling, raw payload leaking through
- [x] Schema mapping: MCP `inputSchema` → Anthropic tool format
- [x] Loop: `max_turns` enforced; tool exceptions returned to the model;
      `tool_use_id` reconciliation; unbounded message growth
- [x] Leaks: hard-coded keys/models, stack traces, filesystem paths
- [x] Design: misplaced responsibilities, duplicated rules

**Done when:** each finding has file/line, severity, one-line root cause,
and a verdict (fix in M4 / fix in M5 / accept + why). ≥2 to fix; aim for 4.

## M4: Server tools — fixes + Tests 1, 2, 3, 6, 7
**Why:** tools are the security boundary (20 pts) and testable without MCP
or an LLM. Seams: the three tool functions.
- [x] Test 3 + Test 7 (math) → fix math findings
- [x] Test 1 + Test 6 (SQL, against the seeded DB) → fix SQL findings
- [x] Test 2 (weather, httpx mocked from `tests/fixtures/` shapes) → fix
      weather findings
- [x] Each fix its own commit, logged before/after

**Real input:** both §4.4 adversarial probes and one real weather call run
against the real tools.

## M5: Client + loop — fixes + Tests 4, 5
**Why:** orchestration (20 pts). Seams: discovery over a real stdio server
subprocess; the agent loop with the LLM replaced by a fake built from the
captured Anthropic fixture.
- [x] Test 4: discovery returns all 3 tools with valid JSON schemas
- [x] Test 5: SQL → math chain ends on an assistant message within 3 turns
- [x] Loop stops at `max_turns`; a raising tool comes back as an error string
- [x] Client/loop audit findings fixed, one commit each

**Real input:** §3 three-tool prompt against the real server, LLM, and
weather API; outcome logged.

## M6: Web UI (Streamlit)
**Why:** §4 Step 4 + demo surface. The UI collects input and displays events;
orchestration stays in the loop.
- [ ] Chat console
- [ ] Inspector: discovered tools + schemas
- [ ] Timeline: tool + args → dispatch → raw return; iteration count, latency
- [ ] Workbench: both §4.4 probes, rejected live, app stays up
- [ ] Errors shown friendly; no stack traces in the UI

**Done when:** the demo script runs from the browser with no terminal, and a
browser QA pass is done.

## M7: Docker (Option A)
- [ ] `Dockerfile` + `docker-compose.yml`; UI spawns the MCP server as a
      child process over stdio in the same container
- [ ] `.env` via `env_file`; nothing secret in the image
- [ ] `.dockerignore`: `.venv`, `.git`, `.env*`, `tests/`, `docs/`
- [ ] `docker compose up` run for real, demo prompt succeeds

## M8: README, video, submission
- [ ] README per §7: Mermaid sequence diagram, install, tool specs +
      security boundaries, adversarial vectors with evidence, commands,
      audit summary; every command re-run
- [ ] Dependency cleanup (drop unused `openai`/`fastapi`/`uvicorn`), `uv sync`,
      tests re-run
- [ ] Video 5:00–7:00, webcam throughout, §5 structure; rehearsed; link
      tested logged out
- [ ] Repo public and pushed; §6 template submitted

## Demo script
1. §3 prompt → all three tools fire → grounded summary
2. Adversarial SQL probe → rejected live
3. Math ACE probe → rejected live
4. Sequential-tool prompt → timeline shows both calls
5. `uv run pytest -v` → all green

## Scope cuts (in this order, only if needed)
1. UI polish (keep the timeline)
2. Docker polish
3. Extra probes beyond two

Never cut: audit log, Tests 6–7, `mode=ro` + SELECT-only, AST whitelist,
`max_turns`.

## Rubric cross-check
| Category | Pts | Milestones |
|---|---|---|
| MCP server & tools | 20 | M2, M4 |
| Client & loop | 20 | M2, M5 |
| Zero-trust security | 20 | M3, M4 |
| AI audit log | 15 | M2, M3 |
| QA test suite | 10 | M4, M5 |
| UI, video, professionalism | 15 | M6, M8 |
