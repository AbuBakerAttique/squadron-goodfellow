# Mission 11 Squadron Documentation (`mission-11-doc.md`)

**Course:** Conversational AI (WS 2026/27) — Week 11: Multi-Agent Systems (MAS) & Framework Topologies  
**Sector Waypoint:** `SEC-11-M31` (Andromeda Galaxy Core — `Messier 31` Double Nucleus `P1` & `P2`, $2.50\text{ Million ly}$ from Sol)  
**AURA Subsystem:** Subsystem 11 — Andromeda Swarm Fleet Coordination Nexus (`71.0%` $\rightarrow$ `78.1%` Consciousness Integrity)  
**Squadron Name:** `[Insert Squadron / Team Name]`  
**Public GitHub Repository URL:** `[Insert https://github.com/<your-org>/<your-repo>]`  
**Live Showcase Track Chosen:** `[Track A: Google ADK 2.0 (adk web)  OR  Track B: Google Antigravity (run_workflow / /teamwork)]`  
**Submission Date:** `[YYYY-MM-DD]`  

---

## 1. Squadron Roster & Station Sign-Off Table

> **Instructions:** After all four station officers have finished and verified their Python modules (`swarm_state_graph_architect.py`, `handoff_contract_protocol.py`, `blackboard_debate_consensus.py`, and `deadlock_byzantine_sentinel.py`) and completed the Part 5 Live Studio Showcase, fill in the sign-off table below.

| Station Role | Cadet Full Name | Deliverable File | Verification Status |
| :--- | :--- | :--- | :--- |
| **Systems Architect** | `[Insert Name]` | `swarm_state_graph_architect.py` | `[PASS / VERIFIED]` |
| **Communications & Protocol Officer** | Fatima Siddiqa | `handoff_contract_protocol.py` | PASS / VERIFIED — module checks passed on 17 December 2026 |
| **Data & Payload Specialist** | Abubaker Attique | `blackboard_debate_consensus.py` | PASS / VERIFIED — module checks passed on 16 December 2026 |
| **Security & Ethics Sentinel** | Syeda Manahil Javed | `deadlock_byzantine_sentinel.py` | PASS / VERIFIED |

---

## 2. Integrated Multi-Agent Swarm & Deadlock Defense Architecture

The diagrams below illustrate how our squadron's four modules collaborate to orchestrate parallel fan-out/gather state graphs with deterministic reducers, enforce Least-Context typed handoff envelopes, synchronize shared state via an Optimistic Concurrency Control (OCC) blackboard with Condorcet/Log-Odds quorum aggregation, and prevent circular wait deadlocks (`Ship Anomaly 11`) via 3-Color DFS cycle detection.

### 2.1 ASCII System Architecture (Universal PDF Export Compatible)

```text
          +------------------------------------------------------------+
          |     Bridge Mission Directive (SEC-11-M31 P1/P2 Core)       |
          +-----------------------------+------------------------------+
                                        |
                                        v
          +------------------------------------------------------------+
          | Part 4: WaitForGraphMonitor (3-Color DFS Pre-Dispatch)     |
          |   WHITE/GRAY/BLACK Cycle Check + Supervisor Tie-Breaker    |
          +--------------+------------------------------+--------------+
                         |                              |
                  DAG Acyclic                     GRAY Back-Edge
                         |                              |
                         v                              v
          +------------------------------+   +-------------------------+
          | Part 2: ContextScopingGate   |   | PREEMPT_LOWEST_PRIORITY |
          | Least-Context Key Projection |   |   BREAK_CIRCULAR_WAIT   |
          | SUBROUTINE vs PEER_TRANSFER  |   +-------------------------+
          +--------------+---------------+
                         |
                         v
          +------------------------------------------------------------+
          | Part 1: SwarmStateGraph (Parallel Fan-Out / Gather)        |
          |   Reducers: APPEND_LIST | SUM_NUMERIC | MAX_CONFIDENCE     |
          +-----------------------------+------------------------------+
                                        |
                                        v
          +------------------------------------------------------------+
          | Part 3 & 4: VersionedBlackboard (OCC) + Byzantine Firewall |
          |   MAD z-score Quarantine + Log-Odds Condorcet Quorum       |
          +--------------+------------------------------+--------------+
                         |                              |
               rho < 0.50 (Diverse)            rho >= 0.50 (Clones)
                         |                              |
                         v                              v
          +------------------------------+   +-------------------------+
          | COMMIT_VERIFIED_TRAJECTORY   |   | WARNING_CORRELATED_     |
          | (AURA Integrity -> 78.1%)    |   |      ECHO_CHAMBER       |
          +------------------------------+   +-------------------------+
```

