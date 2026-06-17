# ARGUS — AI Infrastructure Security Operations Center

> Multi-agent threat detection, investigation, and containment for decentralized AI compute networks.

Built for the **Band of Agents Hackathon 2026 — Track 3: Regulated & High-Stakes Workflows.**

---

## The Problem

Every major enterprise now runs AI workloads on infrastructure they don't fully control — decentralized GPU networks, third-party inference APIs, multi-tenant cloud clusters. The attacks against this infrastructure are already confirmed:

- **CVE-2025-30165** (vLLM RCE, CVSS 8.0) — remote code execution mid-inference via unexpected outbound network calls
- **CVE-2025-23254** (NVIDIA TensorRT-LLM, CVSS 8.8) — GPU memory access anomalies enabling RCE
- **GPU Rowhammer** (USENIX Security 2025) — bit-flip corruption of co-tenant model weights at the hardware level
- **ReversingLabs HuggingFace campaign** (2025) — malware embedded inside model checkpoints, executing at inference time

None of this looks like an attack on the surface. A compromised node processes jobs, returns outputs, and passes health checks. The anomaly is behavioral — subtle output divergence, unexpected memory access, unusual network calls mid-inference. No existing SOC tool monitors for this.

**ARGUS does.**

---

## What It Is

ARGUS is a multi-agent AI Security Operations Center purpose-built for AI infrastructure. Six specialized agents coordinate through **Band** to detect, investigate, and contain threats that operate below the visibility of traditional security tools.

```
SIEM Alert
    │
    ▼
SENTINEL (Orchestrator) ──────────────────────────────────────┐
    │                                                          │
    ├──► IRIS (Triage)           Severity classification       │
    │        │ TRIAGE_REPORT                                   │
    │        ▼                                                 │
    ├──► PHANTOM (Threat Intel)  CVE + actor mapping           │
    │        │ THREAT_INTEL                                    │
    │        ▼                                                 │
    ├──► SKEPTIC (Challenger)    Adversarial attribution check │
    │        │ SKEPTIC_VERDICT                                 │
    │        ▼                                                 │
    ├──► ORACLE (Forensics)      Blast radius + timeline       │
    │        │ FORENSIC_REPORT                                 │
    │        ▼                                                 │
    └──► GUARDIAN (Containment)  Plan → human approval → exec  │
             │ CONTAINMENT_PLAN                                │
             ▼                                                 │
        Human Analyst ──── APPROVE / REJECT ──────────────────┘
             │ APPROVED
             ▼
        GUARDIAN executes → EXECUTION_REPORT → INCIDENT CLOSED
```

Every handoff is a structured JSON message through a Band room — creating a live, auditable provenance record for the entire investigation.

---

## The Six Agents

| Agent | Role | LLM |
|---|---|---|
| **SENTINEL** | Orchestrator — creates the Band incident room, routes between agents, escalates to human | Configurable |
| **IRIS** | First responder — classifies severity, detects false positives, recommends investigation path | Configurable |
| **PHANTOM** | Threat intelligence — maps anomalies to CVEs, MITRE ATT&CK techniques, known threat actors | Configurable |
| **SKEPTIC** | Adversarial challenger — actively tries to disprove PHANTOM's attribution before it reaches forensics | Configurable |
| **ORACLE** | Forensics — traces job routing history, identifies every affected workload, maps blast radius across customers | Configurable |
| **GUARDIAN** | Containment — designs the plan, waits for human approval, then executes and reports | Configurable |

**SKEPTIC** is the key differentiator. After PHANTOM attributes an anomaly to CVE-2025-30165, SKEPTIC challenges it — looking for alternative explanations, missing evidence, or over-confident attribution. Only attributions that survive the challenge proceed to forensics. This prevents false positive containment of legitimate providers.

---

## Demo Scenarios

Four pre-built scenarios demonstrate different attack types:

