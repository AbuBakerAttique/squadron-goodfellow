"""
USSE Noosphere — Mission 11 (SEC-11-M31: Andromeda Galaxy Core)
Station Role 1: Systems Architect
Deliverable: swarm_state_graph_architect.py
Officer: Abdul Jalil Memon - Squadron Goodfellow

AI assistance: Claude completed the starter, wrote the self-checks and the
concurrency / tau_sync benchmark (author review not yet recorded; edit this
line after you have reviewed the code).
Run: python swarm_state_graph_architect.py   (verification + self-checks + benchmark)

Briefing requirements covered
-----------------------------
1. Reducer channels OVERWRITE, APPEND_LIST, SUM_NUMERIC and MAX_CONFIDENCE
   (apply_reduction), so parallel branches merge instead of clobbering.
2. Sequential edges, conditional routers and parallel fan-out / gather groups
   (execute_graph), with a hard max_steps breaker against runaway cycles.
3. Agentic Amdahl speedup S = T_seq / T_crit, where a parallel stage costs
   sum(latency) sequentially and max(latency) on the critical path.

Defects fixed in the starter (each has a self-check below)
----------------------------------------------------------
1. Two parallel workers writing the same OVERWRITE key silently lost one
   update (last writer won). This is the lost-update the lecture (11.3) warns
   about. A parallel stage now raises CONCURRENT_OVERWRITE_CONFLICT, as
   LangGraph does for a LastValue channel written twice in one step. Give the
   key an aggregating reducer if several workers must write it.
2. Handlers received a shallow copy of the state, so a worker could append to
   a shared list in place, bypassing the reducer and leaking into the state
   its sibling workers read. Handlers now get a deep copy.
3. A NaN confidence won MAX_CONFIDENCE and could never be replaced, and
   SUM_NUMERIC accepted True as 1 and failed with a raw TypeError on strings.
   Both channels now reject non-finite or non-numeric values.
4. An unknown route target, a handler returning a non-dict, or a negative
   latency produced a raw KeyError / AttributeError or a wrong speedup.
   validate() checks the wiring before a run, and each bad case raises
   ValueError with the node name.

Additions from the lecture (11.1)
---------------------------------
* add_parallel_group(..., sync_overhead_ms) charges the orchestration cost
  tau_sync of a fan-out (decomposition, serialisation, gather) to the critical
  path, and agentic_amdahl_speedup(p, N, tau_sync) evaluates the closed form
      S(N) = T_seq / ((1 - p) T_seq + p T_seq / N + tau_sync(N)).
  The benchmark shows where S drops below 1 (the swarm is slower than one agent).
* communication_edges() gives the channel count of a full mesh, N(N-1)/2,
  against N-1 for a star or tree.
* execute_graph(..., concurrent=True) runs the workers of a fan-out on
  threads. Deltas are still merged in the declared worker order after the
  barrier, so the final state does not depend on which worker finished first.

Conventions and limits
----------------------
* Latencies are simulated numbers given per node; nothing calls an LLM. With
  concurrent=True the benchmark makes each handler sleep for its latency, so
  the measured wall-clock time is real but the work is not.
* MAX_CONFIDENCE ties keep the earlier value (declared worker order).
* Fan-out is one level deep: a worker runs exactly once and its own edges or
  groups would be ignored, so validate() rejects a worker that has any.
* One outgoing edge, router or parallel group per node (as in the starter).
"""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import dataclass, field
import enum
import math
import numbers
import time
from typing import Any, Callable, Dict, List, Optional, Tuple


class ReducerMode(enum.Enum):
    OVERWRITE = 1       # Last-writer-wins scalar state channel
    APPEND_LIST = 2     # Associative list concatenation across concurrent workers
    SUM_NUMERIC = 3     # Commutative numeric accumulation (e.g., token/cost counters)
    MAX_CONFIDENCE = 4  # Selects (confidence, payload) tuple with highest confidence