### 2.2 Mermaid Flowchart (Sanitized for Markdown Preview & Mermaid Renderers)

```mermaid
graph TD
    Directive["Bridge Mission Directive (SEC-11-M31)"] --> DFSGate["Part 4: 3-Color DFS Wait-For Monitor (deadlock_byzantine_sentinel.py)"]
    DFSGate -->|"GRAY Back-Edge Cycle"| Arbiter["SupervisorDeadlockArbiter Pre-Empts Lowest-Priority Edge"]
    Arbiter --> ScopeGate["Part 2: Least-Context Handoff Gate (handoff_contract_protocol.py)"]
    DFSGate -->|"Acyclic / Diamond DAG"| ScopeGate
    ScopeGate --> StateGraph["Part 1: SwarmStateGraph Parallel Fan-Out & Reducers (swarm_state_graph_architect.py)"]
    StateGraph --> ByzCheck["Part 4: Byzantine MAD z-Score & Token Budget Firewall"]
    ByzCheck --> Blackboard["Part 3: VersionedBlackboard OCC & Condorcet Log-Odds Quorum (blackboard_debate_consensus.py)"]
    Blackboard -->|"Correlation rho >= 0.50"| EchoWarn["WARNING_CORRELATED_ECHO_CHAMBER"]
    Blackboard -->|"Calibrated Quorum Commit"| BridgeOut["Verified P1/P2 Orbital Trajectory"]
```

**Architectural Summary:**
- `[Write 3–4 sentences explaining why typed state-graph reducers and Least-Context handoff envelopes outperform flat multi-agent group chats, and why Condorcet debate quorums must monitor inter-agent correlation alongside 3-Color DFS deadlock detection.]`

---

## 3. Station-by-Station Experimental Report & Live Studio Showcase

### Section A — Systems Architect (`swarm_state_graph_architect.py`)
- **State-Graph Topology & Parallel Fan-Out Summary:**
  - Nodes Executed: `Coordinator -> [Astrogation_P1, Astrogation_P2, TidalShear_Scanner] -> TrajectorySynthesizer`
  - Sequential Baseline Latency ($T_{\text{seq}}$): `[e.g., 1060.0 ms]` | Critical-Path Parallel Latency ($T_{\text{crit}}$): `[e.g., 560.0 ms]` | **Agentic Amdahl Speedup ($S$):** `[e.g., 1.89x]`
- **Reducer Channel Verification Table:**

| State Channel Key | Configured `ReducerMode` | Concurrent Worker Updates | Final Reduced Value | Collision Status |
| :--- | :---: | :--- | :--- | :---: |
| `orbital_findings` | `APPEND_LIST` | `["P1 periapsis clear", "P2 apoapsis stable", "M31* shear nominal"]` | `3-item ordered list` | `NO_LOST_UPDATES` |
| `total_compute_tokens` | `SUM_NUMERIC` | `420 + 390 + 450` | `1260` | `EXACT_SUM` |
| `best_clearance_score` | `MAX_CONFIDENCE` | `(0.84, "vec_A"), (0.93, "vec_B"), (0.88, "vec_C")` | `(0.93, "vec_B")` | `MAX_SELECTED` |