| Scenario | CVE / Technique | Node | Key Signal |
|---|---|---|---|
| **Volt Typhoon** | CVE-2025-30165 (vLLM RCE) | Node #147, Eastern Europe | Output divergence 3.2σ + outbound TCP to Tor exit node |
| **GPU Rowhammer** | USENIX 2025 hardware attack | Node #31, US-East | Bit-flip pattern in co-tenant memory, 12% accuracy drop |
| **Cryptojacking** | T1496 Resource Hijacking | Node #89, APAC | xmrig-gpu spawned mid-inference, traffic to mining pool |
| **False Positive** | — | Node #12, US-West | 0.8σ divergence, no corroboration — IRIS closes it immediately |

---

## Dashboard

A real-time React dashboard shows the full investigation as it happens:

- **Alert Feed** — incoming SIEM alerts with live triage enrichment (severity, node, anomaly detail)
- **Agent Coordination** — live ReactFlow graph showing which agent is computing (orange pulse), which have responded (blue), and the active routing edge (orange animated arrow)
- **Incident Room** — the full Band thread with structured data chips per message (CVE badges, node chips, confidence bars, verdict tags)
- **Threat Intelligence** — PHANTOM's CVE/actor/technique findings with SKEPTIC's confirmation or challenge
- **Blast Radius** — ORACLE's affected nodes, customer list, lateral movement risk, attack timeline
- **Human Approval** — GUARDIAN's containment plan with tier-classified actions (T0/T1/T2), risk level, regulatory obligations, and APPROVE/REJECT buttons

Multiple incidents can be fired simultaneously. The incident selector tabs in the header isolate each incident's data across all panels.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Agent framework | Band SDK + LangGraph |
| LLM providers | Groq (llama-3.3-70b), Featherless AI (Qwen2.5-72B), AI/ML API (gpt-4o-mini), Gemini |
| Backend | FastAPI + SSE + aiohttp |
| Persistence | SQLite (WAL mode, upgradeable to PostgreSQL) |
| Frontend | React + TypeScript + Vite + Tailwind CSS v4 + ReactFlow |
| Threat intelligence | MITRE ATT&CK framework + real 2025 CVEs |

---

## Local Development

### Prerequisites

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) package manager
- Node.js 18+ (for the frontend)
- A Band account with 6 registered agents (SENTINEL, IRIS, PHANTOM, ORACLE, GUARDIAN, SKEPTIC)

### 1. Clone and install

```bash
git clone <repo-url>
cd argus
uv sync
cd frontend && npm install && cd ..
```

### 2. Configure environment

Copy and fill in your credentials:

```bash
cp .env.example .env
```

```env
# Band platform
THENVOI_REST_URL=https://app.band.ai/
THENVOI_WS_URL=wss://app.band.ai/api/v1/socket/websocket

# LLM provider — set LLM_PROVIDER once for all agents (default: groq).
#   groq | featherless | gemini | aiml
# Override per agent with LLM_PROVIDER_<AGENT> (e.g. LLM_PROVIDER_SENTINEL=featherless).
# Only the selected provider's key is required.
#LLM_PROVIDER=groq
GROQ_API_KEY=your_groq_key
FEATHERLESS_API_KEY=your_featherless_key
AIML_API_KEY=your_aiml_key
GOOGLE_API_KEY=your_gemini_key
```

Fill in `agent_config.yaml` with your Band agent IDs, API keys, and handles:

```yaml
sentinel:
  agent_id: "..."
  api_key:  "band_a_..."
  handle:   "@yourorg/argus-sentinel"

iris:
  agent_id: "..."
  api_key:  "band_a_..."
  handle:   "@yourorg/argus-iris"

# ... phantom, oracle, guardian, skeptic
```

### 3. Run

Two terminals — `backend.main` runs the six agents **and** the FastAPI API in a single process:

```bash
# Terminal 1 — all six agents + the FastAPI dashboard API (port 8000)
uv run python -m backend.main

# Terminal 2 — React frontend
cd frontend && npm run dev
```

(To run the API without the agents, use `uv run python -m backend.api.main`.)

