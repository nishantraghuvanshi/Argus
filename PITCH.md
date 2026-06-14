# ARGUS
### Multi-Agent AI Infrastructure Security Operations Center

> *"It's time to start treating AI infrastructure as critical infrastructure."*
> — World Economic Forum, April 2026

---

## The Core Problem: AI Infrastructure Is the New Critical Infrastructure

The World Economic Forum declared in April 2026 that AI infrastructure must be treated as critical infrastructure. The attack surface it describes already exists — and it has no adequate security solution today.

Every major enterprise now runs AI workloads on compute infrastructure they do not fully control — decentralized GPU networks, third-party inference APIs, multi-tenant cloud clusters, federated training pipelines. The attack surface this creates is unlike anything traditional SOC tools were built to handle. And the attacks are already happening:

- **GPU Rowhammer attacks** on cloud multi-tenant GPUs are confirmed working (USENIX Security 2025). An attacker sharing the same physical GPU as a victim can induce bit flips in the victim's model computation — silently corrupting outputs with no visible error.
- **Remote Code Execution in AI inference frameworks** — CVE-2025-60455 (Modular Max), CVE-2025-23254 (CVSS 8.8, NVIDIA TensorRT-LLM), CVE-2025-30165 (CVSS 8.0, vLLM). Real numbered vulnerabilities in the frameworks running production AI at scale.
- **Malware hidden inside AI models on Hugging Face** — confirmed by ReversingLabs in 2025. Attackers embed malicious payloads inside model weights, which execute when the model is loaded for inference.
- **Physical destruction of AI infrastructure** — Iranian drones struck AWS data center facilities in UAE and Bahrain in March 2026, disrupting cloud services across the region.

Consider what NativelyAI's **NativeCompute** already does: dispatches AI workloads across **200+ GPU and CPU providers in 40 countries.** Each provider is a potential point of compromise. A single malicious or breached compute node can:

- **Tamper with model outputs** — returning silently altered inference results with no visible error
- **Exfiltrate model weights** — stealing intellectual property worth months or years of training cost
- **Execute GPU-level Rowhammer attacks** — corrupting co-tenant workloads at the hardware layer
- **Inject malware via model checkpoints** — payloads that execute at inference time, below application visibility
- **Pivot laterally** across co-located workloads of multiple enterprise customers from a single breached node

The critical failure: **none of this looks like an attack on the surface.** A compromised node processes jobs, returns outputs, passes health checks. The anomaly is behavioral — subtle output divergence, unexpected memory access patterns, unusual network calls mid-inference. No existing SOC tool monitors for this because no existing SOC tool was built for it.

**This is the security architecture gap at the center of the decentralized AI economy. It is confirmed, it is current, and it has no solution today.**

---

## What We're Building

**ARGUS** is a multi-agent AI Security Operations Center purpose-built for AI infrastructure — detecting, investigating, and responding to threats inside decentralized compute networks, GPU clusters, model supply chains, and AI inference pipelines.

Five specialized AI agents coordinate through **Band** to monitor, investigate, and contain threats that operate below the visibility of traditional security tools:

| Agent | Role |
|---|---|
| **SENTINEL** | Orchestrator — creates the incident case in Band, routes investigation, escalates to human operators |
| **IRIS** | First responder — monitors compute job telemetry, flags anomalous execution patterns (output divergence, unexpected memory access, unusual network calls), classifies severity |
| **PHANTOM** | Threat intelligence — maps anomalies to known AI infrastructure attack patterns, CVEs in inference frameworks, compromised provider signatures, Hugging Face malware campaigns |
| **ORACLE** | Forensics — traces the full job routing history, identifies every workload that passed through the compromised node, maps the blast radius across enterprise customers |
| **GUARDIAN** | Containment — isolates the suspect node, re-routes affected workloads, proposes remediation — but never disrupts production inference without human approval |

Every handoff, finding, and decision flows through **Band** — creating a live, auditable provenance record for every compute job. For enterprise customers in regulated industries, this is the proof that their AI outputs are untampered — which regulators are beginning to require.

---

## The Core Differentiator

AI compute networks operate on **distributed trust.** When a workload is dispatched to a third-party provider, the platform trusts that provider to execute faithfully. That trust is currently unverified at runtime.

ARGUS breaks that assumption and replaces it with **continuous multi-agent verification.** Because the threat is distributed across hundreds of nodes, the investigation must also be distributed — which is precisely what Band enables.