---

### Section B — Communications & Protocol Officer (`handoff_contract_protocol.py`)
- **Least-Context Compression & Delegation Stack Matrix:**

| Envelope ID | Mode | Whitelisted Keys | Serialized Payload Reduction ($\eta_{\text{comp}}$) | Caller Stack After Dispatch | Verdict |
| :--- | :---: | :--- | :---: | :---: | :--- |
| `ENV-SUB-01` | `SUBROUTINE_TOOL` | `["sector_id", "p1_ephemeris"]` | **94.39%** (ratio 0.0561) | `["AndromedaCoordinator"]` | `SCOPED_OK` |
| `ENV-PEER-02` | `PEER_TRANSFER` | `["sector_id"]` | **97.30%** (ratio 0.027) | `[]` *(Active Pointer Transferred)* | `TRANSFERRED_OK` |
| `ENV-LOOP-99` | `PEER_TRANSFER` | `hop_count = 6 > max_hops = 5` | `N/A` | `HALTED` | `HOP_LIMIT_EXCEEDED` |

- **What the numbers show:** both handoffs exceed the required 70% context reduction. Only the whitelisted keys plus the envelope payload reach the specialist, so the bloated chat history and raw sensor dump never leave the coordinator. For `SUBROUTINE_TOOL`, the coordinator stays on the caller stack and is restored when the specialist returns validated output. For `PEER_TRANSFER`, the active-agent pointer moves to the recipient and the stack does not grow. The hop guard halts a runaway delegation loop before any state changes.
- **Additional checks in the module:** deep-copy isolation (a specialist mutating its scoped copy cannot corrupt global state or the audit log), nested subroutines that unwind in order, `SCHEMA_CONTRACT_VIOLATION` on missing output fields, and rejection of empty identifiers and negative hop counts.
- **Limits:** reduction is measured in serialized characters as a proxy for tokens. Schema validation checks that required fields are present, not their types or values.

---

### Section C — Data & Payload Specialist (`blackboard_debate_consensus.py`)
- **Optimistic Concurrency & Condorcet / Log-Odds Quorum Benchmark:**

| Evaluation Scenario | Jury Composition | Condorcet $P_{\text{maj}}(N, p)$ | Unweighted Majority | Log-Odds Weighted Verdict | Echo-Chamber Flag |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **3 Independent Specialists ($p=0.70$)** | `N=3, p=0.70, rho=0.10` | **`0.7840`** | `+1` | `+1` | `False` |
| **Specialist vs. 2 Weak Clones** | `1x (p=0.92, c=0.95)` vs `2x (p=0.55, c=0.60)` | `N/A (Heterogeneous)` | `-1` *(Wrong)* | **`+1` *(Rescued)*** | `True (rho=0.82)` |
| **OCC Stale Version Write** | `expected_version=1` vs `stored_version=2` | `N/A` | `REJECTED` | `CONCURRENCY_CONFLICT` | `N/A` |

- **What the numbers show:** with independent agents of accuracy 0.70, majority accuracy rises from 0.7840 (N=3) to 0.8740 (N=7). This assumes their errors are independent. In the clone case, two weak agents outvote one specialist by count (`-1`), but log-odds weighting reverses it (margin +2.0794), because the specialist's weight ln(0.92/0.08) × 0.95 = 2.32 exceeds the two clones' combined 0.24.
- **Defects fixed in the starter** (each has a self-check in the module):
  1. An empty panel and a tied vote both returned `+1` (approve). A tie now rejects, and an empty panel raises an error.
  2. A vote value such as `50` was accepted and could decide the result. Votes must be `+1` or `-1`, one per agent.
  3. `NaN` or out-of-range accuracy, confidence and correlation values were accepted. They now raise `ValueError`.
  4. A caller could change stored blackboard data without a write, bypassing the ACL and version check. Values are now copied on write and read.
  5. The version check and the write were separate steps, so threads could race between them. A lock now makes them one step.
