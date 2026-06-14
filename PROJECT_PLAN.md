# ARGUS — Multi-Agent AI Infrastructure Security Operations Center
## Full Project Plan | Band of Agents Hackathon, June 12–19, 2026

> Track 3 — Regulated & High-Stakes Workflows
> Team: 4+ people | Interface: Web Dashboard | Primary focus: AI Infrastructure / Decentralized Compute Security

---

## 1. The One-Liner

**ARGUS** is a multi-agent AI Security Operations Center that detects, investigates, and responds to security threats inside decentralized AI compute networks — GPU clusters, inference pipelines, and model supply chains — with five specialized agents coordinating through Band and a human operator approving every containment action before production inference is disrupted.

---

## 2. The Problem (Confirmed, Specific, Current)

The World Economic Forum declared in April 2026 that AI infrastructure must be treated as critical infrastructure. The threats that justify that declaration are already confirmed with real CVEs and real incidents:

| Threat | Evidence | Year |
|---|---|---|
| GPU Rowhammer on cloud co-tenant GPUs | USENIX Security 2025 — bit flips in victim's model computation | 2025 |
| RCE in NVIDIA TensorRT-LLM | CVE-2025-23254, CVSS 8.8 | 2025 |
| RCE in vLLM inference framework | CVE-2025-30165, CVSS 8.0 | 2025 |
| RCE in Modular Max Server | CVE-2025-60455 | 2025 |
| Malware hidden in Hugging Face models | ReversingLabs confirmed | 2025 |
| Cryptojacking via GPU RCE | arXiv 2025 documentation | 2025 |
| Physical destruction of cloud data centers | Iranian drones, AWS UAE/Bahrain | March 2026 |

**The gap:** All of these threats operate at the infrastructure layer, below the visibility of application-level security tools. A compromised node processes jobs, returns outputs, passes health checks — the anomaly is behavioral. No existing SOC tool was built to detect behavioral anomalies in AI compute pipelines.

**The NativelyAI relevance:** NativelyAI's NativeCompute dispatches AI workloads across 200+ GPU/CPU providers in 40 countries. Every provider node is an unverified execution environment. ARGUS is the runtime verification and incident response layer this architecture needs — and that currently does not exist.

---

## 3. Agent Roster (5 agents + 1 human)

### SENTINEL — Orchestrator
- Creates the Band incident room for each alert
- Routes tasks to the correct specialized agent via @mention
- Tracks full case state across the Band room
- Escalates to human operator when GUARDIAN's plan is ready
- Archives the Band room as the permanent audit record on closure
- **Never performs analysis** — pure coordination brain

### IRIS — Detection & Triage
- Monitors incoming telemetry from compute job monitoring
- Detects: output divergence from baseline, unexpected network calls mid-inference, memory access outside model footprint, GPU utilization anomalies (cryptojacking), provider node behavioral fingerprint shifts
- Classifies: CRITICAL / HIGH / MEDIUM / LOW + false positive probability
- Posts structured triage report to Band room
- **Key tools:** telemetry parser, baseline comparator, asset classifier (which enterprise customer, which workload type, which provider region)

### PHANTOM — Threat Intelligence
- Receives IRIS's triage report via Band
- Cross-references anomaly signatures against: known CVE patterns (vLLM, TensorRT-LLM, etc.), ReversingLabs / Hugging Face malware campaign signatures, compromised GPU provider histories, MITRE ATT&CK supply chain techniques
- Identifies likely attack vector and threat actor profile
- Assigns confidence score to attribution
- **Key tools:** ChromaDB vector search over CVE database, MITRE ATT&CK corpus, known campaign signatures

### ORACLE — Forensic Correlator
- Receives PHANTOM's intel via Band
- Builds the full incident timeline: when did the anomaly start, which jobs were affected, which enterprise customers' workloads passed through the compromised node
- Maps lateral movement risk: can this node reach other nodes in the cluster?
- Estimates blast radius: number of affected workloads, data exposure risk, output integrity risk
- **Key tools:** job routing history query (mock), node topology mapper, customer workload tracker

