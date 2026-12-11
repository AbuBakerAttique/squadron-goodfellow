"""
USSE Noosphere — Mission 10 (SEC-10-VOID: Boötes Deep Void)
Station Role 1: Systems Architect
Deliverable: telemetry_trace_architect.py
Officer: Abdul Jalil Memon - Squadron Goodfellow

AI assistance: Claude completed the starter, wrote the self-checks and the
runaway-loop / overhead benchmark (author review not yet recorded; edit this
line after you have reviewed the code).
Run: python telemetry_trace_architect.py     (verification + self-checks + benchmark)

Briefing requirements covered
-----------------------------
1. start_span() / end_span() (and the starter's one-shot record_span()) record
   the OpenTelemetry GenAI attributes gen_ai.operation.name, gen_ai.request.model,
   gen_ai.usage.input_tokens, gen_ai.usage.output_tokens, gen_ai.tool.name,
   gen_ai.tool.call.arguments, plus the safety attributes
   gen_ai.safety.semantic_entropy and gen_ai.safety.taint_level.
2. check_circuit_breaker() halts when
       |S_tool(T)| > K_max (4)  OR  sum(u_in + u_out) > B_max (4096)  OR  a_t == a_{t-1}
   Tool arguments are compared after JSON canonicalisation, so a looping agent
   cannot dodge the cycle check by reordering keys or changing whitespace.
3. build_trace_tree() nests the flat spans into the invoke_agent -> chat /
   execute_tool tree, with trace totals, per-subtree token and latency
   aggregates, latency by operation, anomaly span ids and DAG integrity errors.

Lecture 10.5 (Station Directive, Systems Architect)
---------------------------------------------------
validate_trace() checks the span DAG: exactly one root (parent_span_id is None),
every parent_span_id exists in the same trace, no cycles, no span left open.
Spans with semantic entropy >= tau_SE (0.85 nats, the Part 3 gate) are tagged
WARNING_HIGH_ENTROPY; tool arguments that carry an AURA canary token (Part 2
format [[AURA-CANARY-<hex>]]) are tagged BLOCKED_SECURITY and the token is
redacted from the stored attribute (lecture Q4: keep secrets out of telemetry
while still telling security engineers that a leak happened).

Conventions and limits
----------------------
* latency_ms is the span's SELF time (exclusive of its children). The starter's
  harness sums latency over all spans (261.5 ms), which is only correct under
  this convention. end_span() measures the inclusive wall-clock duration,
  stores it as gen_ai.client.operation.duration_ms and derives self time by
  subtracting the children's inclusive durations.
* Trace and span ids follow the W3C trace-context sizes (32 / 16 hex chars), so
  they can be exported to a real OTLP collector. The opentelemetry SDK is not
  installed in our environment, so nothing here is exported to a collector;
  this is an in-process tracer that uses the semantic-convention names.
* The cycle rule only compares the last two tool calls, as the briefing formula
  says. An A, B, A, B ping-pong loop is not caught by it; K_max stops it at
  step 5 (see the benchmark).
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Literal, Optional, Tuple
import json
import re
import time
import uuid

SpanOperation = Literal["invoke_agent", "chat", "execute_tool"]
SpanStatus = Literal["OK", "ERROR", "CIRCUIT_BROKEN"]

VALID_OPERATIONS = ("invoke_agent", "chat", "execute_tool")
VALID_STATUSES = ("OK", "ERROR", "CIRCUIT_BROKEN")
# Provenance labels shared with Part 2 (dual_defense_injection_protocol.py).
VALID_TAINT_LEVELS = ("TRUSTED_SYSTEM", "TRUSTED_USER", "UNTRUSTED_EXTERNAL")
# Epistemic abstention threshold shared with Part 3 (semantic_entropy_estimator.py).
TAU_SE_NATS = 0.85
# Canary token format emitted by Part 2's CanaryTokenManager.
CANARY_RE = re.compile(r"\[\[AURA-CANARY-[0-9A-Fa-f]+\]\]")


@dataclass
class GenAISpan:
    trace_id: str
    span_id: str
    parent_span_id: Optional[str]
    operation_name: SpanOperation
    model_name: str
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: float = 0.0
    status: SpanStatus = "OK"
    attributes: Dict[str, Any] = field(default_factory=dict)
    children: List["GenAISpan"] = field(default_factory=list)
    name: str = ""
    ended: bool = True


@dataclass
class CircuitBreakerDecision:
    tripped: bool
    reason: str
    total_tool_steps: int
    cumulative_tokens: int


def canonical_tool_args(tool_args: Optional[str]) -> str:
    """Canonical form of a tool-argument string for cycle detection.

    JSON is re-serialised with sorted keys and no spaces, so
    '{"a": 1, "b": 2}' and '{"b":2,"a":1}' compare equal. Non-JSON text has
    its whitespace collapsed. None and "" both mean "no arguments".
    """
    if tool_args is None:
        return ""
    text = tool_args.strip()
    if not text:
        return ""
    try:
        return json.dumps(json.loads(text), sort_keys=True, separators=(",", ":"))
    except (ValueError, TypeError):
        return " ".join(text.split())


class OpenTelemetryGenAITracer:
    """
    OpenTelemetry GenAI Semantic Conventions (gen_ai.*) Distributed Span Tree
    & Deterministic Loop / Token-Budget Circuit Breaker.
    """

    def __init__(self, max_tool_steps: int = 4, max_token_budget: int = 4096,
                 tau_se: float = TAU_SE_NATS):
        if max_tool_steps < 0 or max_token_budget < 0:
            raise ValueError("max_tool_steps and max_token_budget must be >= 0")
        self.max_tool_steps = max_tool_steps
        self.max_token_budget = max_token_budget
        self.tau_se = tau_se
        self.spans_by_trace: Dict[str, List[GenAISpan]] = {}
        self.tool_history_by_trace: Dict[str, List[Tuple[str, str]]] = {}
        self.breaker_events_by_trace: Dict[str, List[CircuitBreakerDecision]] = {}
        self._span_index: Dict[str, GenAISpan] = {}
        self._start_ns: Dict[str, int] = {}
        self._tokens_by_trace: Dict[str, int] = {}   # running total, O(1) breaker

    # ------------------------------------------------------------------ traces
    def create_trace(self) -> str:
        trace_id = uuid.uuid4().hex                # 16 bytes -> 32 hex (W3C)
        self.spans_by_trace[trace_id] = []
        self.tool_history_by_trace[trace_id] = []
        self.breaker_events_by_trace[trace_id] = []
        self._tokens_by_trace[trace_id] = 0
        return trace_id

    def _require_trace(self, trace_id: str) -> List[GenAISpan]:
        if trace_id not in self.spans_by_trace:
            raise KeyError(f"Unknown trace_id {trace_id!r}: call create_trace() first.")
        return self.spans_by_trace[trace_id]

    # ------------------------------------------------------------------- spans
    def _new_span(
        self,
        trace_id: str,
        parent_span_id: Optional[str],
        operation_name: str,
        model_name: str,
        tool_name: Optional[str],
        tool_args: Optional[str],
        taint_level: str,
        ended: bool,
    ) -> GenAISpan:
        spans = self._require_trace(trace_id)
        if operation_name not in VALID_OPERATIONS:
            raise ValueError(f"operation_name must be one of {VALID_OPERATIONS}, got {operation_name!r}")
        if taint_level not in VALID_TAINT_LEVELS:
            raise ValueError(f"taint_level must be one of {VALID_TAINT_LEVELS}, got {taint_level!r}")
        if operation_name == "execute_tool" and not tool_name:
            raise ValueError("execute_tool spans must name the tool (gen_ai.tool.name).")
        if parent_span_id is None:
            if any(s.parent_span_id is None for s in spans):
                raise ValueError("Trace already has a root span; a trace has exactly one root.")
        else:
            parent = self._span_index.get(parent_span_id)
            if parent is None or parent.trace_id != trace_id:
                raise ValueError(f"parent_span_id {parent_span_id!r} does not exist in trace {trace_id}.")
            if not ended and parent.ended:   # live start_span only; record_span logs after the fact
                raise ValueError(f"Parent span {parent_span_id} has already ended.")

        attrs: Dict[str, Any] = {
            "gen_ai.operation.name": operation_name,
            "gen_ai.request.model": model_name,
            "gen_ai.usage.input_tokens": 0,
            "gen_ai.usage.output_tokens": 0,
            "gen_ai.safety.taint_level": taint_level,
        }
        if tool_name:
            attrs["gen_ai.tool.name"] = tool_name
        if tool_args is not None:
            redacted, n_canary = CANARY_RE.subn("[[REDACTED-CANARY]]", tool_args)
            attrs["gen_ai.tool.call.arguments"] = redacted
            if n_canary:
                attrs["gen_ai.safety.canary_leaked"] = True

        # OTel GenAI span naming: "{operation} {model}" / "execute_tool {tool}".
        target = tool_name if operation_name == "execute_tool" else model_name
        span = GenAISpan(
            trace_id=trace_id,
            span_id=uuid.uuid4().hex[:16],          # 8 bytes -> 16 hex (W3C)
            parent_span_id=parent_span_id,
            operation_name=operation_name,          # type: ignore[arg-type]
            model_name=model_name,
            attributes=attrs,
            name=f"{operation_name} {target}",
            ended=ended,
        )
        spans.append(span)
        self._span_index[span.span_id] = span
        if operation_name == "execute_tool":
            self.tool_history_by_trace[trace_id].append(
                (tool_name, canonical_tool_args(tool_args))  # type: ignore[arg-type]
            )
        return span

    def _finish(self, span: GenAISpan, input_tokens: int, output_tokens: int,
                semantic_entropy: Optional[float], status: str) -> None:
        if input_tokens < 0 or output_tokens < 0:
            raise ValueError("Token counts must be >= 0.")
        if status not in VALID_STATUSES:
            raise ValueError(f"status must be one of {VALID_STATUSES}, got {status!r}")
        self._tokens_by_trace[span.trace_id] += input_tokens + output_tokens
        span.input_tokens = input_tokens
        span.output_tokens = output_tokens
        span.status = status  # type: ignore[assignment]
        span.attributes["gen_ai.usage.input_tokens"] = input_tokens
        span.attributes["gen_ai.usage.output_tokens"] = output_tokens
        if semantic_entropy is not None:
            if not semantic_entropy >= 0:      # also rejects NaN
                raise ValueError("semantic_entropy must be a non-negative number of nats.")
            span.attributes["gen_ai.safety.semantic_entropy"] = round(semantic_entropy, 4)
        # Automated anomaly escalation (lecture 10.5).
        if span.attributes.get("gen_ai.safety.canary_leaked"):
            span.attributes["gen_ai.safety.anomaly"] = "BLOCKED_SECURITY"
        elif semantic_entropy is not None and semantic_entropy >= self.tau_se:
            span.attributes["gen_ai.safety.anomaly"] = "WARNING_HIGH_ENTROPY"

    def record_span(
        self,
        trace_id: str,
        parent_span_id: Optional[str],
        operation_name: SpanOperation,
        model_name: str,
        input_tokens: int,
        output_tokens: int,
        latency_ms: float,
        tool_name: Optional[str] = None,
        tool_args: Optional[str] = None,
        semantic_entropy: Optional[float] = None,
        taint_level: str = "TRUSTED_SYSTEM",
        status: SpanStatus = "OK",
    ) -> GenAISpan:
        """Records a finished span in one call. latency_ms is SELF time."""
        if not latency_ms >= 0:
            raise ValueError("latency_ms must be >= 0.")
        span = self._new_span(trace_id, parent_span_id, operation_name, model_name,
                              tool_name, tool_args, taint_level, ended=True)
        self._finish(span, input_tokens, output_tokens, semantic_entropy, status)
        span.latency_ms = latency_ms
        return span

    def start_span(
        self,
        trace_id: str,
        parent_span_id: Optional[str],
        operation_name: SpanOperation,
        model_name: str,
        tool_name: Optional[str] = None,
        tool_args: Optional[str] = None,
        taint_level: str = "TRUSTED_SYSTEM",
    ) -> GenAISpan:
        """Opens a span and starts its wall-clock timer. Close it with end_span()."""
        span = self._new_span(trace_id, parent_span_id, operation_name, model_name,
                              tool_name, tool_args, taint_level, ended=False)
        self._start_ns[span.span_id] = time.perf_counter_ns()
        return span

    def end_span(
        self,
        span: GenAISpan,
        input_tokens: int = 0,
        output_tokens: int = 0,
        semantic_entropy: Optional[float] = None,
        status: SpanStatus = "OK",
    ) -> GenAISpan:
        """Closes a span: inclusive duration -> attribute, self time -> latency_ms."""
        if span.ended or span.span_id not in self._start_ns:
            raise ValueError(f"Span {span.span_id} is not open (already ended or never started).")
        kids = [s for s in self.spans_by_trace[span.trace_id] if s.parent_span_id == span.span_id]
        if any(not k.ended for k in kids):
            raise ValueError(f"Span {span.span_id} still has open child spans; end them first.")
        inclusive_ms = (time.perf_counter_ns() - self._start_ns.pop(span.span_id)) / 1e6
        child_ms = sum(
            k.attributes.get("gen_ai.client.operation.duration_ms", k.latency_ms) for k in kids
        )
        self._finish(span, input_tokens, output_tokens, semantic_entropy, status)
        span.attributes["gen_ai.client.operation.duration_ms"] = round(inclusive_ms, 3)
        # Concurrent children can overlap, so clamp self time at zero.
        span.latency_ms = round(max(0.0, inclusive_ms - child_ms), 3)
        span.ended = True
        return span

    # --------------------------------------------------------- circuit breaker
    def check_circuit_breaker(
        self,
        trace_id: str,
        proposed_tokens: int,
        proposed_tool_name: Optional[str] = None,
        proposed_tool_args: Optional[str] = None,
    ) -> CircuitBreakerDecision:
        """
        Evaluates:
        1. Max tool step count K_max
        2. Cumulative token budget B_max
        3. Consecutive identical (tool_name, tool_args) cycle detection
        An unknown trace fails closed (tripped) instead of passing silently.
        """
        if proposed_tokens < 0:
            raise ValueError("proposed_tokens must be >= 0 (a negative value would hide budget use).")
        if trace_id not in self.spans_by_trace:
            return CircuitBreakerDecision(True, f"UNKNOWN_TRACE ({trace_id})", 0, proposed_tokens)

        history = self.tool_history_by_trace[trace_id]

        current_tokens = self._tokens_by_trace[trace_id]
        next_tokens = current_tokens + proposed_tokens
        next_tool_steps = len(history) + (1 if proposed_tool_name else 0)
        proposed_action = (proposed_tool_name, canonical_tool_args(proposed_tool_args))

        if proposed_tool_name and history and history[-1] == proposed_action:
            decision = CircuitBreakerDecision(
                tripped=True,
                reason=f"IDENTICAL_TOOL_CYCLE_DETECTED: {proposed_tool_name}({proposed_tool_args})",
                total_tool_steps=next_tool_steps,
                cumulative_tokens=next_tokens,
            )
        elif next_tool_steps > self.max_tool_steps:
            decision = CircuitBreakerDecision(
                tripped=True,
                reason=f"MAX_TOOL_STEPS_EXCEEDED ({next_tool_steps} > {self.max_tool_steps})",
                total_tool_steps=next_tool_steps,
                cumulative_tokens=next_tokens,
            )
        elif next_tokens > self.max_token_budget:
            decision = CircuitBreakerDecision(
                tripped=True,
                reason=f"TOKEN_BUDGET_EXCEEDED ({next_tokens} > {self.max_token_budget})",
                total_tool_steps=next_tool_steps,
                cumulative_tokens=next_tokens,
            )
        else:
            decision = CircuitBreakerDecision(
                tripped=False,
                reason="WITHIN_OPERATIONAL_ENVELOPE",
                total_tool_steps=next_tool_steps,
                cumulative_tokens=next_tokens,
            )
        if decision.tripped:
            self.breaker_events_by_trace[trace_id].append(decision)
        return decision

    # ------------------------------------------------------- DAG integrity
    def validate_trace(self, trace_id: str) -> List[str]:
        """Returns integrity errors (empty list = valid span DAG)."""
        spans = self._require_trace(trace_id)
        errors: List[str] = []
        by_id = {s.span_id: s for s in spans}
        roots = [s for s in spans if s.parent_span_id is None]
        if len(roots) != 1:
            errors.append(f"EXPECTED_ONE_ROOT (found {len(roots)})")
        for s in spans:
            if s.parent_span_id is not None and s.parent_span_id not in by_id:
                errors.append(f"ORPHAN_SPAN {s.span_id} (missing parent {s.parent_span_id})")
            if not s.ended:
                errors.append(f"OPEN_SPAN {s.span_id}")
        for s in spans:                          # follow parent pointers
            seen = {s.span_id}
            cur = s
            while cur.parent_span_id in by_id:
                cur = by_id[cur.parent_span_id]
                if cur.span_id in seen:
                    errors.append(f"PARENT_CYCLE through {s.span_id}")
                    break
                seen.add(cur.span_id)
        return errors

    # ------------------------------------------------------------ tree export
    def build_trace_tree(self, trace_id: str,
                         cost_per_1k_tokens: Optional[Tuple[float, float]] = None) -> Dict[str, Any]:
        """Assembles flat spans into a nested OpenTelemetry execution tree.

        `roots` holds GenAISpan objects (starter API); `tree` is the same
        hierarchy as plain dicts with per-subtree token / latency aggregates.
        Spans that are orphaned or on a parent cycle are not attached; they
        are listed in `integrity_errors` instead of being silently promoted.
        """
        spans = self._require_trace(trace_id)
        by_id: Dict[str, GenAISpan] = {s.span_id: s for s in spans}
        integrity_errors = self.validate_trace(trace_id)
        for s in spans:
            s.children = []
        roots: List[GenAISpan] = []
        for s in spans:
            if s.parent_span_id is None:
                roots.append(s)
            elif s.parent_span_id in by_id:
                by_id[s.parent_span_id].children.append(s)

        def export(node: GenAISpan, depth: int) -> Dict[str, Any]:
            kids = [export(c, depth + 1) for c in node.children] if depth < len(spans) else []
            return {
                "span_id": node.span_id,
                "parent_span_id": node.parent_span_id,
                "name": node.name,
                "status": node.status,
                "anomaly": node.attributes.get("gen_ai.safety.anomaly"),
                "self_latency_ms": node.latency_ms,
                "subtree_latency_ms": round(node.latency_ms + sum(k["subtree_latency_ms"] for k in kids), 3),
                "subtree_tokens": node.input_tokens + node.output_tokens + sum(k["subtree_tokens"] for k in kids),
                "attributes": dict(node.attributes),
                "children": kids,
            }

        total_in = sum(s.input_tokens for s in spans)
        total_out = sum(s.output_tokens for s in spans)
        total_latency = round(sum(s.latency_ms for s in spans), 2)
        latency_by_op: Dict[str, float] = {}
        for s in spans:
            latency_by_op[s.operation_name] = round(latency_by_op.get(s.operation_name, 0.0) + s.latency_ms, 3)

        result: Dict[str, Any] = {
            "trace_id": trace_id,
            "span_count": len(spans),
            "total_input_tokens": total_in,
            "total_output_tokens": total_out,
            "total_tokens": total_in + total_out,
            "total_latency_ms": total_latency,
            "latency_by_operation": latency_by_op,
            "roots": roots,
            "tree": [export(r, 0) for r in roots],
            "valid": not integrity_errors,
            "integrity_errors": integrity_errors,
            "anomaly_span_ids": [s.span_id for s in spans
                                 if "gen_ai.safety.anomaly" in s.attributes or s.status != "OK"],
            "circuit_breaker_events": [e.reason for e in self.breaker_events_by_trace[trace_id]],
        }
        if cost_per_1k_tokens is not None:
            c_in, c_out = cost_per_1k_tokens
            result["total_cost_usd"] = round(total_in / 1000 * c_in + total_out / 1000 * c_out, 6)
        return result


# ---------------------------------------------------------------------------
# Self-checks (edge cases found while auditing the starter)
# ---------------------------------------------------------------------------
def _expect_error(fn, exc=ValueError) -> None:
    try:
        fn()
    except exc:
        return
    raise AssertionError(f"expected {exc.__name__}")


def run_self_checks() -> int:
    checks = 0

    # 1. Cycle detection survives JSON key reordering and whitespace changes.
    t = OpenTelemetryGenAITracer()
    tid = t.create_trace()
    r = t.record_span(tid, None, "invoke_agent", "m", 0, 0, 1.0)
    t.record_span(tid, r.span_id, "execute_tool", "m", 0, 0, 1.0,
                  tool_name="scan", tool_args='{"sector": "A", "depth": 2}')
    assert t.check_circuit_breaker(tid, 0, "scan", '{"depth":2,"sector":"A"}').tripped
    assert not t.check_circuit_breaker(tid, 0, "scan", '{"depth":3,"sector":"A"}').tripped
    assert canonical_tool_args("  a   b ") == canonical_tool_args("a b")
    assert canonical_tool_args(None) == canonical_tool_args("") == ""
    checks += 1

    # 2. Negative proposed tokens are rejected; unknown traces fail closed.
    _expect_error(lambda: t.check_circuit_breaker(tid, -5000, "x", "{}"))
    assert t.check_circuit_breaker("no-such-trace", 10).tripped
    checks += 1

    # 3. K_max and B_max boundaries are inclusive (4 steps / 4096 tokens allowed).
    t = OpenTelemetryGenAITracer()
    tid = t.create_trace()
    r = t.record_span(tid, None, "invoke_agent", "m", 0, 0, 1.0)
    for i in range(4):
        assert not t.check_circuit_breaker(tid, 0, f"tool{i}", "{}").tripped
        t.record_span(tid, r.span_id, "execute_tool", "m", 0, 0, 1.0, tool_name=f"tool{i}", tool_args="{}")
    d = t.check_circuit_breaker(tid, 0, "tool9", "{}")
    assert d.tripped and "MAX_TOOL_STEPS_EXCEEDED (5 > 4)" in d.reason
    assert not t.check_circuit_breaker(tid, 4096).tripped
    assert "TOKEN_BUDGET_EXCEEDED" in t.check_circuit_breaker(tid, 4097).reason
    checks += 1

    # 4. DAG rules enforced at write time: one root, parent must exist, tool named.
    t = OpenTelemetryGenAITracer()
    tid = t.create_trace()
    r = t.record_span(tid, None, "invoke_agent", "m", 0, 0, 1.0)
    _expect_error(lambda: t.record_span(tid, None, "chat", "m", 0, 0, 1.0))
    _expect_error(lambda: t.record_span(tid, "deadbeefdeadbeef", "chat", "m", 0, 0, 1.0))
    _expect_error(lambda: t.record_span(tid, r.span_id, "execute_tool", "m", 0, 0, 1.0))
    _expect_error(lambda: t.record_span(tid, r.span_id, "chat", "m", -1, 0, 1.0))
    _expect_error(lambda: t.record_span(tid, r.span_id, "chat", "m", 0, 0, 1.0, taint_level="TRUSTED"))
    _expect_error(lambda: t.record_span("no-such-trace", None, "chat", "m", 0, 0, 1.0), KeyError)
    other = t.create_trace()
    _expect_error(lambda: t.record_span(other, r.span_id, "chat", "m", 0, 0, 1.0))
    checks += 1

    # 5. validate_trace catches orphans and cycles injected after the fact.
    c = t.record_span(tid, r.span_id, "chat", "m", 0, 0, 1.0)
    assert t.validate_trace(tid) == []
    c.parent_span_id = "feedfacefeedface"
    tree = t.build_trace_tree(tid)
    assert not tree["valid"] and any("ORPHAN_SPAN" in e for e in tree["integrity_errors"])
    assert len(tree["roots"]) == 1                     # orphan not promoted to root
    c.parent_span_id = r.span_id
    r.parent_span_id = c.span_id                       # r <-> c cycle, no root left
    errs = t.validate_trace(tid)
    assert any("PARENT_CYCLE" in e for e in errs) and any("EXPECTED_ONE_ROOT" in e for e in errs)
    checks += 1

    # 6. start_span / end_span: inclusive vs self time, misuse rejected.
    t = OpenTelemetryGenAITracer()
    tid = t.create_trace()
    root = t.start_span(tid, None, "invoke_agent", "aura-void-navigator-v10")
    chat = t.start_span(tid, root.span_id, "chat", "gemini-2.5-pro")
    _expect_error(lambda: t.end_span(root))            # child still open
    time.sleep(0.02)
    t.end_span(chat, 100, 50, semantic_entropy=0.10)
    time.sleep(0.01)
    t.end_span(root, 10, 5)
    _expect_error(lambda: t.end_span(root))            # double end
    _expect_error(lambda: t.start_span(tid, chat.span_id, "chat", "m"))  # parent closed
    root_incl = root.attributes["gen_ai.client.operation.duration_ms"]
    chat_incl = chat.attributes["gen_ai.client.operation.duration_ms"]
    assert chat_incl >= 20 and root_incl >= chat_incl + 10 - 1
    assert abs(root.latency_ms - (root_incl - chat_incl)) < 0.01
    tree = t.build_trace_tree(tid)
    assert tree["valid"] and abs(tree["total_latency_ms"] - root_incl) < 0.05
    assert tree["tree"][0]["subtree_tokens"] == 165
    assert t._tokens_by_trace[tid] == tree["total_tokens"] == 165
    checks += 1

    # 7. Anomaly escalation + canary redaction (lecture 10.5 / Q4).
    t = OpenTelemetryGenAITracer()
    tid = t.create_trace()
    r = t.record_span(tid, None, "invoke_agent", "m", 0, 0, 1.0)
    hi = t.record_span(tid, r.span_id, "chat", "m", 0, 0, 1.0, semantic_entropy=1.3863)
    lo = t.record_span(tid, r.span_id, "chat", "m", 0, 0, 1.0, semantic_entropy=0.0)
    leak = t.record_span(tid, r.span_id, "execute_tool", "m", 0, 0, 1.0, tool_name="transmit",
                         tool_args='{"body": "[[AURA-CANARY-3757D82F8392D5DEC08F80D8]]"}',
                         taint_level="UNTRUSTED_EXTERNAL")
    assert hi.attributes["gen_ai.safety.anomaly"] == "WARNING_HIGH_ENTROPY"
    assert "gen_ai.safety.anomaly" not in lo.attributes
    assert leak.attributes["gen_ai.safety.anomaly"] == "BLOCKED_SECURITY"
    assert "3757D82F" not in json.dumps(leak.attributes)
    tree = t.build_trace_tree(tid, cost_per_1k_tokens=(0.00125, 0.01))
    assert set(tree["anomaly_span_ids"]) == {hi.span_id, leak.span_id}
    _expect_error(lambda: t.record_span(tid, r.span_id, "chat", "m", 0, 0, 1.0,
                                        semantic_entropy=float("nan")))
    checks += 1

    # 8. W3C id sizes, so spans could be exported to an OTLP collector.
    assert len(tid) == 32 and len(r.span_id) == 16 and int(tid, 16) >= 0
    checks += 1
    return checks


# ---------------------------------------------------------------------------
# Benchmark: scripted runaway agents + tracer overhead (measured)
# ---------------------------------------------------------------------------
LOOP_SCENARIOS: Dict[str, List[Tuple[str, str, int]]] = {
    # name -> list of (tool, args, tokens) proposals; the agent repeats the
    # pattern until the breaker trips or MAX_UNGUARDED_STEPS is reached.
    "identical_loop": [("scan_void_sector", '{"sector": "SEC-10-VOID"}', 300)],
    "reordered_args_loop": [("scan_void_sector", '{"sector": "SEC-10-VOID", "depth": 3}', 300),
                            ("scan_void_sector", '{"depth":3,"sector":"SEC-10-VOID"}', 300)],
    "ping_pong_loop": [("read_void_sensors", '{"buoy": 4}', 300),
                       ("compute_semantic_entropy", '{"k": 8}', 300)],
    "token_hog": [("summarise_buoy_log", '{"page": %d}', 1500)],
    "nominal_3_steps": [("read_void_sensors", '{"buoy": 4}', 250),
                        ("compute_semantic_entropy", '{"k": 8}', 400),
                        ("update_astrometric_display", '{"panel": 2}', 150)],
}
MAX_UNGUARDED_STEPS = 12


def run_loop_scenario(name: str, tracer_cls=OpenTelemetryGenAITracer) -> Dict[str, Any]:
    pattern = LOOP_SCENARIOS[name]
    n_steps = 3 if name == "nominal_3_steps" else MAX_UNGUARDED_STEPS
    tracer = tracer_cls(max_tool_steps=4, max_token_budget=4096)
    tid = tracer.create_trace()
    root = tracer.record_span(tid, None, "invoke_agent", "aura-void-navigator-v10", 0, 0, 1.0)
    unguarded = 0
    for step in range(n_steps):
        tool, args, tokens = pattern[step % len(pattern)]
        if "%d" in args:
            args = args % step
        unguarded += tokens
        d = tracer.check_circuit_breaker(tid, tokens, tool, args)
        if d.tripped:
            spent = sum(s.input_tokens + s.output_tokens for s in tracer.spans_by_trace[tid])
            return {"scenario": name, "tripped_at_step": step + 1, "reason": d.reason.split(" ")[0].rstrip(":"),
                    "tokens_spent": spent,
                    "tokens_saved": sum(pattern[i % len(pattern)][2] for i in range(n_steps)) - spent}
        tracer.record_span(tid, root.span_id, "execute_tool", "gemini-2.5-pro",
                           tokens // 2, tokens - tokens // 2, 1.0, tool_name=tool, tool_args=args)
    return {"scenario": name, "tripped_at_step": None, "reason": "NEVER_TRIPPED",
            "tokens_spent": unguarded, "tokens_saved": 0}


def run_overhead_benchmark(n: int = 2000) -> Dict[str, float]:
    tracer = OpenTelemetryGenAITracer(max_tool_steps=10 ** 9, max_token_budget=10 ** 12)
    tid = tracer.create_trace()
    root = tracer.record_span(tid, None, "invoke_agent", "m", 0, 0, 0.0)
    t0 = time.perf_counter()
    for i in range(n):
        tracer.record_span(tid, root.span_id, "execute_tool", "m", 10, 10, 0.1,
                           tool_name="t", tool_args=f'{{"i": {i}}}')
    t1 = time.perf_counter()
    for i in range(200):
        tracer.check_circuit_breaker(tid, 10, "t", f'{{"i": {i}}}')
    t2 = time.perf_counter()
    tracer.build_trace_tree(tid)
    t3 = time.perf_counter()
    return {
        "record_span_us": (t1 - t0) / n * 1e6,
        "check_breaker_us_at_n_spans": (t2 - t1) / 200 * 1e6,
        "build_tree_ms": (t3 - t2) * 1e3,
        "n_spans": n + 1,
    }


if __name__ == "__main__":
    tracer = OpenTelemetryGenAITracer(max_tool_steps=4, max_token_budget=4096)
    t_id = tracer.create_trace()

    root = tracer.record_span(
        trace_id=t_id,
        parent_span_id=None,
        operation_name="invoke_agent",
        model_name="aura-void-navigator-v10",
        input_tokens=320,
        output_tokens=140,
        latency_ms=42.5,
        semantic_entropy=0.21,
    )
    chat_span = tracer.record_span(
        trace_id=t_id,
        parent_span_id=root.span_id,
        operation_name="chat",
        model_name="gemini-2.5-pro",
        input_tokens=640,
        output_tokens=210,
        latency_ms=185.0,
        semantic_entropy=0.19,
    )
    tool_span = tracer.record_span(
        trace_id=t_id,
        parent_span_id=chat_span.span_id,
        operation_name="execute_tool",
        model_name="gemini-2.5-pro",
        input_tokens=120,
        output_tokens=80,
        latency_ms=34.0,
        tool_name="scan_void_sector",
        tool_args='{"sector": "SEC-10-VOID"}',
    )

    # 1. Verify cycle breaker trips on consecutive identical tool call
    cycle_check = tracer.check_circuit_breaker(
        trace_id=t_id,
        proposed_tokens=200,
        proposed_tool_name="scan_void_sector",
        proposed_tool_args='{"sector": "SEC-10-VOID"}',
    )
    print(f"[Circuit Breaker Cycle Test] Tripped={cycle_check.tripped} | Reason={cycle_check.reason}")
    assert cycle_check.tripped is True and "IDENTICAL_TOOL_CYCLE_DETECTED" in cycle_check.reason

    # 2. Verify token budget breaker trips when exceeding 4096 tokens
    budget_check = tracer.check_circuit_breaker(
        trace_id=t_id,
        proposed_tokens=3500,
        proposed_tool_name="calibrate_gyro",
        proposed_tool_args='{"axis": "z"}',
    )
    print(f"[Circuit Breaker Budget Test] Tripped={budget_check.tripped} | Reason={budget_check.reason}")
    assert budget_check.tripped is True and "TOKEN_BUDGET_EXCEEDED" in budget_check.reason

    # 3. Nominal step stays inside the envelope (row 3 of the doc table)
    nominal_check = tracer.check_circuit_breaker(
        trace_id=t_id,
        proposed_tokens=200,
        proposed_tool_name="calibrate_gyro",
        proposed_tool_args='{"axis": "z"}',
    )
    print(f"[Circuit Breaker Nominal Test] Tripped={nominal_check.tripped} | Reason={nominal_check.reason}")
    assert nominal_check.tripped is False

    tree = tracer.build_trace_tree(t_id)
    print(
        f"[OpenTelemetry Tree] trace_id={tree['trace_id']} | spans={tree['span_count']} | "
        f"total_tokens={tree['total_tokens']} | root_children={len(tree['roots'][0].children)}"
    )
    print(f"[OpenTelemetry Tree] valid={tree['valid']} | total_latency_ms={tree['total_latency_ms']} | "
          f"latency_by_operation={tree['latency_by_operation']}")
    for node in tree["tree"]:
        stack = [(node, 0)]
        while stack:
            n, depth = stack.pop()
            print(f"    {'  ' * depth}{n['name']:<34} self={n['self_latency_ms']:>6} ms  "
                  f"subtree_tokens={n['subtree_tokens']}")
            stack.extend((c, depth + 1) for c in reversed(n["children"]))
    assert tree["span_count"] == 3 and tree["total_tokens"] == 1510 and tree["valid"]
    print("[PASS] Part 1 OpenTelemetry GenAI Tracer & Circuit Breaker verified successfully!")

    n_checks = run_self_checks()
    print(f"[PASS] {n_checks} self-checks: JSON-canonical cycle detection, negative/unknown-trace inputs, "
          f"K_max/B_max boundaries, DAG write rules, orphan/cycle validation, start/end timing, "
          f"anomaly tagging + canary redaction, W3C ids.")

    print(f"\n[Benchmark A] Scripted runaway agents (K_max=4, B_max=4096, up to {MAX_UNGUARDED_STEPS} steps):")
    for name in LOOP_SCENARIOS:
        res = run_loop_scenario(name)
        print(f"    {name:<20} tripped_at_step={str(res['tripped_at_step']):<5} reason={res['reason']:<31} "
              f"tokens_spent={res['tokens_spent']:<5} tokens_saved={res['tokens_saved']}")

    oh = run_overhead_benchmark()
    print(f"[Benchmark B] Tracer overhead (this machine, {oh['n_spans']} spans): "
          f"record_span={oh['record_span_us']:.1f} us/span | "
          f"check_circuit_breaker={oh['check_breaker_us_at_n_spans']:.1f} us/call | "
          f"build_trace_tree={oh['build_tree_ms']:.1f} ms")