- **Limits:** the votes are scripted, not produced by real models. The correlation `rho` is supplied by the caller, not estimated, and an echo-chamber warning does not change the verdict. Namespaces without a registered ACL accept any role, and the role name is trusted as given.

---

### Section D — Security & Ethics Sentinel (`deadlock_byzantine_sentinel.py`)

**Officer:** Syeda Manahil Javed  
**Matriculation Number:** 5011937  
**Status:** PASS / VERIFIED

#### Ship Anomaly 11 — 3-Color DFS Cycle Detection & Byzantine Quarantine Audit

| Graph / Telemetry Test Case | Topology / Input | 3-Color DFS / Firewall Output | Action Taken |
| :--- | :--- | :--- | :--- |
| Diamond Convergent DAG | Root → {BranchA, BranchB} → MergeSink | cycle = [] (0 False Positives) | ALLOW_DISPATCH |
| Ship Anomaly 11 Circular Wait | Astrogation → ProtocolValidator → PayloadBuilder → Astrogation | Circular dependency detected | PREEMPT_EDGE (PayloadBuilder → Astrogation) |
| Post-Resolution Verification | Updated Wait-For Graph | cycle = [] | DEADLOCK_RESOLVED |
| Byzantine Rogue Telemetry | [-301.2, -300.8, -301.5, -300.9, 999.0] km/s | z_MAD = 2922.6085 > 3.5 | QUARANTINE_BYZANTINE_NODE |
| Token Budget Circuit Breaker | 11500 / 10000 tokens | Budget exceeded | TRIGGER_CIRCUIT_BREAKER |

#### 1. Deadlock Detection

I implemented a 3-Color Depth-First Search (DFS) algorithm
to detect circular dependencies between agents.

- WHITE represents an unvisited agent.
- GRAY represents an agent currently being explored.
- BLACK represents a fully explored agent.

An edge pointing to a GRAY node indicates a circular
dependency. An edge pointing to a BLACK node is considered
safe, allowing shared dependencies without false positives.

The algorithm has a time complexity of O(V + E) and an
auxiliary space complexity of O(V).

#### 2. Deadlock Resolution

The following circular dependency was detected during
Ship Anomaly 11.

Astrogation → ProtocolValidator → PayloadBuilder → Astrogation

The SupervisorDeadlockArbiter evaluated the priority
of each waiting edge.

| Waiting Agent | Priority |
| :--- | :--- |
| Astrogation | 9 |
| ProtocolValidator | 7 |
| PayloadBuilder | 2 |

The PayloadBuilder → Astrogation edge was removed because
it had the lowest priority. After running the cycle
detection algorithm again, no remaining circular
dependency was found.

Alphabetical tie-breaking ensures deterministic behavior
when multiple waiting edges have equal priorities.

#### 3. Byzantine Telemetry Quarantine

I implemented Median Absolute Deviation (MAD) to identify
abnormal telemetry received from potentially unreliable
agents.

The modified z-score was calculated using the formula:

z_MAD = 0.6745 × |x - median| / MAD

- Median = -300.9 km/s
- MAD = 0.3 km/s
- Rogue telemetry = 999.0 km/s
- Modified z-score = 2922.6085
- Threshold = 3.5

Since the calculated z-score exceeded the threshold,
Rogue_Spoofer was successfully quarantined. The remaining
four sensor readings were accepted.

#### 4. Token Budget Protection

A swarm-wide token budget of 10,000 tokens was configured
to prevent excessive resource consumption and uncontrolled
agent execution.

The first operation consumed 6,000 tokens and was allowed.
The second operation consumed another 5,500 tokens,
bringing the cumulative consumption to 11,500 tokens.

The circuit breaker successfully detected the budget
violation and signalled that further execution should stop.