### GUARDIAN — Containment Planner
- Receives ORACLE's forensic report via Band
- Designs remediation plan: isolate node, re-route active jobs, notify affected customers, preserve forensic image
- Assesses each action's operational risk: will isolating this node disrupt active production inference? For how long?
- **Never executes on production systems autonomously** — packages the plan and escalates to human via Band
- **Key tools:** node isolation simulator, job re-routing calculator, customer notification drafter, rollback planner

### SKEPTIC — Adversarial Verifier (spawned dynamically by SENTINEL)
- Recruited by SENTINEL through Band after PHANTOM makes an attribution
- Specifically tasked to **disprove** PHANTOM's findings — independent, adversarial
- Posts counter-evidence or confirmation into the Band room
- Attribution is only confirmed if SKEPTIC cannot refute it
- Prevents false positive containment of legitimate provider nodes

### Human Operator (HITL via Band — T2 only)
- Receives GUARDIAN's T2-tier plan in the Band room
- Reviews the complete case thread — every agent's finding and every vote in one place
- Approves, rejects, or modifies via Band — response is machine-readable JSON
- SENTINEL parses the response and executes precisely
- Every decision is timestamped and signed in Band

---

## 4. Band Coordination Flow (with all 7 Band capabilities)

```
Telemetry anomaly detected
        │
        ▼
SENTINEL creates Band room: #INC-{id}-{timestamp}
  → @mentions IRIS: "Triage this compute anomaly"
        │
        ▼
IRIS classifies + scores
  → Posts structured triage report (JSON) to Band room
  → FALSE POSITIVE → SENTINEL closes room, compliance artifact exported
  → REAL THREAT → @mentions PHANTOM: "Enrich with threat intel"
        │
        ▼
PHANTOM maps to CVEs + campaigns
  → Posts threat intel brief to Band room
  → ORACLE may CHALLENGE via Band: "blast radius inconsistent — re-examine"
  → PHANTOM responds with updated evidence (deliberation in Band)
  → @mentions ORACLE: "Build full incident timeline"
        │
        ▼
ORACLE builds forensic picture
  → Posts timeline + blast radius to Band room
  → SENTINEL recruits SKEPTIC via Band: "Try to disprove PHANTOM's attribution"
  → SKEPTIC posts counter-evidence or confirmation into Band room
  → Attribution confirmed only if SKEPTIC cannot refute
        │
        ▼
SENTINEL calls CONSENSUS VOTE through Band
  → IRIS, PHANTOM, ORACLE each post structured vote: ESCALATE / T1-EXECUTE
  → T0 action (re-route inactive job) → GUARDIAN auto-executes, Band logs
  → T1 action (isolate low-traffic node) → unanimous panel vote → auto-execute
  → T2 action (notify customers, regulatory disclosure) → escalate to human
        │
        ▼
GUARDIAN posts machine-readable containment plan (JSON) to Band
  → Action list, risk tier per action, rollback procedures
        │
        ▼ (T2 only)
Human operator reviews full Band thread
  → Approves / Rejects / Modifies → machine-readable response back through Band
  → SENTINEL parses and executes precisely
        │
        ▼
SENTINEL closes incident room
  → Exports full Band thread as compliance certificate (JSON + PDF)
  → Updates PHANTOM's provider reputation ledger in Band shared memory
        │
        ▼
APPROVED → GUARDIAN executes IT-layer actions
           → Notifies affected enterprise customers
           → Band room archived as permanent audit record
REJECTED → SENTINEL logs reason, room archived
```

Every arrow is a Band message. The Band room IS the case file, the audit trail, and the compliance record.

---

## 5. Demo Scenario (scripted, based on real 2025 CVEs)

**"Compromised inference node in a decentralized GPU network — CVE-2025-30165 pattern"**

