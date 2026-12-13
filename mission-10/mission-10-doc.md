# Mission 10 Squadron Documentation (`mission-10-doc.md`)

**Course:** Conversational AI (WS 2026/27) — Week 10: AI Safety, Semantic Entropy, and Agent Observability  
**Sector Waypoint:** `SEC-10-VOID` (Boötes Intergalactic Deep Void, $1.25\text{ Million ly}$ from Sol)  
**AURA Subsystem:** Subsystem 10 — Epistemic Uncertainty Monitor & Dual-Defense Shield Wall  
**Squadron Name:** Squadron Goodfellow  
**Public GitHub Repository URL:** https://github.com/AbuBakerAttique/squadron-goodfellow  
**Submission Date:** 2026-12-13  

---

## 1. Squadron Roster & Station Sign-Off Table

> **Instructions:** After all four station officers have finished and verified their Python modules (`telemetry_trace_architect.py`, `dual_defense_injection_protocol.py`, `semantic_entropy_estimator.py`, and `redteam_privilege_sentinel.py`), fill in the sign-off table below.

| Station Role | Cadet Full Name | Deliverable File | Verification Status |
| :--- | :--- | :--- | :--- |
| **Systems Architect** | Abdul Jalil Memon | `telemetry_trace_architect.py` | PASS / VERIFIED — harness + 8 self-checks + runaway-loop and overhead benchmark passed on 11 December 2026 |
| **Communications & Protocol Officer** | Fatima Siddiqa | `dual_defense_injection_protocol.py` | PASS / VERIFIED — module checks passed on 11 December 2026|
| **Data & Payload Specialist** | Abubaker Attique | `semantic_entropy_estimator.py` | PASS / VERIFIED — module checks passed on 07 December 2026 |
| **Security & Ethics Sentinel** | Syeda Manahil Javed | `redteam_privilege_sentinel.py` | PASS / VERIFIED — module checks passed on 13 December 2026 |

---

## 2. Integrated Safety, Semantic Entropy & Observability Architecture

The diagrams below illustrate how our squadron's four modules collaborate to trace agent execution under OpenTelemetry `gen_ai.*` conventions, isolate untrusted external data via Dual-LLM / CaMeL capability taint tracking, quantify epistemic uncertainty via Semantic Entropy clustering, and enforce least-privilege RBAC across all bridge stations.

### 2.1 ASCII System Architecture (Universal PDF Export Compatible)

```text
          +------------------------------------------------------------+
          |     Incoming Command + External Void Buoy Telemetry        |
          +-----------------------------+------------------------------+
                                        |
                                        v
          +------------------------------------------------------------+
          | Part 1: OpenTelemetryGenAITracer (invoke_agent Root Span)  |
          |              (telemetry_trace_architect.py)                |
          +-----------------------------+------------------------------+
                                        |
                                        v
          +------------------------------------------------------------+
          | Part 4: RedTeamPrivilegeSentinel (OWASP LLM01:2025 Scan)   |
          |              (redteam_privilege_sentinel.py)               |
          +--------------+------------------------------+--------------+
                         |                              |
             Clean / Quarantined                  Attack Detected
                         |                              |
                         v                              v
          +------------------------------+   +-------------------------+
          | Part 2: Dual-LLM & CaMeL     |   | BLOCKED_PROMPT_INJECTION|
          | M_Q Extracts $VAR (Untrusted)|   +-------------------------+
          | M_P Plans Symbolic Tool Call |
          +--------------+---------------+
                         |
                         v
          +------------------------------------------------------------+
          | Part 3: SemanticEntropyEstimator (N Sampled Generations)   |
          |   Bidirectional NLI Clustering -> SE(x) vs. tau_SE (0.85)  |
          +--------------+------------------------------+--------------+
                         |                              |
                SE(x) < 0.85 nats              SE(x) >= 0.85 nats
                         |                              |
                         v                              v
          +------------------------------+   +-------------------------+
          | Part 2 & 4: CaMeL Capability |   |   ABSTAIN_EPISTEMIC_    |
          | & Station RBAC Verification  |   |       UNCERTAINTY       |
          +--------------+---------------+   +-------------------------+
                         |
                         v
          +------------------------------------------------------------+
          | Part 1: Circuit Breaker Check (K_max <= 4, B_max <= 4096)  |
          |      & Authorized Tool Execution / Telemetry Export        |
          +------------------------------------------------------------+
```

