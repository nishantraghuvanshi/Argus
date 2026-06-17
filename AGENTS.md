# Repository Guidelines

## Project Overview

**ARGUS** is a multi-agent AI Security Operations Center (SOC) for decentralized AI compute infrastructure (GPU clusters, inference APIs, multi-tenant clouds). Six specialized LLM agents coordinate through the **Band** platform (WebSocket chat rooms) to detect, triage, attribute, adversarially challenge, forensically scope, and contain threats that operate below the visibility of traditional security tools (e.g. mid-inference RCE, GPU Rowhammer, cryptojacking). Built for the Band of Agents Hackathon 2026 — Track 3: Regulated & High-Stakes Workflows.

The key differentiator is **SKEPTIC**, an adversarial agent that tries to disprove every threat attribution before it reaches forensics, and a **human-in-the-loop** approval gate before any containment executes.

## Architecture & Data Flow

The system is three cooperating layers. The backend runs all six agents **and** the API in a single asyncio event loop (`backend/main.py`); the frontend is an independent static SPA.

```
                       Band platform (wss://app.band.ai)  ← long-lived agent WebSockets
                            ▲   │
        ┌───────────────────┘   └──────────────┐
        │   6 agents (langgraph react agents)   │
        │   SENTINEL IRIS PHANTOM SKEPTIC       │   backend.main (one process)
        │   ORACLE GUARDIAN                     │
        └───────────────────┬───────────────────┘
                            │ non-blocking POST /events
                            ▼
                  FastAPI + SQLite (WAL)  ── SSE /stream ──►  React dashboard
                            ▲                                    │
                            └──────── /trigger /approve ─────────┘
```

**Incident flow** (each arrow is a structured JSON message in a Band room, mentioning the next agent by `@handle`):

1. **Trigger** — `POST /trigger` (or a live SIEM) creates a Band room via the Agent API (using SKEPTIC credentials), adds SENTINEL, and posts the SIEM alert.
2. **SENTINEL** (orchestrator) parses the alert, creates the incident room, adds all five worker agents, and `@mentions` IRIS.
3. **IRIS** → `TRIAGE_REPORT::` (severity, false-positive flag, asset type). SENTINEL closes on false positive, else routes to PHANTOM.
4. **PHANTOM** → `THREAT_INTEL::` (CVE, MITRE technique, threat actor). Routes to SKEPTIC.
5. **SKEPTIC** → `SKEPTIC_VERDICT::` (attribution holds? counter-evidence, lowered confidence). Routes to ORACLE either way.
6. **ORACLE** → `FORENSIC_REPORT::` (timeline, affected nodes/customers, blast radius). Routes to GUARDIAN.
7. **GUARDIAN** → `CONTAINMENT_PLAN::` (T0/T1/T2 actions, risk, regulatory flags). SENTINEL requests **human approval**.
8. **Human** clicks APPROVE/REJECT on the dashboard → `POST /approve` posts the decision back into the Band room → SENTINEL routes GUARDIAN to execute or stand down.
9. **GUARDIAN** → `EXECUTION_REPORT::` → incident closed.

**Why Band is load-bearing:** every handoff is a Band message; the room *is* the auditable compliance trail (DORA/SOX/HIPAA). SENTINEL routes by `@mention`, not by function calls. Remove Band and coordination collapses.

### How agents observe the world: `FilteredLangGraphAdapter`