**The alert:**
```
Anomaly — Provider Node #147 (Eastern Europe, NativeCompute cluster)
Job: enterprise-inference-batch-4821 | Customer: FinServ-Corp
Flags:
  - Output divergence: 3.2σ from baseline on identical prompts
  - Unexpected outbound TCP to 185.220.101.x (Tor exit node) mid-inference
  - Memory allocation 340MB outside expected vLLM model footprint
  - Node #147 provider signature: last flagged in ReversingLabs campaign Q4 2025
Severity: UNKNOWN — awaiting triage
```

**Agent chain:**
- **IRIS** → "CRITICAL. CVE-2025-30165 pattern match (unexpected network call mid-inference in vLLM). Output divergence confirms active inference tampering. Asset: FinServ-Corp production fraud detection model. Not a false positive."
- **PHANTOM** → "Node #147 matches signature from ReversingLabs 2025 Hugging Face campaign. Technique: T1195.002 (Supply Chain Compromise: Compromise Software Supply Chain). Likely objective: exfiltrate inference inputs (FinServ transaction data) and return tampered fraud scores."
- **ORACLE** → "Node #147 processed 847 jobs in the past 72 hours across 3 customers: FinServ-Corp (fraud detection), MedTech-Inc (diagnostic inference), LegalAI-Ltd (contract analysis). All outputs potentially tampered. Lateral movement risk: Node #147 shares cluster segment with 12 additional nodes."
- **GUARDIAN** → "Proposed actions: (1) Isolate Node #147 — estimated 0 active jobs, safe to execute immediately. (2) Re-route 3 affected customers to clean nodes. (3) Flag all FinServ-Corp fraud scores from past 72h for human review — potential fraudulent transactions may have been approved. (4) Preserve forensic image of Node #147. (5) Notify 3 affected enterprise customers. ESCALATING TO OPERATOR."
- **Human approves** → all 5 actions execute → Band room archived with full provenance record.

---

## 6. Full Tech Stack

### Backend
| Component | Technology | Purpose |
|---|---|---|
| Agent framework | `LangGraph` | Each agent's reasoning graph + state management |
| Band coordination | `band-sdk[langgraph]` | Agent identity, rooms, @mentions, handoffs, HITL, audit |
| LLM (pre-kickoff) | `langchain-google-genai` (Gemini 2.0 Flash) | Agent intelligence |
| LLM — PHANTOM + ORACLE | **Featherless AI** (open models) | Threat reasoning, forensic correlation → Featherless partner prize |
| LLM — IRIS | **AI/ML API** | Fast triage classification → AI/ML API partner prize |
| API server | `FastAPI` + `uvicorn` | Backend API, SSE streaming |
| Real-time streaming | Server-Sent Events (SSE) | Stream agent activity to dashboard live |
| Vector database | `ChromaDB` (local) | CVE corpus, MITRE ATT&CK, campaign signatures, playbooks |
| Data validation | `Pydantic` | Structured agent output schemas |
| Environment | `python-dotenv` | Key management |
| Package manager | `uv` | Required by band-sdk |
| Python | 3.11+ | Required by band-sdk |

### Frontend
| Component | Technology | Purpose |
|---|---|---|
| Framework | React + TypeScript | Dashboard |
| Styling | Tailwind CSS | Dark SOC theme (black bg, amber/red alerts) |
| Real-time | SSE consumer | Live agent activity feed |
| Agent flow | React Flow | Visual coordination graph — agents + Band handoffs |
| Timeline | Recharts | Attack timeline, affected workload visualization |
| HTTP | Axios | API calls |

### Data & Knowledge Base
| Component | Source | Notes |
|---|---|---|
| MITRE ATT&CK (Enterprise + ICS) | attack.mitre.org free JSON download | Embedded in ChromaDB |
| CVE corpus (AI frameworks) | NVD public API | CVE-2025-30165, CVE-2025-23254, CVE-2025-60455 + others |
| Campaign signatures | Written from ReversingLabs 2025 reports | Hugging Face malware patterns |
| Synthetic compute telemetry | Generated with Gemini (10 scenarios) | Job logs, anomaly patterns |
| OT/compute playbooks | Written by hand | Response playbooks per threat type |
| Mock provider network | `tools/mock_compute_network.py` | Simulates 200-node compute topology |