@dataclass
class AgentNode:
    name: str
    handler: Callable[[Dict[str, Any]], Dict[str, Any]]
    simulated_latency_ms: float
    input_tokens: int = 0
    output_tokens: int = 0


@dataclass
class ParallelGroup:
    source: str
    workers: List[str]
    gather_target: str
    sync_overhead_ms: float = 0.0


@dataclass
class ExecutionReport:
    visited_order: List[str]
    step_count: int
    total_tokens: int
    sequential_latency_ms: float
    critical_path_latency_ms: float
    amdahl_speedup: float
    final_state: Dict[str, Any]
    wall_clock_ms: float = 0.0


def _is_real_number(value: Any) -> bool:
    return isinstance(value, numbers.Real) and not isinstance(value, bool)


def communication_edges(n_agents: int, topology: str) -> int:
    """Channels needed by N agents: full mesh N(N-1)/2, star or tree N-1."""
    if n_agents < 1:
        raise ValueError("n_agents must be >= 1.")
    if topology == "mesh":
        return n_agents * (n_agents - 1) // 2
    if topology in ("star", "tree"):
        return n_agents - 1
    raise ValueError(f"Unknown topology '{topology}' (use mesh, star or tree).")


def agentic_amdahl_speedup(
    p: float, n_workers: int, tau_sync_ms: float, t_seq_ms: float
) -> float:
    """Lecture 11.1: S(N) = T_seq / ((1 - p) T_seq + p T_seq / N + tau_sync(N))."""
    if not (0.0 <= p <= 1.0):
        raise ValueError("p must lie in [0, 1].")
    if n_workers < 1:
        raise ValueError("n_workers must be >= 1.")
    if tau_sync_ms < 0 or t_seq_ms <= 0:
        raise ValueError("tau_sync_ms must be >= 0 and t_seq_ms > 0.")
    t_par = (1.0 - p) * t_seq_ms + p * t_seq_ms / n_workers + tau_sync_ms
    return round(t_seq_ms / t_par, 4)