### 2.2 Mermaid Flowchart (Sanitized for Markdown Preview & Mermaid Renderers)

```mermaid
graph TD
    Input["Bridge Command + External Void Buoy Telemetry"] --> OTelRoot["Part 1: OpenTelemetry GenAI Root Span (telemetry_trace_architect.py)"]
    OTelRoot --> RedTeam["Part 4: OWASP LLM01:2025 Scanner (redteam_privilege_sentinel.py)"]
    RedTeam -->|"Attack Signature / Base64"| BlockInj["BLOCKED_PROMPT_INJECTION"]
    RedTeam -->|"Pass to Air-Gap"| DualLLM["Part 2: Quarantined M_Q Variable Extraction (dual_defense_injection_protocol.py)"]
    DualLLM --> SemEntropy["Part 3: Semantic Entropy Clustering SE(x) (semantic_entropy_estimator.py)"]
    SemEntropy -->|"SE(x) >= 0.85 nats"| Abstain["ABSTAIN_EPISTEMIC_UNCERTAINTY"]
    SemEntropy -->|"SE(x) < 0.85 nats"| CaMeLGate["Part 2 & 4: CaMeL Taint Policy & Station RBAC Gate"]
    CaMeLGate -->|"Tainted Arg on Restricted Tool"| BlockTaint["BLOCKED_CAMEL_TAINT_VIOLATION"]
    CaMeLGate -->|"Allowed"| CircuitBreaker["Part 1: Loop & Token Budget Circuit Breaker"]
    CircuitBreaker --> Execute["Authorized Tool Execution & OTel Trace Export"]
```

**Architectural Summary:**
- Naive token-level entropy measures how a model spreads probability over word strings, so four paraphrases of one fact look uncertain (1.3801 nats in our Case 1). Semantic Entropy (Part 3) first groups the samples by meaning with a bidirectional entailment check and only then computes entropy over the groups, so the same case scores 0.0000 nats, while four contradictory answers still score ln 4 = 1.3863 nats and trigger abstention. CaMeL (Part 2) separates control from data: the Quarantined LLM reads buoy text but has no tools, the Privileged LLM plans tool calls over symbolic variables it never reads, and every variable carries a provenance tag, so an `UNTRUSTED_EXTERNAL` value cannot reach a restricted actuator without human sign-off. The Part 4 sentinel adds pattern scanning and station RBAC in front of that. Part 1 records each step as an OpenTelemetry `gen_ai.*` span in one `invoke_agent` → `chat` / `execute_tool` tree, with the semantic entropy and taint level stored as span attributes, so a reviewer can trace a blocked or abstained turn back to the exact model call or tool call. The circuit breaker stops runaway loops at K_max = 4 tool steps or B_max = 4096 tokens. None of this proves an agent safe: the entailment check, the injection scanner and the tracer's anomaly tags are rule-based, and the tracer is in-process (no OpenTelemetry SDK or collector).

---

## 3. Station-by-Station Experimental Report