Each agent wraps a LangGraph react agent in `backend/band/filtered_adapter.py:FilteredLangGraphAdapter` (subclass of Band's `LangGraphAdapter`). Its `on_message` applies four guards before invoking the LLM:

- **Guard 0** — message-ID dedup (Band re-delivers on ack failure; prevents retry storms). ID is added before processing and *removed on exception* so genuine LLM failures still retry.
- **Guard 1** — stale timestamp (drops backlog messages older than `AGENT_STARTUP_TIME - 60s`).
- **Guard 2** — spam follow-up phrases (dropped unless they contain a structured report keyword).
- **Guard 3** — duplicate structured report (dedup key `"KEYWORD::alert_id"` per room; the first `INC-XXXX` seen in a room is treated as canonical).

When a structured report passes the guards, `_try_emit()` fires a **non-blocking** `POST /events` to the dashboard (failures swallowed — never blocks agents), then delegates to `super().on_message()` → LangGraph.

### LLM provider selection & Featherless gate

`backend/band/config.py:get_llm()` selects a single provider per agent from `LLM_PROVIDER` (default `groq`), overridable per agent via `LLM_PROVIDER_<AGENT>` (e.g. `LLM_PROVIDER_SENTINEL=featherless`). Supported: `groq`, `featherless`, `gemini`, `aiml`. There is **no cross-provider fallback chain** — the provider is chosen explicitly so behavior is predictable.

`groq` is the default because it has no concurrency cap and is the known-good deploy. `featherless` is the partner model, but Featherless's free tier caps concurrency at 4 units (14B model = 1 unit); ARGUS's 6 agents on one event loop can breach that, and the resulting `429 concurrency_limit_exceeded` fails permanently under the OpenAI client's single retry — leaving incidents stuck mid-workflow (this was the production stall; the sibling Mandate project fixed it the same way). So when `featherless` is selected, every call passes through a **global concurrency semaphore** (`_LLM_GATE`, size `FEATHERLESS_CONCURRENCY`, default 3) via the `_make_gated_chat()` `ChatOpenAI` subclass, which also retries 429s up to 4× with backoff. Per-agent model overrides: `FEATHERLESS_MODEL_<AGENT>`, `GROQ_MODEL`, `GEMINI_MODEL`, `AIML_MODEL`. `enable_context_hydration=False` — agents never replay room history, only messages sent to them.

## Key Directories

```
argus/
├── backend/
│   ├── main.py            # Entry point: starts 6 agents + uvicorn in one event loop
│   ├── agents/            # One file per agent; create_<name>_agent() -> band.Agent
│   ├── api/               # FastAPI app, SQLite event store, dashboard models
│   ├── band/              # Band config, LLM factory, FilteredLangGraphAdapter
│   ├── schemas/           # Pydantic inter-agent message schemas
│   └── tools/             # Mock SIEM telemetry generator
├── frontend/              # React + TypeScript + Vite SPA dashboard
│   └── src/{components,hooks,App.tsx}
├── agent_config.yaml      # Band agent IDs/keys/handles (dev only)
├── Dockerfile             # Backend container (python:3.11-slim + uv)
├── startup.sh             # Container CMD: uv run python -m backend.main
├── fly.toml               # Fly.io deploy (persistent volume at /data)
├── railway.json           # Railway deploy (Dockerfile builder, /health)
└── pyproject.toml         # Backend deps (managed by uv)
```

- **`backend/agents/`** — each agent is self-contained: a module-level `SYSTEM_PROMPT` (f-string) + a `create_<name>_agent()` factory. SENTINEL is the only orchestrator; the other five are single-shot responders that emit one report and stop.
- **`backend/band/`** — the `__init__.py` flat-re-exports everything (`get_llm`, `agent_creds`, `agent_handle`, `WS_URL`, `REST_URL`, `BAND_SESSION_CONFIG`, `AGENT_STARTUP_TIME`, `FilteredLangGraphAdapter`); agents import from `backend.band`, never from the submodule.
- **`backend/api/`** — FastAPI server + persistence. `event_store.py` holds the single SQLite connection and the SSE subscriber fan-out.
- **`frontend/src/`** — `App.tsx` orchestrates panels; `hooks/useSSE.ts` owns all event state; `components/` are presentational.

## Development Commands

**Backend** (Python 3.11, [uv](https://docs.astral.sh/uv/) package manager):

```bash
uv sync                                    # install backend deps from uv.lock
uv run python -m backend.main              # run agents + API together (port 8000) — the real entrypoint
uv run python -m backend.api.main          # run API standalone (agents not connected)
uv run python test_band.py                 # manual integration smoke test (needs live Band agents)
uv run python trigger_alert.py <scenario>  # print a formatted alert for manual Band posting
```

> Note: `startup.sh` and the `Dockerfile` both run `uv run python -m backend.main`, which serves **agents + API in one process**. The README's "three terminals" flow predates this consolidation.

**Frontend** (npm, Node 18+):

```bash
cd frontend
npm install
npm run dev        # vite dev server on :5173, proxies API routes to :8000
npm run build      # tsc -b && vite build  → dist/
npm run lint       # eslint (flat config)
npm run preview    # serve the production build
```

Open <http://localhost:5173>, click **Fire Alert**, pick a scenario. Four scenarios: `volt_typhoon`, `gpu_rowhammer`, `cryptojacking`, `false_positive`.

## Code Conventions & Common Patterns

**Backend (Python):**

- `from __future__ import annotations` at the top of every module (PEP 563 deferred evaluation).
- Modern union syntax (`str | None`, `dict[str, Any]`); full type hints; **Pydantic v2** for all schemas/models.
- Async-first: `async def`, `asyncio.gather`, `async with aiohttp.ClientSession()`. `backend/main.py:main()` is the single `asyncio.run()` root.
- **Logging** via stdlib `logging` with named loggers (`logging.getLogger(__name__)`). `backend/main.py` installs a custom `_OneLiner` filter and forces noisy Band/LangChain loggers to `WARNING`. Prefer this over `print` in backend code.
- **Agent system prompts** are large f-string constants (module-level `SYSTEM_PROMPT`). JSON examples inside use doubled braces (`{{ }}`). The inter-agent protocol is the literal `KEYWORD::` sentinel (`TRIAGE_REPORT::`, `THREAT_INTEL::`, `SKEPTIC_VERDICT::`, `FORENSIC_REPORT::`, `CONTAINMENT_PLAN::`, `EXECUTION_REPORT::`) followed by a JSON block — when adding/changing a report type, update the keyword lists in `filtered_adapter.py` (`_REPORT_KEYWORDS`, `_KEYWORD_TO_EVENT`) and the matching `event_type` in `api/models.py`.
- **Config resolution** (`band/config.py:agent_creds`, `api/main.py:_agent_cfg`): env vars first (`<NAME>_AGENT_ID` / `<NAME>_API_KEY` / `<NAME>_HANDLE`), falling back to `agent_config.yaml` (dev only — not present in production containers).
- **Error handling philosophy:** dashboard/UI failures must never block agent coordination — `_emit_event` and the Band POST calls swallow exceptions. LLM/tool failures in the adapter *do* propagate (after restoring retryability) so Band can re-deliver.

**Frontend (TypeScript/React):**

- **React 19**, function components, hooks-only. One custom hook (`useSSE`) owns all server state; components are pure/presentational and receive `events: DashboardEvent[]` via `Props`.
- `interface Props { events: DashboardEvent[] }` is the near-universal component signature. Use `import type` for type-only imports (`verbatimModuleSyntax: true`).
- **Styling:** Tailwind CSS v4 utility classes + a small amount of plain global CSS (`App.css`, `index.css` define `.panel`, `.panel-title`, design tokens). No CSS modules. Agent identity colors live in lookup `Record<string, string>` maps (`AGENT_COLORS`, `AGENT_BORDERS`) inside components.
- API base resolved once per module: `import.meta.env.VITE_API_BASE || 'http://localhost:8000'`. Axios for mutations (`/trigger`, `/approve`, `/delete`); native `EventSource` for the SSE stream.
- Strict TS config: `noUnusedLocals`, `noUnusedParameters`, `erasableSyntaxOnly`, `noFallthroughCasesInSwitch`. ES2023 target (`Array.findLast` is used).
- Event-type → UI mapping is centralized in lookup tables (e.g. `AgentGraph.tsx:EDGES_BY_TYPE`, `BandThread.tsx:TYPE_LABELS`); extend these rather than scattering conditionals.

## Important Files

| File | Role |
|---|---|
| `backend/main.py` | Process entry; `async main()` spawns 6 agents + uvicorn via `asyncio.gather`; logging setup + SIGINT/SIGTERM handler (`os._exit`). |
| `backend/agents/sentinel.py` | Orchestrator; contains the full multi-step routing protocol as a system prompt. The reference for the entire incident workflow. |
| `backend/agents/{iris,phantom,skeptic,oracle,guardian}.py` | Worker agents — each defines its report schema in-prompt and emits exactly one message. |
| `backend/band/config.py` | `get_llm()` (provider dispatch + Featherless concurrency gate), `agent_creds`/`agent_handle`, Band WS/REST URLs, `BAND_SESSION_CONFIG`, `AGENT_STARTUP_TIME`. |
| `backend/band/filtered_adapter.py` | `FilteredLangGraphAdapter` — the message guards, dedup, and dashboard emission. The most subtle file in the repo. |
| `backend/api/main.py` | FastAPI `app`; all routes; `_SCENARIOS` (the four demo alert payloads); `/trigger` Band Agent API orchestration. |
| `backend/api/event_store.py` | SQLite (WAL) schema + `publish`/`subscribe`/`get_history`/`register_room`/`get_room`/`delete_incident`. Single shared connection. |
| `backend/api/models.py` | `DashboardEvent` — the canonical `event_type` Literal union that every SSE consumer keys off. |
| `backend/schemas/messages.py` | Inter-agent Pydantic schemas: `SiemAlert`, `TriageReport`, `ThreatIntelReport`, `ForensicReport`, `ContainmentPlan`/`ContainmentAction`, `SkepticVerdict`. |
| `backend/tools/mock_telemetry.py` | Demo `SiemAlert` scenarios + `format_alert_for_band`. |
| `frontend/src/App.tsx` | Dashboard shell; incident tabs; wires `useSSE` → panels. |
| `frontend/src/hooks/useSSE.ts` | `EventSource` client; owns the `DashboardEvent[]` array + `removeIncident`. |
| `agent_config.yaml` | Band agent identity for local dev (gitignored from prod). |

## Runtime / Tooling Preferences

- **Python:** 3.11 exactly (`.python-version` = `3.11`, Dockerfile `python:3.11-slim`). Always invoke via `uv run` so the locked environment is used.
- **Package manager (backend):** `uv` (`uv.lock` is committed; Dockerfile runs `uv sync --frozen`). Do not use pip/poetry.
- **Package manager (frontend):** npm (`package-lock.json` committed). Node 18+.
- **Production backend runtime:** a long-lived persistent process (agents hold open WebSockets to Band). Fly.io sets `auto_stop_machines = false`, `min_machines_running = 1`. Never deploy the backend to a serverless/instantaneous-cold-start host.
- **Database:** SQLite in WAL mode at `DB_PATH` (default `events.db`; auto-set to `/data/events.db` when a `/data` volume is mounted — see `startup.sh`). Upgrade path to Postgres is documented but not implemented.
- **Frontend deploy target:** Vercel (static SPA, `vercel.json` SPA rewrite); set `VITE_API_BASE` to the backend URL at build time.

## Testing & QA

There is a small **pytest contract-test suite** under `tests/` covering the inter-agent Pydantic schemas, the mock telemetry generator, the dashboard event model, and the `FilteredLangGraphAdapter` message-classification rules. It needs no network or credentials:

```bash
uv run pytest            # run the contract tests
```

Beyond that, QA is end-to-end and largely manual:

- **`test_band.py`** — a manual integration smoke test ("Phase 3 verification"). Run with `uv run python test_band.py`, then message SENTINEL in the Band web UI; it asserts the SENTINEL↔IRIS round-trip works over live WebSockets. Not part of CI.
- **`/debug/env`** — a dev-only endpoint reporting which LLM keys and agent credentials the server can see; use it to diagnose missing-config incidents.
- **`/health`** — Railway healthcheck target.
- **Primary verification:** run the full stack locally, `POST /trigger` (or click Fire Alert), and watch the dashboard: the AlertFeed, AgentGraph, BandThread, ThreatIntelPanel, BlastRadius, and ApprovalPanel should populate in workflow order, ending in `incident_closed`. The false-positive scenario should close at IRIS without escalation.

When changing agent behavior or message schemas, add/extend the relevant `tests/` contract test, then do a live `volt_typhoon` run through to `EXECUTION_REPORT`. Lint the frontend with `npm run lint`; there is no backend linter configured.

## Environment Variables

See `.env.example` for the canonical list. Critical groups:

- **Band endpoints:** `THENVOI_REST_URL`, `THENVOI_WS_URL` (defaults point at `app.band.ai`).
- **LLM provider:** `LLM_PROVIDER` (default `groq`; one of `groq`/`featherless`/`gemini`/`aiml`), overridable per agent via `LLM_PROVIDER_<AGENT>`. Set the matching `*_API_KEY` (`GROQ_API_KEY`, `FEATHERLESS_API_KEY`, `AIML_API_KEY`, `GOOGLE_API_KEY`). `FEATHERLESS_CONCURRENCY` (default 3) caps concurrent Featherless calls (only used when provider is `featherless`). Model overrides: `GROQ_MODEL`, `GEMINI_MODEL`, `FEATHERLESS_MODEL`, `AIML_MODEL`, and per-agent `FEATHERLESS_MODEL_<AGENT>`.
- **Agent identity (production):** `<NAME>_AGENT_ID`, `<NAME>_API_KEY`, `<NAME>_HANDLE` for each of the six agents — required when `agent_config.yaml` is absent.
- **Runtime:** `PORT` (default 8000), `DB_PATH` (default `events.db`, `/data/events.db` on a volume), `DASHBOARD_URL` (URL the agents' adapter POSTs structured events to — defaults to `http://localhost:8000/events`, same process).
- **Frontend build:** `VITE_API_BASE` (production backend URL).