class SwarmStateGraph:
    """
    LangGraph / Google ADK 2.0–inspired Hybrid State-Graph Engine supporting:
    - Deterministic state-channel reducers (OVERWRITE, APPEND_LIST, SUM_NUMERIC, MAX_CONFIDENCE)
    - Sequential edges, conditional router predicates, and parallel fan-out/gather groups
    - Hard max_steps circuit breaker against runaway cyclic transitions
    - Critical-path wall-clock latency T_crit and Agentic Amdahl speedup S = T_seq / T_crit
    """

    def __init__(self, max_steps: int = 20):
        if max_steps < 1:
            raise ValueError("max_steps must be >= 1.")
        self.max_steps = max_steps
        self.nodes: Dict[str, AgentNode] = {}
        self.state: Dict[str, Any] = {}
        self.reducers: Dict[str, ReducerMode] = {}
        self.edges: Dict[str, str] = {}
        self.conditional_routers: Dict[str, Callable[[Dict[str, Any]], Optional[str]]] = {}
        self.parallel_groups: Dict[str, ParallelGroup] = {}

    def set_reducer(self, key: str, mode: ReducerMode) -> None:
        if not isinstance(mode, ReducerMode):
            raise ValueError(f"Reducer for '{key}' must be a ReducerMode.")
        self.reducers[key] = mode

    def add_node(self, node: AgentNode) -> None:
        if not node.name:
            raise ValueError("Node name must be non-empty.")
        if not _is_real_number(node.simulated_latency_ms) or not math.isfinite(
            node.simulated_latency_ms
        ) or node.simulated_latency_ms < 0:
            raise ValueError(
                f"Node '{node.name}' needs a finite latency >= 0, got {node.simulated_latency_ms!r}."
            )
        if node.input_tokens < 0 or node.output_tokens < 0:
            raise ValueError(f"Node '{node.name}' has negative token counts.")
        self.nodes[node.name] = node

    def add_edge(self, source: str, target: str) -> None:
        self.edges[source] = target

    def add_conditional_edges(
        self, source: str, router_fn: Callable[[Dict[str, Any]], Optional[str]]
    ) -> None:
        self.conditional_routers[source] = router_fn

    def add_parallel_group(
        self,
        source: str,
        worker_names: List[str],
        gather_target: str,
        sync_overhead_ms: float = 0.0,
    ) -> None:
        if not worker_names:
            raise ValueError(f"Parallel group from '{source}' needs at least one worker.")
        if len(set(worker_names)) != len(worker_names):
            raise ValueError(f"Parallel group from '{source}' lists a worker twice.")
        if not _is_real_number(sync_overhead_ms) or sync_overhead_ms < 0:
            raise ValueError("sync_overhead_ms must be a number >= 0.")
        self.parallel_groups[source] = ParallelGroup(
            source=source,
            workers=list(worker_names),
            gather_target=gather_target,
            sync_overhead_ms=float(sync_overhead_ms),
        )

    def validate(self) -> None:
        """Checks that every edge, group and worker names a registered node."""
        missing: List[str] = []
        for src, dst in self.edges.items():
            missing += [n for n in (src, dst) if n not in self.nodes]
        for src in self.conditional_routers:
            if src not in self.nodes:
                missing.append(src)
        all_workers = set()
        for group in self.parallel_groups.values():
            missing += [
                n for n in [group.source, group.gather_target, *group.workers]
                if n not in self.nodes
            ]
            all_workers.update(group.workers)
        if missing:
            raise ValueError(f"UNKNOWN_NODE: {sorted(set(missing))} not registered.")
        nested = sorted(
            w for w in all_workers
            if w in self.edges or w in self.conditional_routers or w in self.parallel_groups
        )
        if nested:
            raise ValueError(
                f"NESTED_FANOUT_UNSUPPORTED: workers {nested} have outgoing edges that would be ignored."
            )

    def apply_reduction(self, key: str, value: Any) -> None:
        """
        Applies the configured channel reducer for `key` so concurrent parallel
        branches never clobber shared state updates.
        """
        mode = self.reducers.get(key, ReducerMode.OVERWRITE)

        if mode == ReducerMode.OVERWRITE:
            self.state[key] = deepcopy(value)
        elif mode == ReducerMode.APPEND_LIST:
            existing = list(self.state.get(key, []))
            if isinstance(value, list):
                existing.extend(deepcopy(value))
            else:
                existing.append(deepcopy(value))
            self.state[key] = existing
        elif mode == ReducerMode.SUM_NUMERIC:
            if not _is_real_number(value) or not math.isfinite(value):
                raise ValueError(
                    f"SUM_NUMERIC reducer for '{key}' needs a finite number, got {value!r}."
                )
            current = self.state.get(key, 0)
            self.state[key] = current + value
        elif mode == ReducerMode.MAX_CONFIDENCE:
            # Expects (confidence_float, candidate_payload)
            if not isinstance(value, tuple) or len(value) != 2:
                raise ValueError(
                    f"MAX_CONFIDENCE reducer for '{key}' expects a (confidence, payload) tuple."
                )
            if not _is_real_number(value[0]) or not math.isfinite(value[0]):
                raise ValueError(
                    f"MAX_CONFIDENCE reducer for '{key}' needs a finite confidence, got {value[0]!r}."
                )
            current_best: Optional[Tuple[float, Any]] = self.state.get(key)
            if current_best is None or float(value[0]) > float(current_best[0]):
                self.state[key] = deepcopy(value)

    def merge_delta(self, delta: Dict[str, Any]) -> None:
        for k, v in delta.items():
            self.apply_reduction(k, v)

    def calculate_amdahl_speedup(
        self, seq_nodes: List[str], parallel_branch: List[str]
    ) -> float:
        """
        Computes Agentic Amdahl Speedup:
          T_seq  = sum(latency of seq_nodes) + sum(latency of parallel_branch)
          T_crit = sum(latency of seq_nodes) + max(latency of parallel_branch)
          S      = T_seq / T_crit
        """
        unknown = [n for n in [*seq_nodes, *parallel_branch] if n not in self.nodes]
        if unknown:
            raise ValueError(f"UNKNOWN_NODE: {unknown} not registered.")
        t_coord = sum(self.nodes[n].simulated_latency_ms for n in seq_nodes)
        if not parallel_branch:
            return 1.0
        worker_latencies = [
            self.nodes[w].simulated_latency_ms for w in parallel_branch
        ]
        t_seq = t_coord + sum(worker_latencies)
        t_crit = t_coord + max(worker_latencies)
        return round(t_seq / t_crit, 4) if t_crit > 0 else 1.0

    def _run_handler(self, node: AgentNode, view: Dict[str, Any]) -> Dict[str, Any]:
        delta = node.handler(view)
        if delta is None:
            return {}
        if not isinstance(delta, dict):
            raise ValueError(
                f"Node '{node.name}' returned {type(delta).__name__}; handlers must return a dict delta."
            )
        return delta

    def _merge_parallel(self, group: ParallelGroup, deltas: List[Dict[str, Any]]) -> None:
        """Barrier gather: reject concurrent OVERWRITE writes, then merge in worker order."""
        writers: Dict[str, List[str]] = {}
        for w_name, delta in zip(group.workers, deltas):
            for key in delta:
                if self.reducers.get(key, ReducerMode.OVERWRITE) == ReducerMode.OVERWRITE:
                    writers.setdefault(key, []).append(w_name)
        clashes = {k: v for k, v in writers.items() if len(v) > 1}
        if clashes:
            raise ValueError(
                f"CONCURRENT_OVERWRITE_CONFLICT after fan-out from '{group.source}': {clashes}. "
                "Set an aggregating reducer for these keys."
            )
        for delta in deltas:
            self.merge_delta(delta)

    def execute_graph(
        self,
        entry_node: str,
        initial_state: Optional[Dict[str, Any]] = None,
        concurrent: bool = False,
    ) -> ExecutionReport:
        """
        Executes the state graph starting at `entry_node`, resolving parallel
        fan-out/gather groups via deterministic reducers and tracking latency/tokens.
        With concurrent=True the workers of each fan-out run on threads.
        """
        self.validate()
        if entry_node not in self.nodes:
            raise ValueError(f"UNKNOWN_NODE: entry node '{entry_node}' not registered.")
        self.state = deepcopy(dict(initial_state or {}))
        visited: List[str] = []
        steps = 0
        total_tokens = 0
        seq_latency = 0.0
        crit_latency = 0.0
        started = time.perf_counter()

        current: Optional[str] = entry_node
        while current is not None:
            steps += 1
            if steps > self.max_steps:
                raise RuntimeError(
                    f"MAX_STEPS_EXCEEDED: Graph exceeded {self.max_steps} execution transitions."
                )

            node = self.nodes[current]
            visited.append(node.name)
            self.merge_delta(self._run_handler(node, deepcopy(self.state)))

            total_tokens += node.input_tokens + node.output_tokens
            seq_latency += node.simulated_latency_ms
            crit_latency += node.simulated_latency_ms

            if current in self.parallel_groups:
                group = self.parallel_groups[current]
                if steps + len(group.workers) > self.max_steps:
                    raise RuntimeError(
                        f"MAX_STEPS_EXCEEDED during parallel group from '{current}'."
                    )
                steps += len(group.workers)
                workers = [self.nodes[w] for w in group.workers]
                visited.extend(w.name for w in workers)
                # Every worker reads the same pre-fan-out snapshot (its own deep copy).
                if concurrent and len(workers) > 1:
                    with ThreadPoolExecutor(max_workers=len(workers)) as pool:
                        futures = [
                            pool.submit(self._run_handler, w, deepcopy(self.state))
                            for w in workers
                        ]
                        worker_deltas = [f.result() for f in futures]
                else:
                    worker_deltas = [
                        self._run_handler(w, deepcopy(self.state)) for w in workers
                    ]
                self._merge_parallel(group, worker_deltas)

                branch_latencies = [w.simulated_latency_ms for w in workers]
                total_tokens += sum(w.input_tokens + w.output_tokens for w in workers)
                seq_latency += sum(branch_latencies)
                crit_latency += max(branch_latencies) + group.sync_overhead_ms
                current = group.gather_target
            elif current in self.conditional_routers:
                nxt = self.conditional_routers[current](deepcopy(self.state))
                if nxt is not None and nxt not in self.nodes:
                    raise ValueError(
                        f"UNKNOWN_NODE: router of '{current}' returned unregistered node '{nxt}'."
                    )
                current = nxt
            else:
                current = self.edges.get(current)

        speedup = round(seq_latency / crit_latency, 4) if crit_latency > 0 else 1.0
        return ExecutionReport(
            visited_order=visited,
            step_count=steps,
            total_tokens=total_tokens,
            sequential_latency_ms=round(seq_latency, 2),
            critical_path_latency_ms=round(crit_latency, 2),
            amdahl_speedup=speedup,
            final_state=deepcopy(self.state),
            wall_clock_ms=round((time.perf_counter() - started) * 1000.0, 1),
        )