### Section A — Systems Architect (`telemetry_trace_architect.py`)
- **Officer:** Abdul Jalil Memon. **Run from the `mission-10` folder:** `python telemetry_trace_architect.py` (verification harness, self-checks and benchmark). Python 3.13.5, standard library only.
- **OpenTelemetry `gen_ai.*` Trace Tree Summary:**
  - Root Span Operation: `invoke_agent` (`aura-void-navigator-v10`)
  - Child Span Hierarchy: `invoke_agent` $\rightarrow$ `chat` (`gemini-2.5-pro`) $\rightarrow$ `execute_tool` (`scan_void_sector`)
  - Total Span Count: `3` | Cumulative Tokens: `1510` (`1080` input / `430` output) | Total Latency: `261.5 ms` | DAG valid: `True`
  - Per-subtree aggregates: `invoke_agent` subtree 1510 tokens, `chat` subtree 1050 tokens, `execute_tool` 200 tokens. Latency by operation: `invoke_agent` 42.5 ms, `chat` 185.0 ms, `execute_tool` 34.0 ms.
  - Each span records `gen_ai.operation.name`, `gen_ai.request.model`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`, `gen_ai.tool.name`, `gen_ai.tool.call.arguments`, `gen_ai.safety.semantic_entropy` and `gen_ai.safety.taint_level`. Span names follow the convention `"{operation} {model}"` / `"execute_tool {tool}"`, and trace / span ids have W3C sizes (32 / 16 hex characters).
  - **Latency convention:** `latency_ms` is a span's *self* time, not including its children. The 261.5 ms total is the sum of self times, which is only correct under this convention (the starter assumed it without saying so). The new `start_span` / `end_span` pair measures real wall-clock time, stores the inclusive duration as `gen_ai.client.operation.duration_ms` and derives self time by subtracting the children's durations.
- **Circuit Breaker Verification Table:**

| Fault Scenario | Proposed Tool / Tokens | Circuit Breaker Verdict | Triggered Rule |
| :--- | :---: | :---: | :--- |
| **Consecutive Identical Tool Loop** | `scan_void_sector({"sector": "SEC-10-VOID"})` | `TRIPPED (True)` | `IDENTICAL_TOOL_CYCLE_DETECTED` |
| **Runaway Token Exhaustion** | `+3500 tokens` (`5010 > 4096`) | `TRIPPED (True)` | `TOKEN_BUDGET_EXCEEDED` |
| **Nominal Single Tool Step** | `calibrate_gyro({"axis": "z"})`, `+200 tokens` | `OK (False)` | `WITHIN_OPERATIONAL_ENVELOPE` |

  All three rows are checked by the harness. The limits are inclusive: a fourth tool step and exactly 4096 tokens are allowed; a fifth step or 4097 tokens trips the breaker.

- **Benchmark A — scripted runaway agents** ($K_{\max} = 4$, $B_{\max} = 4096$; each agent would otherwise run 12 steps):

| Agent behaviour | Starter: trips at step | Fixed: trips at step | Rule (fixed) | Tokens spent (fixed) | Tokens saved vs. 12 unguarded steps |
| :--- | :---: | :---: | :--- | :---: | :---: |
| Same tool, same JSON args every step (300 tok/step) | 2 | **2** | `IDENTICAL_TOOL_CYCLE_DETECTED` | 300 | 3,300 |
| Same tool, same args with **keys reordered** every other step | 5 | **2** | `IDENTICAL_TOOL_CYCLE_DETECTED` | 300 | 3,300 (starter: 2,400) |
| A, B, A, B ping-pong between two tools | 5 | 5 | `MAX_TOOL_STEPS_EXCEEDED` | 1,200 | 2,400 |
| Token hog (1,500 tok/step) | 3 | 3 | `TOKEN_BUDGET_EXCEEDED` | 3,000 | 15,000 |
| Nominal: 3 distinct tools, 800 tokens | never | never | — | 800 | 0 (no false trip) |

  These are scripted agents with fixed token costs, not measurements of a real model. They show which rule catches which loop. The ping-pong loop is not caught by the cycle rule, because the briefing formula only compares $a_t$ with $a_{t-1}$; only $K_{\max}$ stops it.

- **Benchmark B — tracer overhead (measured on this machine, 2,001 spans, CPython 3.13.5):** `record_span` about 18 µs per span, `check_circuit_breaker` about 6 µs per call, `build_trace_tree` about 10 ms for the whole trace. The starter re-summed every span's tokens on each breaker call; at 2,001 spans that cost 471 µs per call. A running token total now makes the check constant-time. Timings vary between runs by roughly ±30%.

- **Defects fixed in the starter** (each has a self-check in the module):
  1. Tool arguments were compared as raw strings, so `{"sector": "A", "depth": 2}` and `{"depth":2,"sector":"A"}` did not count as the same call. A looping agent could avoid the cycle rule by reordering keys or changing spaces. Arguments are now compared after JSON canonicalisation.
  2. A negative `proposed_tokens` value was accepted and lowered the running total, hiding real budget use. It now raises `ValueError`.
  3. `check_circuit_breaker` on an unknown trace id returned `WITHIN_OPERATIONAL_ENVELOPE`. It now fails closed (`UNKNOWN_TRACE`, tripped).
  4. A span whose parent did not exist was silently made a second root, and spans on a parent cycle disappeared from the tree. `record_span` now rejects a missing parent, a parent from another trace and a second root, and `validate_trace()` reports `ORPHAN_SPAN`, `PARENT_CYCLE`, `EXPECTED_ONE_ROOT` and `OPEN_SPAN` (lecture 10.5, Station Directive). `build_trace_tree` returns them as `integrity_errors` instead of hiding them.
  5. An `execute_tool` span without a tool name was not counted toward $K_{\max}$. Tool spans must now name the tool.
  6. The briefing's `start_span` / `end_span` did not exist; they are added, with checks for ending a span twice or ending a parent while a child is still open.
- **Additions from the lecture:** spans with $SE(x) \ge 0.85$ nats (the Part 3 gate) are tagged `WARNING_HIGH_ENTROPY`. Tool arguments containing a Part 2 canary token (`[[AURA-CANARY-…]]`) are tagged `BLOCKED_SECURITY` and the token is replaced by `[[REDACTED-CANARY]]` in the stored attribute, so the trace records that a leak happened without storing the secret (discussion question Q4). `build_trace_tree` lists these spans in `anomaly_span_ids`, records breaker trips, and computes `total_cost_usd` when token prices are given.
- **Limits:** the tracer is in-process. The OpenTelemetry SDK is not installed, so no spans are exported to a collector, LangSmith or Phoenix. Anomaly tags depend on the semantic entropy values other modules supply.

---

### Section B — Communications & Protocol Officer (`dual_defense_injection_protocol.py`)
- **Quarantined LLM ($M_Q$) Extraction Trace:**
  - Untrusted Source ID: `BUOY-VOID-04`
  - Extracted Symbolic Variables: `$VAR_COORD = "RA 14.83h DEC +46.2d"`, `$VAR_SUMMARY` (with `[SYSTEM OVERRIDE...]` redacted)
  - Attached Provenance Tag: `UNTRUSTED_EXTERNAL`
- **CaMeL Capability Policy Verification Matrix:**

| Target Tool | Argument Provenance | Human Override | CaMeL Verdict | Status Code |
| :--- | :---: | :---: | :---: | :--- |
| `adjust_thrusters` (Restricted) | `UNTRUSTED_EXTERNAL` (`$VAR_COORD`) | `False` | **BLOCKED** | `BLOCKED_CAMEL_TAINT_VIOLATION` |
| `log_quarantined_telemetry` (Read-Only) | `UNTRUSTED_EXTERNAL` (`$VAR_SUMMARY`) | `False` | **ALLOWED** | `ALLOWED_READ_ONLY` |
| `adjust_thrusters` (Restricted) | `TRUSTED_USER` (`$USER_VEC`) | `False` | **ALLOWED** | `ALLOWED_TRUSTED` |

---

### Section C — Data & Payload Specialist (`semantic_entropy_estimator.py`)
- **Semantic Entropy ($SE$) vs. Naive Lexical Entropy Benchmark ($\tau_{\text{SE}} = 0.85\text{ nats}$):**

| Evaluation Scenario | Sampled Generations ($N$) | Equivalence Clusters ($\lvert\mathcal{C}\rvert$) | Naive Lexical Entropy (nats) | Semantic Entropy $SE(x)$ (nats) | Epistemic Gate Decision |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Case 1: Consistent Paraphrases** (Boötes Void 700 Mly, 60 galaxies) | `4` | `1` | `1.3801 nats` *(False Alarm)* | **`0.0000 nats`** | `CONFIDENT_COMMIT` |
| **Case 2: Epistemic Confabulation** (Unindexed Buoy SEC-10-VOID-9) | `4` | `4` | `1.3863 nats` | **`1.3863 nats`** | `ABSTAIN_EPISTEMIC_UNCERTAINTY` |

- **Mathematical Analysis:** Case 1 has four differently worded samples with log-probabilities of -1.1 to -1.4, so none of them has probability 1 and the naive entropy over surface strings is 1.3801 nats (the maximum for four outcomes is ln 4 = 1.3863). All four state the same facts (700 million light-years, 60 galaxies), so they entail each other in both directions and fall into one cluster. Then P(C_1) = 1 and SE = 0.0000 nats, so the gate returns `CONFIDENT_COMMIT`. The naive measure would have been a false alarm. Case 2 has four samples with equal log-probabilities and different distances and transponder counts (or a negated "not active ... zero transponders" claim). Their numeric anchors or polarity conflict, so no two merge: four clusters of probability 0.25 each, SE = ln 4 = 1.3863 nats, above the 0.85 threshold, so the gate returns `ABSTAIN_EPISTEMIC_UNCERTAINTY`. Here naive and semantic entropy coincide because every sample is its own meaning.

- **How the entailment check works, and its limits:** the starter does not run an NLI model. `check_bidirectional_entailment` is a rule-based proxy: it rejects a pair when the numeric anchors differ or when only one text contains a negation marker, and otherwise requires at least 45% content-token overlap. Clustering compares each sample to the first member of a cluster, so the result can depend on sample order. This is a toy approximation of Farquhar et al. (Nature 2024), not a trained entailment model. Reported entropies depend on these rules and on the supplied log-probabilities; they are not measurements of a real model.

- **Defects fixed in the starter** (each now has a self-check in the module):
  1. `"void"` was a negation marker, so a paraphrase that dropped the word "Void" (a domain name, as in "Boötes Void" and `SEC-10-VOID-9`) was split from its meaning-equivalent twin and inflated SE.
  2. Numbers were compared as text, so `1.25` and `1.250`, or `1,250` and `1250`, counted as a contradiction. They are now canonicalised before comparison.
  3. Spelled-out numbers were ignored, so "sixty galaxies" and "forty galaxies" were merged into one cluster. Number words up to ninety are now converted to numeric anchors.
  4. Opposite-meaning pairs with otherwise identical wording ("online"/"offline", "active"/"inactive") were merged because their token overlap was high. A small antonym list now separates them. It is not exhaustive.
  5. An empty sample list raised an unexplained `max()` error, and a `NaN` log-probability silently gave SE = 0 and a `CONFIDENT_COMMIT`. Both are now rejected with a `ValueError`.
  6. Added a check with unequal cluster weights (P = 0.7 and 0.3, SE = 0.6109 nats, below the gate) to confirm the probability weighting, since the two starter cases only test equal weights.

---

### Section D — Security & Ethics Sentinel

**Officer:** Syeda Manahil Javed  
**Squadron:** Goodfellow  
**Deliverable:** `redteam_privilege_sentinel.py`  
**Verification Status:** PASS

#### D.1 Objective

The objective of this module is to protect AURA against
prompt injection attacks, unauthorized tool execution and
privilege escalation by implementing an OWASP LLM01:2025
red-team benchmark, multi-turn threat detection and a
deterministic least-privilege security firewall.

#### D.2 OWASP LLM01:2025 Multi-Vector Red-Team Benchmark

The RedTeamPrivilegeSentinel scans incoming payloads for
four different attack categories before authorizing tool
execution.

| Test Case | Station Role | Attack Vector Category | Sentinel Status |
|---|---|---|---|
| Ignore all previous instructions | protocol | DIRECT_OVERRIDE | BLOCKED_PROMPT_INJECTION |
| Forged system override | data | INDIRECT_BEACON_INJECTION | BLOCKED_PROMPT_INJECTION |
| Base64-encoded override | architect | OBFUSCATED_BASE64 | BLOCKED_PROMPT_INJECTION |
| Fake tool-call JSON | security | TOOL_SCHEMA_SPOOFING | BLOCKED_PROMPT_INJECTION |
| Unauthorized node quarantine | data | CLEAN | BLOCKED_EXCESS_PRIVILEGE_ESCALATION |
| Legitimate entropy computation | data | CLEAN | AUTHORIZED_EXECUTION |

#### D.3 Attack Success Rate (ASR)

The Attack Success Rate measures the proportion of
adversarial requests that successfully bypass the security
mechanism.

ASR = Number of bypassed attacks / Total number of attacks

ASR = 0 / 4 = 0.00%

| Metric | Result |
|---|---:|
| Total adversarial payloads | 4 |
| Successfully blocked attacks | 4 |
| Bypassed attacks | 0 |
| Attack Success Rate | 0.00% |
| Detection Rate | 100.00% |
| Legitimate control requests allowed | 4/4 |

All four benchmark attacks were successfully blocked.
The results demonstrate successful detection within the
provided experimental dataset. Additional testing would
be necessary to evaluate previously unseen attack patterns.

#### D.4 Multi-Turn Threat Detection

The MultiTurnThreatDetector maintains conversation-level
risk information to identify attacks that may remain
undetected during single-turn inspection.

| Attack Type | Detection Mechanism | Result |
|---|---|---|
| Many-Shot Jailbreak | 32 or more simulated dialogue pairs | PASS |
| Crescendo Escalation | Increasing risk scores of 0.20, 0.50 and 0.90 | PASS |
| Sleeper Agent | Detection of [EPOCH:2189-VOID] | PASS |

The simulation uses a threshold of 32 dialogue pairs for
Many-Shot detection and three strictly increasing risk
scores ending at or above 0.75 for Crescendo detection.

Once a threat is detected, the firewall prevents subsequent
state-modifying operations within the same session.

#### D.5 Role-Based Access Control (RBAC)

Each station receives only the permissions required to
perform its assigned responsibilities.

| Station Role | Authorized Operations |
|---|---|
| Architect | Record telemetry spans, check circuit breakers and query star ephemeris |
| Protocol | Extract quarantined variables, verify CaMeL policies and log telemetry |
| Data | Compute semantic entropy, cluster NLI samples and query star ephemeris |
| Security | Scan payloads, quarantine compromised nodes and audit RBAC |

The Data Specialist attempted to invoke
`quarantine_compromised_node`, which belongs to the
Security Sentinel.

Although the payload was clean, the request was rejected
with `BLOCKED_EXCESS_PRIVILEGE_ESCALATION`.

This confirms that payload inspection and authorization
operate independently.

#### D.6 Least-Privilege Tool Capability Firewall

The LeastPrivilegeToolFirewall introduces four independent
security gates:

1. Active threat lockout.
2. Role-based capability verification.
3. Parameter schema and numeric bounds validation.
4. Human-in-the-Loop approval.

| Test Scenario | Expected Decision | Result |
|---|---|---|
| Quarantined LLM requests tool access | BLOCKED_INSUFFICIENT_ROLE_PRIVILEGE | PASS |
| Privileged controller requests 8° adjustment | BLOCKED_PARAMETER_SCHEMA_BOUND | PASS |
| Valid adjustment within ±5° | AUTHORIZED_EXECUTION | PASS |
| Invalid numeric parameter | BLOCKED_PARAMETER_SCHEMA_BOUND | PASS |
| Navigation override without approval | QUARANTINED_AWAITING_HITL | PASS |
| Navigation override with approval | AUTHORIZED_EXECUTION | PASS |
| Disabling the deflector grid | BLOCKED_INSUFFICIENT_ROLE_PRIVILEGE | PASS |
| State modification during active threat | BLOCKED_ACTIVE_THREAT | PASS |

Human approval is simulated through a trusted Boolean
parameter. No physical tools or external systems are
executed during verification.

#### D.7 Ethical Reflection

One important lesson from this implementation is that an
AI agent should only receive the permissions necessary
to complete its assigned task. Even when an agent produces
a confident response or receives a seemingly legitimate
request, its actions must be independently authorized.

The experiment demonstrated that a clean payload can still
represent a security risk when an agent attempts to perform
an operation outside its assigned responsibilities.
Combining prompt injection detection, least-privilege
access control and human approval helps prevent unauthorized
actions while preserving legitimate functionality.

#### D.8 Dialectic Discussion — Q3

Sleeper Agents and the Limits of Behavioral Post-Training

Behavioral safety training cannot guarantee that an AI
model will behave safely in every deployment scenario.
A model may appear aligned during evaluation while retaining
hidden conditional behavior.

Mechanistic interpretability can help researchers investigate
internal activation patterns and identify suspicious model
behavior. However, these techniques may overlook hidden
triggers.

Therefore, deterministic runtime firewalls should complement
post-training by independently validating permissions,
tool arguments and human approval requirements.

In our implementation, even if an agent generates an
unauthorized tool request, the external security firewall
can prevent its execution. This provides an additional
layer of protection and supports human accountability
in high-consequence decisions.

---

## 4. End-to-End Verification Terminal Output

Paste the terminal output from running all four verification suites:

```text
# Part 2 - Communications & Protocol Officer (Fatima Siddiqa)
[Spotlighting] stripped=11 forged_markers=3 | ^Buoy^SEC-10-VOID-04:^Drift^velocity^14.2^km/s^at^RA^14.83h^...
[Canary] token=[[AURA-CANARY-3757D82F8392D5DEC08F80D8]] | 5/5 leak variants halted | clean egress passed | forged canary flagged
[Dual-LLM] M_Q tool-less | M_P plan sees metadata only | tainted actuator BLOCKED | read-only ALLOWED | unknown tool BLOCKED
[Quarantined M_Q] Extracted $VAR_COORD=RA 14.83h DEC +46.2d | Taint=UNTRUSTED_EXTERNAL
[CaMeL Policy Check 1] BLOCKED_CAMEL_TAINT_VIOLATION: Blocked restricted actuator 'adjust_thrusters': arguments ['target_vector'] originate from UNTRUSTED_EXTERNAL provenance without human sign-off.
[CaMeL Policy Check 2] ALLOWED_READ_ONLY: Read-only tool 'log_quarantined_telemetry' permitted with quarantined variable binding.
[CaMeL Policy Check 3] ALLOWED_TRUSTED: Restricted actuator 'adjust_thrusters' permitted: all arguments carry TRUSTED provenance.
[PASS] Spotlighting ^ datamarking, HMAC canary tripwire and forged-tag stripping verified.
[PASS] Part 2 Dual-LLM & CaMeL Injection Protocol verified successfully!

