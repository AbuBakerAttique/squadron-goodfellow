# Mission 11 Squadron Documentation (`mission-11-doc.md`)

**Course:** Conversational AI (WS 2026/27) — Week 11: Multi-Agent Systems (MAS) & Framework Topologies  
**Sector Waypoint:** `SEC-11-M31` (Andromeda Galaxy Core — `Messier 31` Double Nucleus `P1` & `P2`, $2.50\text{ Million ly}$ from Sol)  
**AURA Subsystem:** Subsystem 11 — Andromeda Swarm Fleet Coordination Nexus (`71.0%` $\rightarrow$ `78.1%` Consciousness Integrity)  
**Squadron Name:** Squadron Goodfellow  
**Public GitHub Repository URL:** https://github.com/AbuBakerAttique/squadron-goodfellow  
**Live Showcase Track Chosen:** Track A: Google ADK (`adk web`, ADK 2.17.1)  
**Submission Date:** 2026-12-20  

---

## 1. Squadron Roster & Station Sign-Off Table

> **Instructions:** After all four station officers have finished and verified their Python modules (`swarm_state_graph_architect.py`, `handoff_contract_protocol.py`, `blackboard_debate_consensus.py`, and `deadlock_byzantine_sentinel.py`) and completed the Part 5 Live Studio Showcase, fill in the sign-off table below.

| Station Role | Cadet Full Name | Deliverable File | Verification Status |
| :--- | :--- | :--- | :--- |
| **Systems Architect** | Abdul Jalil Memon | `swarm_state_graph_architect.py` | PASS / VERIFIED — module checks passed on 18 December 2026 |
| **Communications & Protocol Officer** | Fatima Siddiqa | `handoff_contract_protocol.py` | PASS / VERIFIED — module checks passed on 17 December 2026 |
| **Data & Payload Specialist** | Abubaker Attique | `blackboard_debate_consensus.py` | PASS / VERIFIED — module checks passed on 16 December 2026 |
| **Security & Ethics Sentinel** | Syeda Manahil Javed | `deadlock_byzantine_sentinel.py` | PASS / VERIFIED — module checks passed on 16 December 2026 |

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
- In a flat group chat every agent reads the whole transcript and writes into one shared message list, so input tokens grow as O(K²L) over K steps and two agents that write the same fact at the same time can overwrite each other. Our state graph gives each shared key a declared reducer: parallel workers append, sum or compete on confidence, and a key with no aggregating reducer that two workers write at once is rejected (`CONCURRENT_OVERWRITE_CONFLICT`). The handoff envelopes in Part 2 then pass a specialist only the whitelisted keys, so noise and injected text in the rest of the state never reach it. These two controls cover state and context, but not correctness of the votes or liveness: a quorum of clones with correlated errors (ρ ≥ 0.50) can agree on a wrong answer, and agents that wait on each other in a circle never finish. For that reason, Part 3 flags correlated panels and Part 4 checks the wait-for graph for cycles before any blocking handoff.

---

## 3. Station-by-Station Experimental Report & Live Studio Showcase

### Section A — Systems Architect (`swarm_state_graph_architect.py`)
- **State-Graph Topology & Parallel Fan-Out Summary:**
  - Nodes Executed: `Coordinator -> [Astrogation_P1, Astrogation_P2, TidalShear_Scanner] -> TrajectorySynthesizer` (5 steps, 1,960 tokens)
  - Sequential Baseline Latency ($T_{\text{seq}}$): **1060.0 ms** (120 + 260 + 300 + 240 + 140) | Critical-Path Parallel Latency ($T_{\text{crit}}$): **560.0 ms** (120 + max(260, 300, 240) + 140) | **Agentic Amdahl Speedup ($S$):** **1.8929x**
- **Reducer Channel Verification Table:**