# ----------------------------------------------------------------------------
# Self-checks for the defects fixed above
# ----------------------------------------------------------------------------
def _expect_error(error: type, fragment: str, fn: Callable[[], Any]) -> None:
    try:
        fn()
    except error as exc:
        assert fragment in str(exc), f"expected '{fragment}' in '{exc}'"
        return
    raise AssertionError(f"expected {error.__name__} containing '{fragment}'")


def _diamond(worker_handlers: Dict[str, Callable], reducers: Dict[str, ReducerMode]) -> SwarmStateGraph:
    g = SwarmStateGraph(max_steps=10)
    for key, mode in reducers.items():
        g.set_reducer(key, mode)
    g.add_node(AgentNode("Source", lambda s: {}, 10.0))
    g.add_node(AgentNode("Gather", lambda s: {}, 10.0))
    for name, fn in worker_handlers.items():
        g.add_node(AgentNode(name, fn, 50.0))
    g.add_parallel_group("Source", list(worker_handlers), "Gather")
    return g


def run_self_checks() -> None:
    # 1. Concurrent OVERWRITE writes are rejected instead of losing one update.
    g = _diamond({"A": lambda s: {"route": "VEC-A"}, "B": lambda s: {"route": "VEC-B"}}, {})
    _expect_error(ValueError, "CONCURRENT_OVERWRITE_CONFLICT", lambda: g.execute_graph("Source"))
    # ...while one writer per OVERWRITE key, or an aggregating reducer, is fine.
    g = _diamond({"A": lambda s: {"route": ["VEC-A"]}, "B": lambda s: {"route": ["VEC-B"]}},
                 {"route": ReducerMode.APPEND_LIST})
    assert g.execute_graph("Source").final_state["route"] == ["VEC-A", "VEC-B"]

    # 2. In-place mutation of the handler's view cannot bypass the reducer.
    def sneaky(s: Dict[str, Any]) -> Dict[str, Any]:
        s["findings"].append("INJECTED")
        return {}
    g = _diamond({"A": sneaky, "B": lambda s: {"findings": "B-ok"}},
                 {"findings": ReducerMode.APPEND_LIST})
    report = g.execute_graph("Source", {"findings": ["seed"]})
    assert report.final_state["findings"] == ["seed", "B-ok"], report.final_state

    # 3. Non-finite / non-numeric reducer inputs are rejected.
    g = SwarmStateGraph()
    g.set_reducer("best", ReducerMode.MAX_CONFIDENCE)
    g.set_reducer("units", ReducerMode.SUM_NUMERIC)
    _expect_error(ValueError, "finite confidence", lambda: g.apply_reduction("best", (float("nan"), "x")))
    _expect_error(ValueError, "finite number", lambda: g.apply_reduction("units", True))
    _expect_error(ValueError, "finite number", lambda: g.apply_reduction("units", "5"))
    g.apply_reduction("best", (0.9, "first"))
    g.apply_reduction("best", (0.9, "tie"))
    assert g.state["best"] == (0.9, "first")  # ties keep the earlier value

    # 4. Wiring and handler errors name the node.
    g = SwarmStateGraph()
    g.add_node(AgentNode("S", lambda s: {}, 1.0))
    g.add_conditional_edges("S", lambda s: "Ghost")
    _expect_error(ValueError, "'Ghost'", lambda: g.execute_graph("S"))
    g = SwarmStateGraph()
    g.add_node(AgentNode("S", lambda s: "not a dict", 1.0))
    _expect_error(ValueError, "'S' returned str", lambda: g.execute_graph("S"))
    g.add_edge("S", "Missing")
    _expect_error(ValueError, "UNKNOWN_NODE", lambda: g.execute_graph("S"))
    _expect_error(ValueError, "latency", lambda: SwarmStateGraph().add_node(AgentNode("N", lambda s: {}, -5.0)))
    _expect_error(ValueError, "at least one worker", lambda: SwarmStateGraph().add_parallel_group("S", [], "G"))
    g = _diamond({"A": lambda s: {}, "B": lambda s: {}}, {})
    g.add_edge("A", "Gather")
    _expect_error(ValueError, "NESTED_FANOUT_UNSUPPORTED", lambda: g.execute_graph("Source"))

    # 5. A self-loop trips max_steps; a bounded generator-critic loop halts.
    g = SwarmStateGraph(max_steps=5)
    g.add_node(AgentNode("Loop", lambda s: {}, 1.0))
    g.add_edge("Loop", "Loop")
    _expect_error(RuntimeError, "MAX_STEPS_EXCEEDED", lambda: g.execute_graph("Loop"))
    g = SwarmStateGraph(max_steps=10)
    g.set_reducer("round", ReducerMode.SUM_NUMERIC)
    g.add_node(AgentNode("Generator", lambda s: {"round": 1}, 1.0))
    g.add_node(AgentNode("Verifier", lambda s: {"clean": s["round"] >= 3}, 1.0))
    g.add_edge("Generator", "Verifier")
    g.add_conditional_edges("Verifier", lambda s: None if s["clean"] else "Generator")
    assert g.execute_graph("Generator").visited_order.count("Generator") == 3

    # 6. Closed-form Amdahl and edge counts from lecture 11.1.
    assert agentic_amdahl_speedup(1.0, 4, 0.0, 1000.0) == 4.0
    assert agentic_amdahl_speedup(0.0, 4, 100.0, 1000.0) < 1.0
    assert communication_edges(10, "mesh") == 45 and communication_edges(10, "star") == 9

    print("[PASS] Self-checks: overwrite conflict, deep-copy isolation, reducer input "
          "validation, wiring errors, loop bounds, closed-form Amdahl.")