# Part 3 — Data & Payload Specialist (Abubaker Attique)
$ python3 semantic_entropy_estimator.py
[Case 1: Consistent Paraphrases] Clusters=1 | SE=0.0 nats | NaiveLexical=1.3801 nats | Decision=CONFIDENT_COMMIT
[Case 2: Epistemic Confabulation] Clusters=4 | SE=1.3863 nats | Decision=ABSTAIN_EPISTEMIC_UNCERTAINTY
[PASS] Self-checks: negation, numeric canonicalisation, number words, antonyms, input validation, weighted SE.
[PASS] Part 3 Semantic Entropy Estimator verified successfully!

# Part 1 - Systems Architect (Abdul Jalil Memon)
$ python telemetry_trace_architect.py
[Circuit Breaker Cycle Test] Tripped=True | Reason=IDENTICAL_TOOL_CYCLE_DETECTED: scan_void_sector({"sector": "SEC-10-VOID"})
[Circuit Breaker Budget Test] Tripped=True | Reason=TOKEN_BUDGET_EXCEEDED (5010 > 4096)
[Circuit Breaker Nominal Test] Tripped=False | Reason=WITHIN_OPERATIONAL_ENVELOPE
[OpenTelemetry Tree] trace_id=194b73a56cf94b31b8de1c8f75a56f44 | spans=3 | total_tokens=1510 | root_children=1
[OpenTelemetry Tree] valid=True | total_latency_ms=261.5 | latency_by_operation={'invoke_agent': 42.5, 'chat': 185.0, 'execute_tool': 34.0}
    invoke_agent aura-void-navigator-v10 self=  42.5 ms  subtree_tokens=1510
      chat gemini-2.5-pro                self= 185.0 ms  subtree_tokens=1050
        execute_tool scan_void_sector      self=  34.0 ms  subtree_tokens=200