Open [http://localhost:5173](http://localhost:5173), click **Fire Alert**, select a scenario.

---

## Deployment

The backend requires a persistent process host (the agents hold long-lived WebSocket connections to Band). The frontend is a static SPA deployable anywhere.

### Backend — Fly.io (recommended)

Requires a credit card but runs within Fly's free allowance.

```bash
# Install flyctl: https://fly.io/docs/hands-on/install-flyctl/
fly auth signup

cd argus
fly launch --no-deploy          # reads fly.toml, creates the app
fly volumes create argus_data --size 1 --region sin   # persistent SQLite

fly secrets set \
  LLM_PROVIDER=groq \
  GROQ_API_KEY=sk-... \
  FEATHERLESS_API_KEY=... \
  AIML_API_KEY=... \
  GOOGLE_API_KEY=...

fly deploy
```

Your backend will be live at `https://argus-soc.fly.dev` (or your chosen app name — update `app =` in `fly.toml` to something unique).

### Backend — Railway (no credit card)

1. Create a [Railway](https://railway.app) account (Trial plan, no CC)
2. New Project → Deploy from GitHub → select this repo
3. Set root directory to `argus/`
4. Add environment variables in the Railway dashboard
5. Copy the generated service URL

### Frontend — Vercel (free, no credit card)

```bash
cd argus/frontend
npx vercel --prod
```

When prompted, set the environment variable:
```
VITE_API_BASE=https://argus-soc.fly.dev   # or your Railway URL
```

Or import via the Vercel dashboard: set root to `argus/frontend`, add `VITE_API_BASE`.

### Environment variables for production

| Variable | Where | Description |
|---|---|---|
| `LLM_PROVIDER` | Backend | Provider for all agents (default `groq`): `groq`/`featherless`/`gemini`/`aiml`. Per-agent override: `LLM_PROVIDER_<AGENT>`. Set the matching `*_API_KEY` |
| `GROQ_API_KEY` | Backend | Groq API key |
| `FEATHERLESS_API_KEY` | Backend | Featherless AI key |
| `AIML_API_KEY` | Backend | AI/ML API key |
| `GOOGLE_API_KEY` | Backend | Google Gemini key |
| `PORT` | Backend | Uvicorn port (Fly/Railway set this automatically) |
| `DB_PATH` | Backend | SQLite path — auto-set to `/data/events.db` if volume is mounted |
| `DASHBOARD_URL` | Backend | Agents → API URL (default: `http://localhost:8000/events`) |
| `VITE_API_BASE` | Frontend build | Production backend URL |

---

## Project Structure

```
argus/
├── backend/
│   ├── agents/          # One file per agent (sentinel, iris, phantom, oracle, guardian, skeptic)
│   ├── api/             # FastAPI app — SSE stream, /trigger, /approve, /history
│   ├── band/            # Band config, LLM factory, FilteredLangGraphAdapter
│   ├── schemas/         # Pydantic message schemas (TriageReport, ThreatIntelReport, …)
│   └── tools/           # Mock telemetry generator
├── frontend/
│   └── src/
│       ├── components/  # AlertFeed, AgentGraph, BandThread, ThreatIntelPanel, BlastRadius, ApprovalPanel
│       └── hooks/       # useSSE — SSE client + event state
├── agent_config.yaml    # Band agent IDs, API keys, handles
├── Dockerfile           # Backend container
├── startup.sh           # Starts agents + uvicorn in one container
└── fly.toml             # Fly.io deployment config
```

---

## Why Band Is Load-Bearing

Band is not a reporting channel in ARGUS — it is the investigation infrastructure.

- **Every agent handoff is a Band message** — SENTINEL routes by mentioning agents in the room, not by calling functions. Remove Band and the coordination collapses.
- **The Band room is the audit trail** — every finding, vote, and human decision is timestamped in the room. This is the compliance record for DORA/SOX/HIPAA — no reconstruction needed.
- **SKEPTIC challenges through Band** — the adversarial verification happens in the same room, visible to all agents. The investigation reaches a better answer than any single agent could alone.
- **Human approval flows through Band** — the analyst's decision re-enters the Band room as a message, which SENTINEL routes to GUARDIAN for execution. The human is part of the protocol, not an external override.

A single agent monitoring a 200-node compute network cannot work. Five coordinated agents, each specialized, each sharing structured findings through Band, can — and their coordination produces an audit trail that no single-agent system can generate.

---

*Track 3 — Regulated & High-Stakes Workflows | Band of Agents Hackathon 2026*