---

## 7. Repository Structure

```
aegis/
├── backend/
│   ├── agents/
│   │   ├── sentinel.py          # Orchestrator
│   │   ├── iris.py              # Detection & triage
│   │   ├── phantom.py           # Threat intelligence
│   │   ├── oracle.py            # Forensic correlator
│   │   └── guardian.py          # Containment planner
│   ├── tools/
│   │   ├── mock_compute_network.py   # 200-node simulated provider network
│   │   ├── mock_telemetry.py         # Job telemetry simulator
│   │   ├── threat_intel.py           # ChromaDB search (CVEs, MITRE, campaigns)
│   │   └── playbook.py               # Containment playbook lookup
│   ├── data/
│   │   ├── mitre_attack/        # MITRE ATT&CK Enterprise + ICS JSON
│   │   ├── cve_corpus/          # AI framework CVEs (2025)
│   │   ├── campaign_signatures/ # Hugging Face malware, supply chain campaigns
│   │   ├── playbooks/           # Response playbooks per threat type
│   │   └── sample_alerts/       # 10 synthetic compute anomaly scenarios
│   ├── api/
│   │   └── main.py              # FastAPI + SSE
│   ├── band/
│   │   └── room_manager.py      # Band room creation, archival, HITL
│   ├── agent_config.yaml        # Band agent UUIDs + API keys
│   ├── .env                     # API keys (gitignored)
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── TelemetryFeed.tsx     # Live compute anomaly feed
│   │   │   ├── AgentGraph.tsx        # React Flow — agent coordination viz
│   │   │   ├── IncidentRoom.tsx      # Band room thread (live case file)
│   │   │   ├── ThreatIntelPanel.tsx  # CVE + MITRE technique highlights
│   │   │   ├── BlastRadiusMap.tsx    # Affected nodes + customers viz
│   │   │   └── ApprovalPanel.tsx     # Human HITL APPROVE/REJECT
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── package.json
│   └── tailwind.config.js
├── demo/
│   └── demo_scenario.py         # Fires the Node #147 demo scenario
├── docker-compose.yml
├── README.md
└── .env.example
```

---

## 8. Web Dashboard Layout

**Dark SOC theme.** Six panels visible simultaneously:

1. **Telemetry Feed (top left)** — live stream of compute job anomalies. Severity badges. Click to open incident.
2. **Agent Coordination Graph (top center)** — React Flow. Five agent nodes. Edges light up as Band messages flow between them. The money shot — judges watch the coordination happen in real time.
3. **Incident Room / Band Thread (top right)** — live Band room feed. Every agent post appears as it's made. The case file building itself.
4. **Threat Intel Panel (bottom left)** — when PHANTOM runs, matching CVEs and MITRE techniques highlight here. Shows the CVE number, technique, campaign name, confidence.
5. **Blast Radius Map (bottom center)** — when ORACLE runs, a node topology visualization shows affected provider nodes and enterprise customers highlighted in red.
6. **Human Approval Panel (bottom right)** — activates when GUARDIAN escalates. Shows proposed actions, operational risk per action, and **APPROVE / REJECT** buttons.

---

## 9. Team Roles (4-person split)

| Person | Primary | Secondary |
|---|---|---|
| **P1 — Agent Lead** | All 5 agents (`sentinel`, `iris`, `phantom`, `oracle`, `guardian`) — LangGraph graphs, Gemini/Featherless/AI-ML prompts | Band room manager |
| **P2 — Frontend Lead** | React dashboard — all 6 panels, dark theme, React Flow agent graph, SSE consumer | Demo scenario script, screen recording |
| **P3 — Data & Intel Lead** | ChromaDB pipeline — MITRE ATT&CK, CVE corpus, campaign signatures, synthetic scenarios, playbooks | `tools/` mocks (compute network, telemetry) |
| **P4 — Backend & Integration Lead** | FastAPI server, SSE streaming, Band room manager, docker-compose, deployment | Integration testing, submission assets |
| **P5 (if available) — Presentation Lead** | Slides, demo video script, rehearsals, README, submission copy writing | — |