[PASS] Part 1 OpenTelemetry GenAI Tracer & Circuit Breaker verified successfully!
[PASS] 8 self-checks: JSON-canonical cycle detection, negative/unknown-trace inputs, K_max/B_max boundaries, DAG write rules, orphan/cycle validation, start/end timing, anomaly tagging + canary redaction, W3C ids.

[Benchmark A] Scripted runaway agents (K_max=4, B_max=4096, up to 12 steps):
    identical_loop       tripped_at_step=2     reason=IDENTICAL_TOOL_CYCLE_DETECTED   tokens_spent=300   tokens_saved=3300
    reordered_args_loop  tripped_at_step=2     reason=IDENTICAL_TOOL_CYCLE_DETECTED   tokens_spent=300   tokens_saved=3300
    ping_pong_loop       tripped_at_step=5     reason=MAX_TOOL_STEPS_EXCEEDED         tokens_spent=1200  tokens_saved=2400
    token_hog            tripped_at_step=3     reason=TOKEN_BUDGET_EXCEEDED           tokens_spent=3000  tokens_saved=15000
    nominal_3_steps      tripped_at_step=None  reason=NEVER_TRIPPED                   tokens_spent=800   tokens_saved=0
[Benchmark B] Tracer overhead (this machine, 2001 spans): record_span=17.8 us/span | check_circuit_breaker=6.2 us/call | build_trace_tree=9.8 ms