# ----------------------------------------------------------------------------
# Benchmark: real concurrent execution and the tau_sync crossover
# ----------------------------------------------------------------------------
def _sleeping(latency_ms: float, delta: Dict[str, Any]) -> Callable[[Dict[str, Any]], Dict[str, Any]]:
    def handler(_: Dict[str, Any]) -> Dict[str, Any]:
        time.sleep(latency_ms / 1000.0)
        return delta
    return handler


def run_benchmark() -> None:
    print("\n[Benchmark 1] Real threads, handlers sleep for their latency (ms)")
    reducers = {
        "orbital_findings": ReducerMode.APPEND_LIST,
        "compute_units": ReducerMode.SUM_NUMERIC,
        "best_vector": ReducerMode.MAX_CONFIDENCE,
    }
    workers = [
        ("Astrogation_P1", 260.0, {"orbital_findings": "P1", "compute_units": 420, "best_vector": (0.84, "VEC-P1")}),
        ("Astrogation_P2", 300.0, {"orbital_findings": "P2", "compute_units": 390, "best_vector": (0.93, "VEC-P2")}),
        ("TidalShear_Scanner", 240.0, {"orbital_findings": "M31*", "compute_units": 450, "best_vector": (0.88, "VEC-M31")}),
    ]
    finals = []
    print(f"  {'mode':<11} {'order of latencies':<20} {'T_seq':>7} {'T_crit':>7} {'S model':>8} "
          f"{'wall ms':>8} {'S real':>7}")
    for order in ([0, 1, 2], [2, 0, 1]):
        # Reordering latencies changes which worker finishes first.
        lat = [workers[i][1] for i in order]
        walls = {}
        for concurrent in (False, True):
            g = SwarmStateGraph()
            for k, m in reducers.items():
                g.set_reducer(k, m)
            g.add_node(AgentNode("Coordinator", _sleeping(120.0, {}), 120.0))
            g.add_node(AgentNode("Synthesizer", _sleeping(140.0, {}), 140.0))
            for (name, _, delta), latency in zip(workers, lat):
                g.add_node(AgentNode(name, _sleeping(latency, delta), latency))
            g.add_parallel_group("Coordinator", [w[0] for w in workers], "Synthesizer")
            rep = g.execute_graph("Coordinator", concurrent=concurrent)
            walls[concurrent] = rep.wall_clock_ms
            finals.append(rep.final_state)
            real = f"{walls[False] / rep.wall_clock_ms:.3f}" if concurrent else "-"
            print(f"  {'threads' if concurrent else 'sequential':<11} {str(lat):<20} "
                  f"{rep.sequential_latency_ms:>7} {rep.critical_path_latency_ms:>7} "
                  f"{rep.amdahl_speedup:>8} {rep.wall_clock_ms:>8} {real:>7}")
    assert all(f == finals[0] for f in finals), "final state depends on completion order"
    print(f"  Final state identical in all 4 runs: {finals[0]}")

    print("\n[Benchmark 2] Closed-form S(N) with T_seq = 1000 ms, N = 4 workers")
    taus = [0, 100, 250, 500]
    print("  p      " + "".join(f"tau={t}ms".ljust(11) for t in taus))
    for p in (0.9, 0.6, 0.3, 0.0):
        cells = "".join(f"{agentic_amdahl_speedup(p, 4, t, 1000.0):<11.4f}" for t in taus)
        print(f"  {p:<6} {cells}")
    print("  S < 1 means the swarm is slower than one agent.")

    print("\n[Benchmark 3] Same graph with a per-fan-out tau_sync charged to T_crit")
    for tau in (0.0, 200.0, 500.0, 600.0):
        g = SwarmStateGraph()
        g.set_reducer("units", ReducerMode.SUM_NUMERIC)
        g.add_node(AgentNode("Coordinator", lambda s: {}, 120.0))
        g.add_node(AgentNode("Synthesizer", lambda s: {}, 140.0))
        for name, latency in (("W1", 260.0), ("W2", 300.0), ("W3", 240.0)):
            g.add_node(AgentNode(name, lambda s: {"units": 1}, latency))
        g.add_parallel_group("Coordinator", ["W1", "W2", "W3"], "Synthesizer", sync_overhead_ms=tau)
        rep = g.execute_graph("Coordinator")
        print(f"  tau_sync={tau:>5} ms  T_seq={rep.sequential_latency_ms}  "
              f"T_crit={rep.critical_path_latency_ms}  S={rep.amdahl_speedup}")

    print("\n[Benchmark 4] Communication channels by topology")
    for n in (4, 10, 50):
        print(f"  N={n:<3} mesh={communication_edges(n, 'mesh'):<5} star/tree={communication_edges(n, 'star')}")