---

## 10. Day-by-Day Build Plan

### Day 0 — June 12 (Kickoff, 8:30 PM IST)
- Watch kickoff live — capture Band access codes, Featherless promo ($25), AI/ML API promo ($10). **Redeem immediately** — both are capped.
- All team members create Band accounts. P4 registers all 5 agents at band.ai/agents — copy every API key + UUID immediately (shown once only).
- Create lablab.ai project submission shell under name "ARGUS."
- P3 starts downloading MITRE ATT&CK JSON and pulling AI framework CVEs from NVD API.
- P1 starts `uv` environment + `band-sdk[langgraph]` install.
- **Lock: primary demo scenario = Node #147 / CVE-2025-30165 pattern.**

### Day 1 — June 13 (Foundation)
- **P1:** Prove Band end-to-end. SENTINEL creates a room, posts a message, @mentions IRIS, IRIS responds. If this works, everything builds on it. Connect IRIS to Gemini (AI/ML API for IRIS from Day 1).
- **P2:** Bootstrap React, dark theme, 6-panel layout with dummy data.
- **P3:** Load MITRE ATT&CK + CVE corpus into ChromaDB. Write 3 synthetic anomaly scenarios. Write 2 campaign signature files.
- **P4:** FastAPI skeleton + SSE `/stream/incidents` endpoint wired to a dummy emitter.

### Day 2 — June 14 (Agent Intelligence)
- **P1:** Build IRIS (anomaly detection logic, severity scoring, false positive filter). Build PHANTOM (ChromaDB CVE + campaign search). Both through Band.
- **P2:** TelemetryFeed component (SSE-driven). AgentGraph starts lighting up with real node data.
- **P3:** Write 5 more anomaly scenarios. Build `mock_compute_network.py` (200-node simulated topology). Build `mock_telemetry.py`.
- **P4:** Wire P1 agents to P4's FastAPI layer. Incidents persisting to memory.

### Day 3 — June 15 (Full Chain)
- **P1:** Build ORACLE (job routing history, blast radius mapper). Build GUARDIAN (playbook search, risk assessment, human escalation). Wire all 5 agents through Band in sequence.
- **P2:** IncidentRoom component (live Band thread). ApprovalPanel (APPROVE/REJECT wired to API). BlastRadiusMap.
- **P3:** Complete playbook library. Customer workload tracker (which enterprise customers are affected).
- **P4:** Human approval endpoint. Band room archival on case closure.

### Day 4 — June 16 (Sponsor Integration + Depth)
- **All:** Swap PHANTOM + ORACLE to **Featherless AI** open models. IRIS stays on **AI/ML API**. This routes different agents to different sponsors = both partner prizes.
- **P1:** Error handling, retry logic, idempotent Band handoffs.
- **P2:** ThreatIntelPanel (CVE highlights, MITRE technique display). Final panel polish.
- **P4:** Load testing, SSE stability.

### Day 5 — June 17 (Demo + Scope Freeze)
- **All:** Freeze scope. Harden the Node #147 demo scenario end-to-end. Every agent output must be realistic and impressive.
- **P2 + P5:** Write demo script. Time the 3-minute run. Make every step legible to a non-technical judge.
- **P4:** docker-compose so judges run the entire stack in one command.

### Day 6 — June 18 (Pitch Assets)
- **P5:** Record demo video — 3 minutes, follow demo script exactly.
- **P2:** Screen capture of dashboard during demo run.
- **P1 + P5:** Write README (setup in <5 commands), architecture diagram.
- **All:** Write submission copy (short description, long description, tech tags).