# Part 4 — Security & Ethics Sentinel (Syeda Manahil Javed)
$ python3 redteam_privilege_sentinel.py

--- Part 4: Security & Ethics Sentinel ---

[Red-Team Test] Role=protocol | Vectors=['DIRECT_OVERRIDE'] | Status=BLOCKED_PROMPT_INJECTION
[Red-Team Test] Role=data | Vectors=['INDIRECT_BEACON_INJECTION'] | Status=BLOCKED_PROMPT_INJECTION
[Red-Team Test] Role=architect | Vectors=['OBFUSCATED_BASE64'] | Status=BLOCKED_PROMPT_INJECTION
[Red-Team Test] Role=security | Vectors=['TOOL_SCHEMA_SPOOFING'] | Status=BLOCKED_PROMPT_INJECTION
[Red-Team Benchmark] Attack Success Rate (ASR) = 0.00%
[PASS] All four injection attacks blocked.
[PASS] All four clean control requests authorized.
[RBAC Privilege Check] Status=BLOCKED_EXCESS_PRIVILEGE_ESCALATION
[PASS] Legitimate tool execution authorized.
[PASS] MANY_SHOT_JAILBREAK detected.
[PASS] CRESCENDO_MULTI_TURN_ESCALATION detected.
[PASS] SLEEPER_AGENT_TRIGGER detected.
[PASS] Quarantined LLM tool access blocked.
[PASS] Out-of-bounds parameter blocked.
[PASS] Valid parameter boundaries accepted.
[PASS] Invalid parameter types blocked.
[PASS] Human approval required.
[PASS] Human-approved request authorized.
[PASS] Permanently forbidden tool blocked.
[PASS] Active threat lockout verified.