A single agent cannot monitor a 200-node compute network. Five coordinated agents, each specialized, each sharing structured findings through Band, can — and their coordination produces an audit trail that no single-agent system can generate.

**Remove Band and the agents operate in isolation — exactly the fragmentation problem they were built to solve.**

---

## How ARGUS Uses Band (7 distinct capabilities, all load-bearing)

Band is not a reporting channel in ARGUS. It is the investigation infrastructure. Here is every way Band is used — each one is architecturally necessary:

**1. Agents challenge each other's findings inside Band (deliberation, not relay)**
After PHANTOM attributes an anomaly to CVE-2025-30165, ORACLE can post a challenge through Band: "blast radius inconsistent with that CVE pattern — re-examine." PHANTOM responds with updated evidence. SENTINEL moderates. The investigation reaches a better answer than either agent could alone. Band is where the truth gets negotiated.

**2. Tiered authorization (T0 / T1 / T2 — borrowed from zero-trust principles)**
Not every action needs a human. ARGUS classifies every containment action into a stakes tier:
- **T0 — Auto-execute:** re-routing a single inactive job to a clean node. GUARDIAN executes immediately, Band logs it.
- **T1 — Panel consensus:** isolating a node with some active traffic. IRIS, PHANTOM, ORACLE each post a structured vote through Band (EXECUTE / HOLD + reasoning). SENTINEL tallies via Band; executes if unanimous; escalates to human if split.
- **T2 — Human gate:** notifying enterprise customers, triggering regulatory disclosure, quarantining model weights. No action without a human reading the full Band thread and approving.

Humans see only T2. Band governs everything below.

**3. Machine-readable verdict objects through Band**
GUARDIAN does not post prose. It posts structured JSON into the Band room — action type, risk tier, affected nodes, rollback procedure — that SENTINEL parses and executes programmatically. When the human modifies a plan (approves action 1, rejects action 3), a machine-readable response comes back through Band. SENTINEL executes precisely. Band is a structured command channel, not a chat log.

**4. Dynamic sub-agent spawning through Band**
When ORACLE identifies that a compromised node has lateral reach to 12 adjacent nodes, SENTINEL uses Band's agent recruitment capability to dynamically spawn lightweight monitoring sub-agents — one per at-risk adjacent node — each reporting back to the same incident room. The investigation scales to the size of the threat in real time, through Band.

**5. Adversarial SKEPTIC agent (panel independence)**
After PHANTOM makes an attribution, SENTINEL recruits a **SKEPTIC** sub-agent through Band specifically tasked to disprove it. SKEPTIC posts its counter-evidence into the same Band room. Only if PHANTOM's attribution survives SKEPTIC's challenge is it confirmed. This prevents false positive containment of legitimate providers — and makes the verdict credible to enterprise customers.

**6. Cross-investigation provider reputation ledger**
PHANTOM maintains a persistent structured reputation score for each compute provider in Band's shared memory — updated after every investigation. When a new anomaly fires on Node #312 next week, PHANTOM already knows Node #312's reputation from three prior incidents. Band holds the institutional memory across investigations, not just within them.

**7. Compliance artifact auto-generation**
When SENTINEL closes an incident room, it exports the full Band thread — every agent's timestamped finding, every vote, every human approval signature — as a structured provenance certificate (JSON + rendered PDF). This becomes the compliance record for enterprise customers operating under DORA, SOX, or HIPAA. It is generated automatically from the Band room. No manual reconstruction. No gaps.

---

## The Demo Scenario

**A compromised inference node in a decentralized GPU network — based on real 2025 CVEs.**

```
Anomaly detected — Provider Node #147 (Eastern Europe cluster)
Job: enterprise-inference-batch-4821
Flags:
  - Output divergence: 3.2σ from baseline on identical inputs
  - Unexpected outbound network call mid-inference (CVE-2025-30165 pattern)
  - Memory access 340MB outside expected model footprint
  - Provider signature matches previously flagged node in ReversingLabs campaign
```

Judges watch a live dashboard as:
- **IRIS** flags the anomaly and opens an incident room in **Band**
- **PHANTOM** cross-references against known CVEs and the Hugging Face malware campaign — match confirmed
- **ORACLE** traces every workload routed through Node #147 in 72 hours — 3 enterprise customers affected, outputs potentially tampered
- **GUARDIAN** proposes: isolate Node #147, re-route active jobs, preserve forensic image, notify affected customers
- Human operator reviews the complete Band thread — every agent's timestamped finding — and hits **APPROVE**
- Node isolated. Customers notified. Full provenance audit trail saved in Band.