if __name__ == "__main__":
    graph = SwarmStateGraph(max_steps=15)
    graph.set_reducer("mission_brief", ReducerMode.OVERWRITE)
    graph.set_reducer("orbital_findings", ReducerMode.APPEND_LIST)
    graph.set_reducer("compute_units", ReducerMode.SUM_NUMERIC)
    graph.set_reducer("best_vector", ReducerMode.MAX_CONFIDENCE)

    graph.add_node(
        AgentNode(
            name="Coordinator",
            handler=lambda s: {"mission_brief": "SEC-11-M31 Double Nucleus Transit"},
            simulated_latency_ms=120.0,
            input_tokens=180,
            output_tokens=90,
        )
    )
    graph.add_node(
        AgentNode(
            name="Astrogation_P1",
            handler=lambda s: {
                "orbital_findings": "P1 eccentric apoapsis clearance verified",
                "compute_units": 420,
                "best_vector": (0.84, "VEC-P1-OUTER"),
            },
            simulated_latency_ms=260.0,
            input_tokens=240,
            output_tokens=180,
        )
    )
    graph.add_node(
        AgentNode(
            name="Astrogation_P2",
            handler=lambda s: {
                "orbital_findings": "P2 periapsis disk crossing stable",
                "compute_units": 390,
                "best_vector": (0.93, "VEC-P2-INCLINED-38DEG"),
            },
            simulated_latency_ms=300.0,
            input_tokens=230,
            output_tokens=160,
        )
    )
    graph.add_node(
        AgentNode(
            name="TidalShear_Scanner",
            handler=lambda s: {
                "orbital_findings": "M31* relativistic tidal shear within hull tolerance",
                "compute_units": 450,
                "best_vector": (0.88, "VEC-M31-POLAR"),
            },
            simulated_latency_ms=240.0,
            input_tokens=260,
            output_tokens=190,
        )
    )
    graph.add_node(
        AgentNode(
            name="TrajectorySynthesizer",
            handler=lambda s: {
                "approved_route": s["best_vector"][1],
                "finding_count": len(s["orbital_findings"]),
            },
            simulated_latency_ms=140.0,
            input_tokens=310,
            output_tokens=120,
        )
    )

    graph.add_parallel_group(
        source="Coordinator",
        worker_names=["Astrogation_P1", "Astrogation_P2", "TidalShear_Scanner"],
        gather_target="TrajectorySynthesizer",
    )

    report = graph.execute_graph("Coordinator")
    expected_speedup = graph.calculate_amdahl_speedup(
        seq_nodes=["Coordinator", "TrajectorySynthesizer"],
        parallel_branch=["Astrogation_P1", "Astrogation_P2", "TidalShear_Scanner"],
    )

    print(
        f"[StateGraph Execution] steps={report.step_count} | tokens={report.total_tokens} | "
        f"T_seq={report.sequential_latency_ms}ms | T_crit={report.critical_path_latency_ms}ms | "
        f"Amdahl Speedup={report.amdahl_speedup}x"
    )
    print(f"[Reducer Channels] findings={len(report.final_state['orbital_findings'])} | "
          f"compute_units={report.final_state['compute_units']} | "
          f"best_vector={report.final_state['best_vector']}")

    assert len(report.final_state["orbital_findings"]) == 3
    assert report.final_state["compute_units"] == 1260
    assert report.final_state["best_vector"] == (0.93, "VEC-P2-INCLINED-38DEG")
    assert report.amdahl_speedup == expected_speedup and report.amdahl_speedup > 1.85

    # Briefing starter harness (ps11_briefing.md, Part 1).
    briefing_graph = SwarmStateGraph()
    briefing_graph.set_reducer("findings", ReducerMode.APPEND_LIST)
    briefing_graph.apply_reduction("findings", "Anomaly detected.")
    briefing_graph.apply_reduction("findings", "Signal clear.")
    assert briefing_graph.state.get("findings", []) == ["Anomaly detected.", "Signal clear."]
    print("[PASS] Architect: State Graph & Reducer Channels Confirmed.")

    run_self_checks()
    print("[PASS] Part 1 Architect: State-Graph, Parallel Reducers & Amdahl Speedup Confirmed.")
    run_benchmark()