| State Channel Key | Configured `ReducerMode` | Concurrent Worker Updates | Final Reduced Value | Collision Status |
| :--- | :---: | :--- | :--- | :---: |
| `orbital_findings` | `APPEND_LIST` | one finding each from P1, P2 and the M31* tidal-shear scanner | 3-item list in declared worker order | `NO_LOST_UPDATES` |
| `compute_units` | `SUM_NUMERIC` | `420 + 390 + 450` | `1260` | `EXACT_SUM` |
| `best_vector` | `MAX_CONFIDENCE` | `(0.84, "VEC-P1-OUTER"), (0.93, "VEC-P2-INCLINED-38DEG"), (0.88, "VEC-M31-POLAR")` | `(0.93, "VEC-P2-INCLINED-38DEG")` | `MAX_SELECTED` |
| `route` *(self-check)* | `OVERWRITE` | `"VEC-A"` and `"VEC-B"` from two workers | run rejected | `CONCURRENT_OVERWRITE_CONFLICT` |

- **Real concurrency benchmark:** with `concurrent=True` the three workers run on threads and each handler sleeps for its latency. One run measured 1061.9 ms sequentially and 565.6 ms with threads (real speedup 1.877x against the modelled 1.8929x). The final state was identical in all four runs, including a run where the workers finished in a different order, because deltas are merged in declared worker order after the barrier. Wall-clock times vary slightly between runs.
- **Orchestration overhead $\tau_{\text{sync}}$ (lecture 11.1):** charging a per-fan-out overhead to the critical path lowers $S$ from 1.8929 (0 ms) to 1.3947 (200 ms), to 1.0 at 500 ms, and to 0.9138 at 600 ms, where the swarm is slower than one agent. The closed form $S(N) = T_{\text{seq}} / ((1-p)T_{\text{seq}} + pT_{\text{seq}}/N + \tau_{\text{sync}})$ with $T_{\text{seq}} = 1000$ ms and $N = 4$ gives 3.08 at $p = 0.9$, $\tau = 0$, but already drops below 1 at $p = 0.6$, $\tau = 500$ ms (0.95) and at $p = 0.3$, $\tau = 250$ ms (0.98). Fan-out pays off only when most of the work is independent and handoffs are small.
- **Topology cost:** a full mesh of N agents needs N(N−1)/2 channels (45 for N = 10, 1,225 for N = 50); a star or tree needs N−1 (9 and 49).
- **Defects fixed in the starter** (each has a self-check in the module):
  1. Two parallel workers writing the same `OVERWRITE` key silently lost one update. The fan-out now raises `CONCURRENT_OVERWRITE_CONFLICT`, as LangGraph does for a last-value channel written twice in one step.
  2. Handlers got a shallow copy of the state, so a worker could append to a shared list in place and bypass the reducer. Handlers now get a deep copy.
  3. A `NaN` confidence won `MAX_CONFIDENCE` permanently, and `SUM_NUMERIC` counted `True` as 1 and crashed on strings. Both now reject such values.
  4. An unknown route target, a handler returning a non-dict, or a negative latency caused a raw `KeyError`/`AttributeError` or a wrong speedup. The graph is now validated before a run and these cases raise `ValueError` naming the node.
- **Limits:** latencies are simulated and no LLM is called. Fan-out is one level deep (a worker with its own outgoing edges is rejected), and `MAX_CONFIDENCE` ties keep the earlier worker's value.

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
- **Selected Studio Track:** Track A: Google ADK `adk web` (ADK 2.17.1), agent package `andromeda_crew/`, run locally at `http://localhost:8000`.
- **Executed Prompt / Workflow Goal:** *"Compute and safety-audit a relativistic clearance trajectory between Andromeda nuclei P1 and P2 around M31\*"*
- **Model note:** the first attempt with the starter's `gemini-flash-latest` failed with `503 UNAVAILABLE` (Gemini under high demand). For the recorded run all three agents were switched temporarily to `gemini-flash-lite-latest`; the committed `agent.py` keeps the starter model.
- **Live Execution Graph / Subagent Trace Screenshot:**