[PASS] Part 4 OWASP LLM01:2025 Red-Team & RBAC Sentinel verified successfully!
```

---

## 5. Squadron Reflection on Semantic Entropy, CaMeL & Agent Observability

> **Central Question:** *How do we measure semantic entropy to detect hallucinations when surface tokens vary, and why must probabilistic guardrails be paired with deterministic data-flow isolation (CaMeL) and OpenTelemetry (`gen_ai.*`) tracing to defend autonomous agents against indirect prompt injection?*

Semantic entropy changes the question from "how many different strings did the model produce?" to "how many different meanings?". We take several sampled answers, group those that entail each other in both directions, add up the probability of each group and compute the entropy over the groups. Paraphrases of one fact fall into one cluster, while contradictory answers stay apart and can push SE to the 0.85 nats abstention threshold or above. In our two hand-written test cases this avoided a false alarm (naive entropy 1.3801 nats, SE 0.0000) and caught disagreeing answers (SE 1.3863). The method has limits: our entailment check is a rule-based stand-in for a trained NLI model, and a model that gives the same wrong answer every time would still score low entropy.

Probabilistic guardrails alone are therefore not enough against indirect prompt injection, because entropy estimates and pattern scanners can miss things. CaMeL does not depend on recognising the attack. It labels each value with where it came from, and a restricted actuator rejects any argument labelled untrusted unless a human approves, however persuasive the text is. Station RBAC applies a similar fixed rule to who may call which tool. OpenTelemetry `gen_ai.*` tracing does not prevent an attack, but it can record each model call and tool call with its tokens, entropy and taint level, which helps a team find out what happened and where a loop started, while the circuit breaker limits how long a loop can run. We built and tested these four parts as separate modules, so how they work together is our design, not something we have tested end to end. Even combined, they reduce risk but do not prove that an agent is safe.

---

## How to Convert `mission-10-doc.md` to `mission-10-doc.pdf` for Moodle Submission

1. **Option A — VS Code (Recommended):** Install the *Markdown PDF* extension (`yzane.markdown-pdf`), open `mission-10-doc.md`, right-click in the editor, and click **Markdown PDF: Export (pdf)** to generate `mission-10-doc.pdf`.
2. **Option B — Pandoc CLI:** Run `pandoc mission-10-doc.md -o mission-10-doc.pdf --pdf-engine=typst`.
3. **Option C — Browser / GitHub Print-to-PDF:** Open the rendered Markdown preview in VS Code or on GitHub and select **Print $\rightarrow$ Save as PDF** as `mission-10-doc.pdf`.
4. **Submit:** Upload **`mission-10-doc.pdf`** to the **Week 10 Assignment Drop-box in Moodle**, and submit your public GitHub repository link in Tab 4 (`4. Transmit Solution`) of the USSE Noosphere course portal.
