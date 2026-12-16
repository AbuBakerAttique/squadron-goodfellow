"""
USSE Noosphere — Mission 11 (SEC-11-M31: Andromeda Galaxy Core)
Station Role 4: Security & Ethics Sentinel
Officer: Syeda Manahil Javed
Matriculation Number: 5011937
Deliverable: deadlock_byzantine_sentinel.py
"""

from dataclasses import dataclass
import statistics
from typing import Dict, List, Optional, Tuple


WHITE = 0  # Unvisited node
GRAY = 1   # Currently being explored
BLACK = 2  # Completely explored


@dataclass
class WaitEdge:
    waiter: str
    holder: str
    priority: int = 5


@dataclass
class DeadlockResolution:
    detected_cycle: List[str]
    preempted_edge: Optional[WaitEdge]
    post_resolution_cycle: List[str]


class WaitForGraphMonitor:
    """
    Detects circular dependencies using 3-Color DFS.
    Time Complexity: O(V + E)
    Space Complexity: O(V)
    """

    def __init__(self):
        self.adj: Dict[str, List[WaitEdge]] = {}

    def add_wait_edge(self, u: str, v: str, priority: int = 5):
        self.adj.setdefault(u, []).append(
            WaitEdge(u, v, priority)
        )
        self.adj.setdefault(v, [])

    def remove_wait_edge(self, u: str, v: str):
        if u in self.adj:
            self.adj[u] = [
                edge for edge in self.adj[u]
                if edge.holder != v
            ]

    def detect_cycle(self) -> List[str]:
        color = {node: WHITE for node in self.adj}
        stack = []
        position = {}

        def dfs(u):
            color[u] = GRAY
            position[u] = len(stack)
            stack.append(u)

            for edge in self.adj[u]:
                v = edge.holder

                # A GRAY node indicates a circular dependency.
                if color[v] == GRAY:
                    return stack[position[v]:] + [v]

                if color[v] == WHITE:
                    cycle = dfs(v)
                    if cycle:
                        return cycle

                # BLACK nodes are safe shared dependencies.

            stack.pop()
            position.pop(u)
            color[u] = BLACK
            return []

        for node in self.adj:
            if color[node] == WHITE:
                cycle = dfs(node)
                if cycle:
                    return cycle

        return []


class SupervisorDeadlockArbiter:
    """
    Resolves deadlocks by removing the lowest-priority
    waiting edge with deterministic alphabetical tie-breaking.
    """

    @staticmethod
    def resolve_deadlock(
        monitor: WaitForGraphMonitor
    ) -> DeadlockResolution:

        cycle = monitor.detect_cycle()

        if not cycle:
            return DeadlockResolution([], None, [])

        cycle_edges = []

        for i in range(len(cycle) - 1):
            u = cycle[i]
            v = cycle[i + 1]

            for edge in monitor.adj[u]:
                if edge.holder == v:
                    cycle_edges.append(edge)

        victim = min(
            cycle_edges,
            key=lambda e: (e.priority, e.waiter, e.holder)
        )

        monitor.adj[victim.waiter].remove(victim)

        remaining_cycle = monitor.detect_cycle()

        return DeadlockResolution(
            detected_cycle=cycle,
            preempted_edge=victim,
            post_resolution_cycle=remaining_cycle
        )


class ByzantineSwarmFirewall:
    """
    Detects abnormal telemetry using Median Absolute
    Deviation (MAD) and enforces a swarm-wide token budget.
    """

    def __init__(
        self,
        z_threshold: float = 3.5,
        max_swarm_tokens: int = 16000
    ):
        self.z_threshold = z_threshold
        self.max_swarm_tokens = max_swarm_tokens
        self.cumulative_tokens = 0

    def check_z_score(
        self,
        telemetry_val: float,
        median: float,
        mad: float
    ) -> bool:

        effective_mad = max(mad, 1e-6)

        modified_z = (
            0.6745 * abs(telemetry_val - median)
            / effective_mad
        )

        return modified_z > self.z_threshold

    def filter_byzantine_telemetry(
        self,
        readings: Dict[str, float]
    ) -> Tuple[Dict[str, float], List[str]]:

        if not readings:
            return {}, []

        values = list(readings.values())

        median_value = statistics.median(values)

        mad = statistics.median(
            [abs(value - median_value) for value in values]
        )

        trusted = {}
        quarantined = []

        for agent_id, value in readings.items():

            if self.check_z_score(value, median_value, mad):
                quarantined.append(agent_id)
            else:
                trusted[agent_id] = value

        return trusted, quarantined

    def record_and_check_budget(self, step_tokens: int) -> bool:

        if step_tokens < 0:
            raise ValueError("Token count cannot be negative.")

        self.cumulative_tokens += step_tokens

        return self.cumulative_tokens > self.max_swarm_tokens


if __name__ == "__main__":

    # Test 1: Diamond DAG without false positives

    diamond = WaitForGraphMonitor()

    diamond.add_wait_edge("Root", "BranchA")
    diamond.add_wait_edge("Root", "BranchB")
    diamond.add_wait_edge("BranchA", "MergeSink")
    diamond.add_wait_edge("BranchB", "MergeSink")

    assert diamond.detect_cycle() == []

    print("[PASS] Diamond DAG: No false positives detected.")


    # Test 2: Ship Anomaly 11 - Circular Wait Detection

    anomaly11 = WaitForGraphMonitor()

    anomaly11.add_wait_edge(
        "Astrogation", "ProtocolValidator", priority=9
    )

    anomaly11.add_wait_edge(
        "ProtocolValidator", "PayloadBuilder", priority=7
    )

    anomaly11.add_wait_edge(
        "PayloadBuilder", "Astrogation", priority=2
    )

    resolution = SupervisorDeadlockArbiter.resolve_deadlock(
        anomaly11
    )

    print("[Detected Cycle]", resolution.detected_cycle)

    print(
        "[Preempted Edge]",
        resolution.preempted_edge.waiter,
        "->",
        resolution.preempted_edge.holder
    )

    print("[Remaining Cycle]", resolution.post_resolution_cycle)

    assert len(resolution.detected_cycle) == 4
    assert resolution.preempted_edge.waiter == "PayloadBuilder"
    assert resolution.post_resolution_cycle == []

    print("[PASS] Ship Anomaly 11 successfully resolved.")


    # Test 3: Byzantine Telemetry Detection

    firewall = ByzantineSwarmFirewall(
        z_threshold=3.5,
        max_swarm_tokens=10000
    )

    sensor_reports = {
        "Probe_Alpha": -301.2,
        "Probe_Beta": -300.8,
        "Probe_Gamma": -301.5,
        "Probe_Delta": -300.9,
        "Rogue_Spoofer": 999.0
    }

    clean, quarantined = firewall.filter_byzantine_telemetry(
        sensor_reports
    )

    print("[Trusted Agents]", list(clean.keys()))
    print("[Quarantined Agents]", quarantined)

    assert quarantined == ["Rogue_Spoofer"]
    assert "Rogue_Spoofer" not in clean

    print("[PASS] Byzantine telemetry successfully quarantined.")


    # Test 4: Swarm Token Budget Circuit Breaker

    assert firewall.record_and_check_budget(6000) is False

    print("[Budget] 6000/10000 tokens - Allowed")

    assert firewall.record_and_check_budget(5500) is True

    print("[Budget] 11500/10000 tokens - Circuit Breaker Triggered")

    print("[PASS] Token budget protection verified.")

    print(
        "[PASS] Part 4 Security & Ethics Sentinel "
        "successfully completed."
    )