![Live Multi-Agent Studio Execution Trace](./trace_screenshot.png)

![Coordinator final directive](./trace_screenshot_2.png)

- **Observed handoffs:** the run produced 6 events. `AndromedaNexusCoordinator` received the prompt (#1), called `AstrogationSpecialist` as a tool (#2) and got its trajectory draft back (#3), then called `SafetyCritic` to audit that draft (#4) and got its verdict back (#5). The coordinator then wrote the consolidated answer (#6). This is the `SUBROUTINE_TOOL` pattern from Part 2: control returned to the coordinator after each specialist, rather than being transferred.
- **Verification loop:** there was one round. The critic returned **REJECTED (HOLD FOR RE-VECTOR)**, citing tidal shear near the 1.4 × 10⁸ M☉ central mass and a risk of circular delegation lock, so the coordinator withheld bridge clearance and directed the astrogation specialist to recalculate with a larger apastron margin. The re-vector round was not run automatically; a follow-up prompt would trigger it.
- **Limits:** the trajectory figures are produced by the LLM and are not checked against our Python modules. The model's LaTeX was not rendered by the web UI.

---

## 4. End-to-End Verification Terminal Output

Paste the terminal output from running all four Python verification suites:

```text
# Part 1 - Systems Architect (Abdul Jalil Memon)
[StateGraph Execution] steps=5 | tokens=1960 | T_seq=1060.0ms | T_crit=560.0ms | Amdahl Speedup=1.8929x
[Reducer Channels] findings=3 | compute_units=1260 | best_vector=(0.93, 'VEC-P2-INCLINED-38DEG')
[PASS] Architect: State Graph & Reducer Channels Confirmed.
[PASS] Self-checks: overwrite conflict, deep-copy isolation, reducer input validation, wiring errors, loop bounds, closed-form Amdahl.
[PASS] Part 1 Architect: State-Graph, Parallel Reducers & Amdahl Speedup Confirmed.

# Part 2 - Communications & Protocol Officer (Fatima Siddiqa)
[Subroutine Handoff] active=AstrogationSpecialist | stack=['AndromedaCoordinator'] | compression_ratio=0.0561 | reduction=94.39%
[Peer Transfer] active=SafetyCritic | stack=[] | compression_ratio=0.027 | reduction=97.3%
[Hop Guard Verified] Caught expected error: HOP_LIMIT_EXCEEDED: Envelope 'ENV-LOOP-99' at hop 6 exceeds max_hops=5.
[PASS] Self-checks: deep-copy isolation, nested stack, schema violation, empty state, invalid hops.
[PASS] Part 2 Protocol: Least-Context Scoping & Handoff Envelopes Confirmed.

# Part 3 - Data & Payload Specialist (Abubaker Attique)
[OCC Race Caught] CONCURRENCY_CONFLICT on 'nav/p1_vector': expected v0, found v1.
[Condorcet Jury] P_maj(N=3, p=0.70)=0.7840 | P_maj(N=7, p=0.70)=0.8740
[Quorum Decision] unweighted=-1 | log_odds_weighted=1 (margin=2.0794) | echo_warning=True | flips=1
[PASS] Self-checks: ACL, stale write, copy isolation, 32-thread race, tie, invalid input.
[PASS] Part 3 Data: Versioned Blackboard & Condorcet Debate Consensus Confirmed.

# Part 4 - Security & Ethics Sentinel (Syeda Manahil Javed)
[PASS] Diamond DAG: No false positives detected.
[Detected Cycle] ['Astrogation', 'ProtocolValidator', 'PayloadBuilder', 'Astrogation']
[Preempted Edge] PayloadBuilder -> Astrogation
[Remaining Cycle] []
[PASS] Ship Anomaly 11 successfully resolved.
[Trusted Agents] ['Probe_Alpha', 'Probe_Beta', 'Probe_Gamma', 'Probe_Delta']
[Quarantined Agents] ['Rogue_Spoofer']
[PASS] Byzantine telemetry successfully quarantined.
[Budget] 6000/10000 tokens - Allowed
[Budget] 11500/10000 tokens - Circuit Breaker Triggered
[PASS] Token budget protection verified.
[PASS] Part 4 Security & Ethics Sentinel successfully completed.
```

---

## 5. Squadron Seminar Reflection: Topology, Least-Context Scoping & Collective Intelligence

> **Central Question:** *How does the "Least-Context Principle" paired with deterministic State-Graph Reducers and 3-Color DFS Wait-For cycle detection mitigate context pollution, lost updates, and circular deadlocks compared to flat multi-agent group chats—and why does adding more homogeneous LLM agents often degrade rather than improve decision accuracy?*

*Draft for squadron review. All four officers should edit and approve it before the PDF is exported.*

In a flat group chat every agent sees the full transcript and writes into the same shared state, so three failures are built in: context pollution, lost updates and circular waits. Our modules each remove one of them by making a structural rule explicit. The Least-Context gate passes a specialist only its whitelisted keys, which cut the serialized payload by 94.39% for a subroutine call and 97.30% for a peer transfer; the chat history and raw sensor dump never leave the coordinator, and the hop guard stops a delegation loop at hop 6. Deterministic reducers replace "last write wins": parallel findings are appended, compute units summed (420 + 390 + 450 = 1260) and the highest-confidence vector kept, while two workers overwriting the same key is rejected outright instead of silently dropping one value. The versioned blackboard does the same across turns by refusing a stale write with `CONCURRENCY_CONFLICT`. Finally, the 3-Color DFS check runs before dispatch, in O(|V| + |E|) time: it accepts a diamond-shaped DAG but finds the `Astrogation → ProtocolValidator → PayloadBuilder → Astrogation` cycle, and the supervisor breaks it by preempting one edge rather than letting the swarm hang. Structure also has a cost: our measured fan-out speedup of 1.89x falls below 1 once synchronization overhead reaches about 500 ms per fan-out, so parallelism pays off only when most of the work is independent.

More agents help only when their errors are independent. The Condorcet result shows the upside: with independent agents of accuracy 0.70, majority accuracy rises from 0.7840 with 3 agents to 0.8740 with 7. Homogeneous LLM agents, however, share a base model, training data and prompt, so their mistakes are correlated; adding a copy adds a vote but almost no new information. In our test two weak clones (p = 0.55, correlation 0.82) outvoted one reliable specialist (p = 0.92) by simple majority, and only log-odds weighting (specialist weight 2.32 against the clones' combined 0.24) recovered the right answer. Correlated or compromised agents can also mislead the whole swarm, which is why the Byzantine firewall quarantines outlier telemetry by MAD z-score and the token-budget breaker caps the cost of a runaway swarm. Our conclusion is that a small, diverse team with scoped context, explicit merge rules and reliability-weighted voting outperforms a larger team of identical agents in a shared chat.

---

## How to Convert `mission-11-doc.md` to `mission-11-doc.pdf` for Moodle Submission

1. **Option A — VS Code (Recommended):** Install the *Markdown PDF* extension (`yzane.markdown-pdf`), open `mission-11-doc.md`, right-click in the editor, and select **Markdown PDF: Export (pdf)** to generate `mission-11-doc.pdf`.
2. **Option B — Pandoc + Typst CLI:** Run `pandoc mission-11-doc.md -o mission-11-doc.pdf --pdf-engine=typst`.
3. **Option C — Browser / GitHub Print-to-PDF:** Open the rendered Markdown preview in VS Code or on GitHub and select **Print $\rightarrow$ Save as PDF** as `mission-11-doc.pdf`.
4. **Submit:** Upload **`mission-11-doc.pdf`** to the **Week 11 Assignment Drop-box in Moodle**, and submit your public GitHub repository link in Tab 4 (`4. Transmit Solution`) of the USSE Noosphere course portal.