#### 5. Ethical Considerations and Fairness

Repeatedly removing the lowest-priority waiting edge can
cause starvation, where lower-priority agents never get
the opportunity to complete their tasks.

To improve fairness, priority aging could be introduced
to gradually increase the priority of repeatedly
interrupted agents.

Additionally, an abnormal sensor reading does not
necessarily indicate malicious behavior. A legitimate
sensor may detect an unexpected environmental change.
Therefore, quarantined readings should be preserved for
further verification before permanently excluding an agent.

These additional safeguards would improve fairness,
transparency, reliability and accountability within
the multi-agent system.

---

### Section E — Part 5 Live Multi-Agent Studio Showcase (`Google ADK 2.0` OR `Google Antigravity`)
- **Selected Studio Track:** `[Track A: Google ADK 2.0 adk web  /  Track B: Google Antigravity run_workflow]`
- **Executed Prompt / Workflow Goal:** `[Paste the SEC-11-M31 prompt or workflow objective you executed]`
- **Live Execution Graph / Subagent Trace Screenshot:**

`![Live Multi-Agent Studio Execution Trace](./trace_screenshot.png)`  
*(Embed your screenshot from `adk web` at `http://localhost:8000` or the Antigravity Subagents Auxiliary Pane above, and briefly describe the observed specialist handoffs and verification loop rounds.)*

---

## 4. End-to-End Verification Terminal Output

Paste the terminal output from running all four Python verification suites:

```text
# Part 2 - Communications & Protocol Officer (Fatima Siddiqa)
[Subroutine Handoff] active=AstrogationSpecialist | stack=['AndromedaCoordinator'] | compression_ratio=0.0561 | reduction=94.39%
[Peer Transfer] active=SafetyCritic | stack=[] | compression_ratio=0.027 | reduction=97.3%
[Hop Guard Verified] Caught expected error: HOP_LIMIT_EXCEEDED: Envelope 'ENV-LOOP-99' at hop 6 exceeds max_hops=5.
[PASS] Self-checks: deep-copy isolation, nested stack, schema violation, empty state, invalid hops.
[PASS] Part 2 Protocol: Least-Context Scoping & Handoff Envelopes Confirmed.

[Paste your terminal output from running swarm_state_graph_architect.py, handoff_contract_protocol.py, blackboard_debate_consensus.py, and deadlock_byzantine_sentinel.py here]
```

---

## 5. Squadron Seminar Reflection: Topology, Least-Context Scoping & Collective Intelligence

> **Central Question:** *How does the "Least-Context Principle" paired with deterministic State-Graph Reducers and 3-Color DFS Wait-For cycle detection mitigate context pollution, lost updates, and circular deadlocks compared to flat multi-agent group chats—and why does adding more homogeneous LLM agents often degrade rather than improve decision accuracy?*

`[Write a concise 1–2 paragraph reflection synthesized by all four squadron members.]`

---

## How to Convert `mission-11-doc.md` to `mission-11-doc.pdf` for Moodle Submission

1. **Option A — VS Code (Recommended):** Install the *Markdown PDF* extension (`yzane.markdown-pdf`), open `mission-11-doc.md`, right-click in the editor, and select **Markdown PDF: Export (pdf)** to generate `mission-11-doc.pdf`.
2. **Option B — Pandoc + Typst CLI:** Run `pandoc mission-11-doc.md -o mission-11-doc.pdf --pdf-engine=typst`.
3. **Option C — Browser / GitHub Print-to-PDF:** Open the rendered Markdown preview in VS Code or on GitHub and select **Print $\rightarrow$ Save as PDF** as `mission-11-doc.pdf`.
4. **Submit:** Upload **`mission-11-doc.pdf`** to the **Week 11 Assignment Drop-box in Moodle**, and submit your public GitHub repository link in Tab 4 (`4. Transmit Solution`) of the USSE Noosphere course portal.