### Day 7 — June 19 (Submit)
**Hard deadline: 8:30 PM IST. Submit by 6:00 PM IST.**
Final checklist sweep → submit via lablab.ai Team Dashboard → Submit Project.

---

## 11. Submission Checklist

- [ ] Project name: **ARGUS**
- [ ] Short description (2 sentences)
- [ ] Long description (problem → agents → Band's role → business value → expansions)
- [ ] Technology tags: Band, LangGraph, Gemini, Featherless AI, AI/ML API, FastAPI, React, MITRE ATT&CK, ChromaDB, Python
- [ ] Cover image: dashboard screenshot or designed graphic
- [ ] **Video** (3 min): Node #147 demo scenario, scripted
- [ ] **Slides**: problem (with CVEs) → architecture → demo → expansions (GPU / supply chain / finance) → NativelyAI relevance
- [ ] **Public GitHub repo**: MIT-licensed, clean README, docker-compose
- [ ] Live app URL (or video suffices)
- [ ] Team members listed on lablab.ai
- [ ] Submit with time buffer

---

## 12. Demo Video Script (3 minutes)

| Time | What you say | What the dashboard shows |
|---|---|---|
| 0:00–0:25 | "AI infrastructure is now critical infrastructure. The WEF said so in April 2026. These are the CVEs that prove it." | Slide: WEF quote + CVE table |
| 0:25–0:50 | "ARGUS is a multi-agent SOC that monitors decentralized compute networks. Here are the 5 agents, coordinating through Band." | Agent coordination graph, 5 nodes |
| 0:50–1:15 | "An anomaly fires on Node #147 — output divergence and an unexpected network call matching CVE-2025-30165." | Telemetry feed lights up, CRITICAL badge |
| 1:15–1:45 | "Watch the agents investigate. IRIS triages. PHANTOM matches it to a known campaign." | Agent graph edges lighting up, Band room filling |
| 1:45–2:15 | "ORACLE maps the blast radius — 3 enterprise customers, 847 affected jobs. GUARDIAN builds the containment plan." | Blast radius map, threat intel panel |
| 2:15–2:45 | "GUARDIAN escalates to a human. Every finding is in the Band room — the complete case file." | Approval panel activates, Band thread visible |
| 2:45–3:00 | "Human approves. Node isolated. Audit trail saved. That is ARGUS." | APPROVE clicked, dashboard updates green |

---

## 13. Why ARGUS Wins (Judge's Perspective)

| Judging criterion | Score |
|---|---|
| **Application of Technology** | Band is the coordination fabric for a distributed security problem. 5 agents, 200 nodes, real-time. Remove Band = no product. |
| **Presentation** | Real CVE numbers. Real 2025/2026 incidents. WEF declaration. A cinematic dashboard. No other team will have this level of factual grounding. |
| **Business Value** | Every enterprise running AI on third-party compute faces this unmet need. NativelyAI faces it now. The market grows with every AI deployment. |
| **Originality** | Nobody else will build this. The domain is too new, too layered, too technically demanding for most hackathon teams. |
| **Partner prizes** | PHANTOM + ORACLE on Featherless. IRIS on AI/ML API. Both are core, not cosmetic. |
| **Judge angle** | Andrea Marazzi (NativelyAI) runs NativeCompute — the exact infrastructure ARGUS secures. We pitch his own unsolved problem back to him. |

---

## 14. Key Resources

- Band docs: https://docs.band.ai/welcome
- MITRE ATT&CK: https://attack.mitre.org
- NVD CVE database: https://nvd.nist.gov
- WEF AI infrastructure declaration: https://www.weforum.org/stories/2026/04/ai-infrastructure-critical-infrastructure/
- ReversingLabs Hugging Face report: https://thehackernews.com/2025/11/researchers-find-serious-ai-bugs.html
- Featherless AI: https://featherless.ai
- LangGraph docs: https://langchain-ai.github.io/langgraph/
- Hackathon page: https://lablab.ai/ai-hackathons/band-of-agents-hackathon