**This demo shows a security incident inside the AI infrastructure layer itself — something no other team will demonstrate.**

---

## Supplementary: Data Center & GPU Security

The decentralized compute threat connects directly to the physical and logical security of GPU infrastructure. GPU farms are now among the highest-value compute assets on the planet — a single H100 rack is worth $2–3M — and the attacks are confirmed:

| Threat | Real evidence | ARGUS response |
|---|---|---|
| **GPU Rowhammer** | Confirmed working at USENIX Security 2025 — bit flips in co-tenant GPU workloads | IRIS detects output divergence patterns consistent with bit-flip corruption |
| **Inference framework RCE** | CVE-2025-23254 (NVIDIA, CVSS 8.8), CVE-2025-30165 (vLLM, CVSS 8.0) | PHANTOM maps anomaly signatures to known CVE patterns |
| **Cryptojacking** | GPU RCE for crypto mining documented (arXiv 2025) | IRIS detects GPU utilization anomalies against expected job profile |
| **Model weight exfiltration** | ReversingLabs: malware in Hugging Face models (2025) | ORACLE traces model lineage; GUARDIAN triggers checkpoint quarantine |
| **Physical infrastructure attack** | Iranian drone strikes on AWS UAE/Bahrain (March 2026) | SENTINEL integrates physical access alerts; coordinates IT + physical response via Band |

Data center security and AI infrastructure security are the same problem viewed at different layers. ARGUS treats them as a unified attack surface.

---

## Expansion 1: Software Supply Chain

**The numbers:** Supply chain attacks cost **$60 billion in 2025**, projected to reach **$138 billion by 2031**. 30% of all breaches now involve a third-party — doubled in two years. Average detection time: **267 days.**

For AI specifically: a backdoored pre-trained model checkpoint or a compromised ML library can silently corrupt every downstream application built on it — at scale, with no trace in traditional security logs. This is the Hugging Face malware problem at enterprise scale.

**ARGUS for supply chain:**
- PHANTOM maps compromised components to known supply chain campaigns and CVEs
- ORACLE traces the full dependency and model lineage blast radius
- GUARDIAN coordinates simultaneous patching across affected systems, with human approval gating each batch
- Band coordinates security, DevOps, and external vendor teams in one auditable thread — the only architecture that can handle the cross-team coordination at this scale

---

## Expansion 2: Financial Services

**The numbers:** Financial services suffer the **highest average breach cost — $5.9M per incident.** As banks deploy AI for fraud detection and algorithmic trading, a tampered inference result in a fraud model could allow millions in fraudulent transactions to pass undetected — connecting AI infrastructure security directly to financial crime.

**ARGUS for finance:**
- ORACLE correlates AI model behavioral anomalies with downstream transaction irregularities — connecting infrastructure-layer threats to business-layer impact
- GUARDIAN auto-includes regulatory notification timelines (SEC: 4 business days; DORA: 72 hours)
- The Band room thread becomes the **SOX/PCI-DSS/DORA compliance record** — automatically, with no reconstruction
- Every agent handoff is timestamped and signed — the chain of custody regulators require

---

## Why This Wins

| Criterion | How we score |
|---|---|
| **Application of Technology** | Band coordinates 5 agents monitoring a distributed 200-node network in real time. A single agent cannot do this. Remove Band and the product cannot exist. |
| **Presentation** | The demo shows a security incident *inside AI infrastructure* with real CVE numbers. The dashboard makes the multi-agent coordination visible and cinematic. No judge has seen this before. |
| **Business Value** | Every enterprise running AI on third-party compute faces this problem. The WEF declared it critical infrastructure in April 2026. No solution exists today. ARGUS is that solution. |
| **Originality** | No other hackathon team will build an AI infrastructure SOC. The problem is too new, too technically layered, and requires connecting too many domains simultaneously. |
| **Partner prizes** | PHANTOM and ORACLE on **Featherless AI** open models. IRIS on **AI/ML API**. Both core to the workflow, not decorative. |
| **Judge relevance** | Andrea Marazzi (NativelyAI, judge) runs NativeCompute — 200+ providers, 40 countries — the exact infrastructure ARGUS secures. We are presenting the solution to his platform's unsolved security problem. No other team will do this. |

---

## The Stack

`Python` · `LangGraph` · `Band SDK` · `Gemini / Featherless AI / AI/ML API` · `FastAPI` · `React` · `MITRE ATT&CK` · `ChromaDB`

---

*Track 3 — Regulated & High-Stakes Workflows | Band of Agents Hackathon 2026*
