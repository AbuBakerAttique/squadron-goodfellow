"""
USSE Noosphere — Mission 09 (SEC-09-LMC: Large Magellanic Cloud / Tarantula Nebula)
Station Role 1: Systems Architect
Deliverable: adaptive_rag_tpu_router.py
Officer: Abdul Jalil Memon - Squadron Goodfellow

AI assistance: Claude completed the starter, wrote the self-checks and the
routing / MaxSim-latency benchmark (author review not yet recorded; edit this
line after you have reviewed the code).
Run: python adaptive_rag_tpu_router.py     (verification + self-checks + benchmark)

Briefing requirements covered
-----------------------------
1. get_compute_device(): torch_tpu ("tpu") -> "cuda" -> "cpu", and it never
   crashes when torch_tpu is missing, broken, or has no is_available().
2. route_query(): computes a complexity score in [0, 1] from lexical features
   and picks the route ONLY from that score, as the briefing formula says:
       Route A (NO_RETRIEVAL)     score <  tau_param (0.25)
       Route B (SINGLE_STEP_RAG)  tau_param <= score < tau_agent (0.70)
       Route C (MULTI_HOP_AGENT)  score >= tau_agent
3. decompose_multi_hop_query(): ordered sub-queries (<= max_hops), and
   compare_against_static_baselines() computes TTFT / token savings against a
   static multi-hop baseline (and against naive always-retrieve RAG).
Hardware-aware sizing (lecture, Station Directive): the router sizes the
ColBERT candidate pool M from the detected device (TPU/GPU 64, CPU 16), and
calibrate_candidate_pool() can measure it on the real device instead.

Starter behaviour kept
----------------------
Same class/function names, dataclasses, route labels, cost constants and the
original harness (the 3 test queries route A / B / C with scores 0.0 / 0.65 /
1.0 and TTFT 74.2 / 189.0 / 499.5 ms on CPU). The briefing's spellings
AdaptiveRAGRouter and decompose_multihop_query are provided as aliases.
The score weights were chosen so that, on correctly counted features, the
threshold rule makes exactly the same route decision as the starter's if/elif
rules (checked over the whole feature grid in _self_checks).

Defects found in the starter draft and fixed (see _self_checks below)
--------------------------------------------------------------------
* Keywords were matched as substrings: "bring" and "during" contain "ring",
  so "What should I bring during the meeting?" was sent to retrieval.
  Matching now uses word boundaries.
* One entity was counted twice: "SN 1987A" hit both "sn 1987a" and "1987a",
  "SEC-09-LMC" hit both "sec-09-lmc" and "lmc". "What is the impact of
  SN 1987A?" (one entity) was therefore sent to the multi-hop loop.
  Entities are now counted once per canonical entity.
* The score did not decide the route: rules picked the route and the score was
  then clamped into that route's band (raw 0.75 was reported as 0.65). The
  route is now derived from the score with tau_param / tau_agent.
* planned_hops could disagree with sub_queries (hops=2 with 1 sub-query).
  A single-clause comparison of >= 2 entities now gets one retrieval
  sub-query per entity, and planned_hops == len(sub_queries) always.
* Sub-queries beyond max_hops were silently dropped; the overflow is now
  merged into the last hop so no part of the question is lost.
* max_hops < 1, empty and non-string queries were accepted.
* A broken torch_tpu install (any exception on import or on is_available)
  crashed the module, and so did is_available() == True without a registered
  "tpu" device string (stock torch raises in torch.device("tpu")). The probe
  now checks that the device can really be built and otherwise falls back.
* Telemetry claimed bfloat16 on GPUs without bf16 support.

Measured finding used in the design: on our CPU, bfloat16 MaxSim was 7-28x
SLOWER than float32 across our runs (bf16 matmul is emulated on this CPU). The CPU fallback therefore
stores bf16 but recommends float32 compute and a smaller candidate pool.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Literal, Optional, Sequence, Tuple
import re
import time
import torch

# Optional TorchTPU import (available on Google Colab TPU v5e-1 / Kaggle / Cloud TPU VMs).
# Any failure (not only ImportError) means "no TPU": a broken install must not crash AURA.
try:
    import torch_tpu  # type: ignore  # noqa: F401
    HAS_TORCHTPU = True
except Exception:
    HAS_TORCHTPU = False

RouteType = Literal["NO_RETRIEVAL", "SINGLE_STEP_RAG", "MULTI_HOP_AGENT"]


@dataclass
class HardwareTelemetry:
    device_type: str
    device_name: str
    dtype: str
    is_tpu_native: bool
    torch_compile_backend: str
    compute_dtype: str = ""          # dtype recommended for the MaxSim matmul itself
    candidate_pool: int = 0          # ColBERT re-ranking pool M sized for this device


@dataclass
class RoutingDecision:
    query: str
    route: RouteType
    complexity_score: float
    planned_hops: int
    sub_queries: List[str]
    estimated_ttft_ms: float
    estimated_token_cost: int
    rationale: str
    candidate_pool: int = 0                       # ColBERT pool M per retrieval hop (0 = no retrieval)
    features: Dict[str, int] = field(default_factory=dict)


# ColBERT candidate pool M per device type (lecture: M = 64 on TPU HBM; tighten on CPU).
DEFAULT_CANDIDATE_POOL = {"tpu": 64, "cuda": 64, "cpu": 16}


def _tpu_available() -> bool:
    if not HAS_TORCHTPU:
        return False
    try:
        tpu_mod = getattr(torch, "tpu", None)
        if tpu_mod is not None and hasattr(tpu_mod, "is_available"):
            if not tpu_mod.is_available():
                return False
            torch.device("tpu")           # must also be a registered device string
            return True
        torch.empty(1, device="tpu")      # torch_tpu without an is_available() helper
        return True
    except Exception:
        return False


def get_compute_device() -> torch.device:
    """
    Detects Open-Source TorchTPU ('tpu') first, then 'cuda', then 'cpu'.
    Ensures identical execution across Colab Free TPU v5e-1 and local laptops.
    """
    if _tpu_available():
        return torch.device("tpu")
    try:
        if torch.cuda.is_available():
            return torch.device("cuda")
    except Exception:
        pass
    return torch.device("cpu")


def get_hardware_telemetry() -> HardwareTelemetry:
    """Returns diagnostic telemetry for AURA Subsystem 09 hardware status."""
    dev = get_compute_device()
    if dev.type == "tpu":
        return HardwareTelemetry(
            device_type="tpu",
            device_name="Google Cloud TPU (torch_tpu OpenXLA/Pallas)",
            dtype="torch.bfloat16",
            is_tpu_native=True,
            torch_compile_backend="tpu",
            compute_dtype="torch.bfloat16",
            candidate_pool=DEFAULT_CANDIDATE_POOL["tpu"],
        )
    elif dev.type == "cuda":
        bf16 = torch.cuda.is_bf16_supported()
        half = "torch.bfloat16" if bf16 else "torch.float16"
        return HardwareTelemetry(
            device_type="cuda",
            device_name=torch.cuda.get_device_name(0),
            dtype=half,
            is_tpu_native=False,
            torch_compile_backend="inductor",
            compute_dtype=half,
            candidate_pool=DEFAULT_CANDIDATE_POOL["cuda"],
        )
    return HardwareTelemetry(
        device_type="cpu",
        device_name="Host CPU (bfloat16 Emulation Fallback)",
        dtype="torch.bfloat16",
        is_tpu_native=False,
        torch_compile_backend="eager",
        compute_dtype="torch.float32",   # measured: emulated bf16 matmul is much slower on CPU
        candidate_pool=DEFAULT_CANDIDATE_POOL["cpu"],
    )


def _kw_pattern(keyword: str) -> "re.Pattern[str]":
    return re.compile(r"(?<![\w-])" + re.escape(keyword) + r"(?![\w-])")


class AdaptiveRagTpuRouter:
    """
    Adaptive RAG Query Complexity Classifier & Execution Topology Router (Jeong et al., 2024).
    """

    MULTI_HOP_INDICATORS = (
        "compare", "contrast", "difference between", "correlate", "both",
        "how does", "impact of", "versus", "vs", "across", "reconcile",
        "before and after", "pre-collapse", "multi-hop", "and determine"
    )
    DOMAIN_ENTITY_INDICATORS = (
        "r136", "sn 1987a", "1987a", "30 doradus", "tarantula", "sanduleak",
        "sec-09-lmc", "lmc", "magellanic", "wolf-rayet", "bfloat16", "torchtpu",
        "aura", "noosphere", "neutrino", "ring"
    )
    # Canonical entities: each counts at most once, whichever alias matched.
    ENTITY_PATTERNS: Tuple[Tuple[str, str], ...] = (
        ("SN 1987A", r"(?<![\w-])(?:sn\s*)?1987a(?![\w-])"),
        ("Sanduleak -69 202", r"(?<![\w-])sanduleak(?![\w-])"),
        ("R136", r"(?<![\w-])r136\w*"),
        ("30 Doradus", r"(?<![\w-])(?:30\s*doradus|tarantula|ngc\s*2070)(?![\w-])"),
        ("LMC", r"(?<![\w-])(?:sec-09-lmc|lmc|magellanic)(?![\w-])"),
        ("Wolf-Rayet", r"(?<![\w-])wolf-rayet(?![\w-])"),
        ("bfloat16", r"(?<![\w-])bfloat16(?![\w-])"),
        ("TorchTPU", r"(?<![\w-])torch_?tpu(?![\w-])"),
        ("AURA", r"(?<![\w-])aura(?![\w-])"),
        ("Noosphere", r"(?<![\w-])noosphere(?![\w-])"),
        ("neutrino", r"(?<![\w-])neutrinos?(?![\w-])"),
        ("ring", r"(?<![\w-])rings?(?![\w-])"),
    )

    # Briefing thresholds and score weights (see _score_from_features).
    TAU_PARAM = 0.25
    TAU_AGENT = 0.70
    W_FIRST_ENTITY = 0.35
    W_EXTRA_ENTITY = 0.15      # per extra entity, at most 2
    W_RELATIONAL = 0.20        # any relational / comparative operator
    W_COMPOSITIONAL = 0.50     # relational operator AND >= 2 clauses
    W_LONG_QUESTION = 0.25     # long open question with no known entity

    # Starter cost model (unchanged): TTFT per route, x1.35 off-TPU.
    TTFT_MS = {"NO_RETRIEVAL": 55.0, "SINGLE_STEP_RAG": 140.0, "HOP": 185.0}
    TOKENS = {"NO_RETRIEVAL": 160, "SINGLE_STEP_RAG": 580, "C_BASE": 420, "HOP": 680}

    def __init__(self, max_hops: int = 3):
        if not isinstance(max_hops, int) or max_hops < 1:
            raise ValueError("max_hops must be an integer >= 1")
        self.max_hops = max_hops
        self.device = get_compute_device()
        self.candidate_pool = DEFAULT_CANDIDATE_POOL.get(self.device.type, 16)
        self._ops = [(kw, _kw_pattern(kw)) for kw in self.MULTI_HOP_INDICATORS]
        self._entities = [(name, re.compile(p)) for name, p in self.ENTITY_PATTERNS]

    # ----------------------------------------------------------------- features
    def find_entities(self, query: str) -> List[Tuple[str, str]]:
        """(canonical name, matched text) for each distinct domain entity, in query order."""
        hits = []
        for name, pat in self._entities:
            m = pat.search(query.lower())
            if m:
                hits.append((m.start(), name, query[m.start():m.end()]))
        return [(name, text) for _, name, text in sorted(hits)]

    def extract_features(self, query: str) -> Dict[str, int]:
        q_lower = query.lower().strip()
        return {
            "relational_ops": sum(1 for _, pat in self._ops if pat.search(q_lower)),
            "entities": len(self.find_entities(query)),
            "clauses": len(self.decompose_multi_hop_query(query)),
            "long_question": int("?" in q_lower and len(q_lower.split()) > 9),
        }

    @classmethod
    def _score_from_features(cls, ops: int, entities: int, clauses: int, long_question: bool) -> float:
        score = 0.0
        if entities >= 1:
            score += cls.W_FIRST_ENTITY + cls.W_EXTRA_ENTITY * min(entities - 1, 2)
        elif long_question:
            score += cls.W_LONG_QUESTION
        if ops >= 1:
            score += cls.W_RELATIONAL
            if clauses >= 2:
                score += cls.W_COMPOSITIONAL
        return round(min(1.0, score), 3)

    def complexity_score(self, query: str) -> float:
        f = self.extract_features(query)
        return self._score_from_features(f["relational_ops"], f["entities"], f["clauses"], bool(f["long_question"]))

    @classmethod
    def route_for_score(cls, score: float) -> RouteType:
        if score < cls.TAU_PARAM:
            return "NO_RETRIEVAL"
        if score < cls.TAU_AGENT:
            return "SINGLE_STEP_RAG"
        return "MULTI_HOP_AGENT"

    # ------------------------------------------------------------ decomposition
    def _bound(self, parts: List[str]) -> List[str]:
        """Keep at most max_hops parts; merge the overflow into the last hop (nothing dropped)."""
        if len(parts) <= self.max_hops:
            return parts
        head = parts[: self.max_hops - 1]
        return head + [" and ".join(parts[self.max_hops - 1:])]

    def decompose_multi_hop_query(self, query: str) -> List[str]:
        """Splits a complex multi-hop query into bounded atomic sub-queries (<= max_hops)."""
        parts = re.split(r"\b(?:and determine|and compare|while|versus|vs\.?|as well as|and how)\b", query, flags=re.IGNORECASE)
        cleaned = [p.strip(" ,?.") for p in parts if len(p.strip()) > 8]
        if len(cleaned) <= 1:
            # Fallback conjunction split
            conj_parts = [p.strip(" ,?.") for p in re.split(r"\band\b", query, flags=re.IGNORECASE) if len(p.strip()) > 10]
            if len(conj_parts) > 1:
                cleaned = conj_parts
        return self._bound(cleaned) if len(cleaned) > 1 else [query]

    def _entity_sub_queries(self, query: str) -> List[str]:
        """One retrieval hop per entity for single-clause comparisons ("Compare SN 1987A with R136")."""
        texts = [text for _, text in self.find_entities(query)]
        return self._bound([f"Retrieve evidence on {t} for: {query.strip()}" for t in texts])

    # ------------------------------------------------------------------ routing
    def route_query(self, query: str) -> RoutingDecision:
        """
        Classifies query complexity into NO_RETRIEVAL, SINGLE_STEP_RAG, or MULTI_HOP_AGENT
        and estimates latency/token cost on TorchTPU vs. standard execution.
        """
        if not isinstance(query, str):
            raise TypeError("query must be a string")
        if not query.strip():
            raise ValueError("query must not be empty")

        f = self.extract_features(query)
        score = self._score_from_features(f["relational_ops"], f["entities"], f["clauses"], bool(f["long_question"]))
        route = self.route_for_score(score)

        # Speedup factor when running on native TPU HBM
        tpu_accel = 1.0 if self.device.type == "tpu" else 1.35

        if route == "MULTI_HOP_AGENT":
            sub_qs = self.decompose_multi_hop_query(query)
            if len(sub_qs) == 1 and f["entities"] >= 2:
                sub_qs = self._entity_sub_queries(query)
            hops = len(sub_qs)
            return RoutingDecision(
                query=query,
                route=route,
                complexity_score=score,
                planned_hops=hops,
                sub_queries=sub_qs,
                estimated_ttft_ms=round(self.TTFT_MS["HOP"] * hops * tpu_accel, 1),
                estimated_token_cost=self.TOKENS["C_BASE"] + self.TOKENS["HOP"] * hops,
                rationale=(
                    f"score {score:.2f} >= tau_agent {self.TAU_AGENT}: compositional multi-hop structure "
                    f"({f['relational_ops']} relational operators, {f['entities']} domain entities, "
                    f"{f['clauses']} clauses). Routing to iterative CRAG + Self-RAG loop ({hops} hops)."
                ),
                candidate_pool=self.candidate_pool,
                features=f,
            )
        if route == "SINGLE_STEP_RAG":
            return RoutingDecision(
                query=query,
                route=route,
                complexity_score=score,
                planned_hops=1,
                sub_queries=[query],
                estimated_ttft_ms=round(self.TTFT_MS["SINGLE_STEP_RAG"] * tpu_accel, 1),
                estimated_token_cost=self.TOKENS["SINGLE_STEP_RAG"],
                rationale=(
                    f"score {score:.2f} in [{self.TAU_PARAM}, {self.TAU_AGENT}): single-hop lookup "
                    f"({f['entities']} domain entities). Routing to single-pass TorchTPU HBM ColBERT index "
                    f"(pool M={self.candidate_pool})."
                ),
                candidate_pool=self.candidate_pool,
                features=f,
            )
        return RoutingDecision(
            query=query,
            route=route,
            complexity_score=score,
            planned_hops=0,
            sub_queries=[],
            estimated_ttft_ms=round(self.TTFT_MS["NO_RETRIEVAL"] * tpu_accel, 1),
            estimated_token_cost=self.TOKENS["NO_RETRIEVAL"],
            rationale=f"score {score:.2f} < tau_param {self.TAU_PARAM}: self-contained parametric or "
                      "mathematical query; bypassing retrieval index (0 hops).",
            candidate_pool=0,
            features=f,
        )

    # ---------------------------------------------------------- cost comparison
    def compare_against_static_baselines(self, queries: Sequence[str]) -> Dict[str, object]:
        """
        Total estimated TTFT / tokens of adaptive routing vs. two static pipelines over the same
        queries: naive RAG (every query = 1 retrieval pass) and static multi-hop (every query =
        max_hops hops). Uses the same cost model as route_query().
        """
        decisions = [self.route_query(q) for q in queries]
        accel = 1.0 if self.device.type == "tpu" else 1.35
        n = len(decisions)
        adaptive_ms = sum(d.estimated_ttft_ms for d in decisions)
        adaptive_tok = sum(d.estimated_token_cost for d in decisions)
        naive_ms = n * round(self.TTFT_MS["SINGLE_STEP_RAG"] * accel, 1)
        naive_tok = n * self.TOKENS["SINGLE_STEP_RAG"]
        multi_ms = n * round(self.TTFT_MS["HOP"] * self.max_hops * accel, 1)
        multi_tok = n * (self.TOKENS["C_BASE"] + self.TOKENS["HOP"] * self.max_hops)

        def pct(base: float, new: float) -> float:
            return round(100.0 * (base - new) / base, 2) if base else 0.0

        counts = {r: sum(d.route == r for d in decisions) for r in ("NO_RETRIEVAL", "SINGLE_STEP_RAG", "MULTI_HOP_AGENT")}
        return {
            "n": n, "routes": counts,
            "adaptive_ttft_ms": round(adaptive_ms, 1), "adaptive_tokens": adaptive_tok,
            "naive_rag_ttft_ms": round(naive_ms, 1), "naive_rag_tokens": naive_tok,
            "static_multihop_ttft_ms": round(multi_ms, 1), "static_multihop_tokens": multi_tok,
            "ttft_saving_vs_multihop_pct": pct(multi_ms, adaptive_ms),
            "token_saving_vs_multihop_pct": pct(multi_tok, adaptive_tok),
            "ttft_saving_vs_naive_pct": pct(naive_ms, adaptive_ms),
            "token_saving_vs_naive_pct": pct(naive_tok, adaptive_tok),
        }

    # ---------------------------------------------------- hardware calibration
    def calibrate_candidate_pool(self, budget_ms: float = 1.0, dtype: Optional[torch.dtype] = None,
                                 pool_sizes: Sequence[int] = (8, 16, 32, 64, 128, 256)) -> Dict[int, float]:
        """Measure MaxSim latency on self.device and set candidate_pool to the largest M within budget_ms."""
        if dtype is None:
            dtype = torch.float32 if self.device.type == "cpu" else torch.bfloat16
        timings = measure_maxsim_latency(pool_sizes, dtype=dtype, device=self.device)
        fitting = [m for m, ms in timings.items() if ms <= budget_ms]
        self.candidate_pool = max(fitting) if fitting else min(pool_sizes)
        return timings


# Briefing spellings.
AdaptiveRAGRouter = AdaptiveRagTpuRouter
AdaptiveRagTpuRouter.decompose_multihop_query = AdaptiveRagTpuRouter.decompose_multi_hop_query


def measure_maxsim_latency(pool_sizes: Sequence[int], dtype: torch.dtype = torch.float32,
                           device: Optional[torch.device] = None, q_tokens: int = 32,
                           d_tokens: int = 128, dim: int = 128, repeats: int = 15) -> Dict[int, float]:
    """Median wall-clock ms of einsum('id,mjd->mij') + amax + sum over M candidate documents."""
    device = device or get_compute_device()
    gen = torch.Generator().manual_seed(0)
    out: Dict[int, float] = {}
    for m in pool_sizes:
        q = torch.nn.functional.normalize(torch.randn(q_tokens, dim, generator=gen), dim=-1).to(device, dtype)
        d = torch.nn.functional.normalize(torch.randn(m, d_tokens, dim, generator=gen), dim=-1).to(device, dtype)
        for _ in range(3):
            torch.einsum("id,mjd->mij", q, d).float().amax(-1).sum(-1)
        times = []
        for _ in range(repeats):
            start = time.perf_counter()
            scores = torch.einsum("id,mjd->mij", q, d).float().amax(-1).sum(-1)
            if device.type == "cuda":
                torch.cuda.synchronize()
            _ = scores.cpu()
            times.append((time.perf_counter() - start) * 1000.0)
        out[m] = sorted(times)[len(times) // 2]
    return out


# ==============================================================================
# Self-checks (regression tests for the defects listed in the module docstring)
# ==============================================================================
def _starter_rule(ops: int, entities: int, clauses: int, long_question: bool) -> RouteType:
    """The starter's if/elif routing rule, applied to (correctly counted) features."""
    if ops >= 1 and (entities >= 2 or clauses >= 2):
        return "MULTI_HOP_AGENT"
    if entities >= 1 or long_question:
        return "SINGLE_STEP_RAG"
    return "NO_RETRIEVAL"


def _self_checks() -> None:
    from types import SimpleNamespace
    from unittest.mock import patch

    r = AdaptiveRagTpuRouter(max_hops=3)

    # 1. Word boundaries: "bring"/"during" no longer match "ring".
    assert r.route_query("What should I bring during the meeting?").route == "NO_RETRIEVAL"

    # 2. One entity counts once, whatever alias matched.
    assert r.extract_features("Tell me about SN 1987A")["entities"] == 1
    assert r.extract_features("Describe the SEC-09-LMC sector of the Magellanic cloud")["entities"] == 1
    assert r.route_query("What is the impact of SN 1987A?").route == "SINGLE_STEP_RAG"

    # 3. The score decides the route, and is not clamped into a band.
    for q in ("What is the speed of light c in km/s?", "Tell me about R136",
              "Compare SN 1987A with R136", "What is the bolometric luminosity of Wolf-Rayet star R136a1?"):
        d = r.route_query(q)
        assert d.route == AdaptiveRagTpuRouter.route_for_score(d.complexity_score), q
        assert d.complexity_score == r.complexity_score(q)
    assert AdaptiveRagTpuRouter.route_for_score(0.25) == "SINGLE_STEP_RAG"
    assert AdaptiveRagTpuRouter.route_for_score(0.70) == "MULTI_HOP_AGENT"

    # 4. Threshold rule == starter if/elif rule over the whole feature grid.
    for ops in range(3):
        for ent in range(5):
            for cl in range(1, 4):
                for lq in (False, True):
                    s = AdaptiveRagTpuRouter._score_from_features(ops, ent, cl, lq)
                    assert AdaptiveRagTpuRouter.route_for_score(s) == _starter_rule(ops, ent, cl, lq), (ops, ent, cl, lq)

    # 5. planned_hops == len(sub_queries); single-clause comparison gets per-entity hops.
    d = r.route_query("Compare SN 1987A with R136")
    assert d.route == "MULTI_HOP_AGENT" and d.planned_hops == len(d.sub_queries) == 2
    assert "SN 1987A" in d.sub_queries[0] and "R136" in d.sub_queries[1]

    # 6. Overflow sub-queries are merged into the last hop, not dropped.
    long_q = ("Compare R136 and SN 1987A versus the LMC filaments while tracking neutrino timing "
              "as well as ring expansion")
    subs = r.decompose_multi_hop_query(long_q)
    assert len(subs) == 3 and "ring expansion" in subs[-1] and "neutrino timing" in subs[-1], subs
    assert AdaptiveRagTpuRouter(max_hops=1).decompose_multi_hop_query(long_q) == [
        " and ".join(AdaptiveRagTpuRouter(max_hops=9).decompose_multi_hop_query(long_q))]

    # 7. Input validation.
    for bad in (0, -1, 2.5):
        try:
            AdaptiveRagTpuRouter(max_hops=bad)  # type: ignore[arg-type]
            raise AssertionError(f"max_hops={bad} accepted")
        except ValueError:
            pass
    for bad_q, exc in (("", ValueError), ("   ", ValueError), (None, TypeError)):
        try:
            r.route_query(bad_q)  # type: ignore[arg-type]
            raise AssertionError(f"query {bad_q!r} accepted")
        except exc:
            pass

    # 8. Hardware probe: broken / partial torch_tpu falls back; working torch_tpu -> "tpu".
    mod = __import__(__name__)
    def boom():
        raise RuntimeError("TPU runtime not initialised")
    with patch.object(mod, "HAS_TORCHTPU", True), \
         patch.object(torch, "tpu", SimpleNamespace(is_available=boom), create=True):
        assert get_compute_device().type in ("cuda", "cpu")
    with patch.object(mod, "HAS_TORCHTPU", True), \
         patch.object(torch, "tpu", SimpleNamespace(), create=True):
        assert get_compute_device().type in ("cuda", "cpu")   # device alloc on "tpu" fails here
    with patch.object(mod, "HAS_TORCHTPU", True), \
         patch.object(torch, "tpu", SimpleNamespace(is_available=lambda: True), create=True):
        # is_available() says yes but "tpu" is not a registered device string in stock torch:
        # the starter crashed in torch.device("tpu"); the probe must fall back instead.
        assert get_compute_device().type in ("cuda", "cpu")
    with patch.object(mod, "get_compute_device", return_value=SimpleNamespace(type="tpu")):
        tel = get_hardware_telemetry()
        assert tel.is_tpu_native and tel.torch_compile_backend == "tpu" and tel.candidate_pool == 64
        tr = AdaptiveRagTpuRouter()
        dt = tr.route_query("Tell me about R136")
        assert tr.candidate_pool == 64 and dt.estimated_ttft_ms == 140.0     # no off-TPU penalty

    # 9. Baseline comparison is consistent with per-query decisions.
    qs = ["What is 2 + 2?", "Tell me about R136", "Compare SN 1987A with R136"]
    cmp_ = r.compare_against_static_baselines(qs)
    assert cmp_["adaptive_tokens"] == sum(r.route_query(q).estimated_token_cost for q in qs)
    assert cmp_["static_multihop_tokens"] >= cmp_["adaptive_tokens"]
    assert cmp_["routes"] == {"NO_RETRIEVAL": 1, "SINGLE_STEP_RAG": 1, "MULTI_HOP_AGENT": 1}

    # 10. Briefing aliases.
    assert AdaptiveRAGRouter is AdaptiveRagTpuRouter
    assert r.decompose_multihop_query("a and b") == r.decompose_multi_hop_query("a and b")

    print("[OK] Self-checks passed: word-boundary matching, entity de-duplication, score -> route")
    print("     thresholds (== starter rules on the full feature grid), hops == sub-queries,")
    print("     no dropped sub-queries, input validation, TPU probe fallbacks, baseline totals, aliases.")


# ==============================================================================
# Benchmark: routing probe set + measured MaxSim latency on the detected device
# ==============================================================================
_STARTER_MULTI = AdaptiveRagTpuRouter.MULTI_HOP_INDICATORS
_STARTER_ENT = AdaptiveRagTpuRouter.DOMAIN_ENTITY_INDICATORS


def starter_route(router: AdaptiveRagTpuRouter, query: str) -> RouteType:
    """The original draft's decision (substring matching, double counting), for comparison."""
    q = query.lower().strip()
    multi = sum(1 for kw in _STARTER_MULTI if kw in q)
    ent = sum(1 for kw in _STARTER_ENT if kw in q)
    clauses = len(router.decompose_multi_hop_query(query))
    if multi >= 1 and (ent >= 2 or clauses >= 2):
        return "MULTI_HOP_AGENT"
    if ent >= 1 or "?" in q and len(q.split()) > 9:
        return "SINGLE_STEP_RAG"
    return "NO_RETRIEVAL"


# Hand-labelled with the lecture's route definitions (A: parametric / maths / greeting;
# B: one fact about one entity; C: comparison or cross-era synthesis). Includes 3 lexical traps.
PROBE_SET: List[Tuple[str, RouteType]] = [
    ("What is the speed of light c in km/s?", "NO_RETRIEVAL"),
    ("Calculate the Schwarzschild radius of a 20 solar mass remnant.", "NO_RETRIEVAL"),
    ("Convert 160,000 light-years to parsecs.", "NO_RETRIEVAL"),
    ("Hello AURA, how are you today?", "NO_RETRIEVAL"),
    ("What should I bring during the meeting?", "NO_RETRIEVAL"),
    ("Explain how a boxing ring is built.", "NO_RETRIEVAL"),
    ("What is the bolometric luminosity of Wolf-Rayet star R136a1 in 30 Doradus?", "SINGLE_STEP_RAG"),
    ("What is the exact distance to Sector SEC-09-LMC in light-years?", "SINGLE_STEP_RAG"),
    ("When did SN 1987A explode?", "SINGLE_STEP_RAG"),
    ("What is the impact of SN 1987A?", "SINGLE_STEP_RAG"),
    ("How many neutrinos were detected from the supernova?", "SINGLE_STEP_RAG"),
    ("What spectral type was Sanduleak -69 202?", "SINGLE_STEP_RAG"),
    ("Compare the pre-collapse progenitor Sanduleak -69 202 with SN 1987A ring kinematics and determine "
     "how R136 UV flux ionizes the surrounding LMC filaments.", "MULTI_HOP_AGENT"),
    ("Compare SN 1987A with R136.", "MULTI_HOP_AGENT"),
    ("Compare the pre-1987 blue supergiant progenitor Sanduleak -69 202 against post-SN 1987A neutron star "
     "cooling telemetry and verify whether local HBM archives conflict with LMC deep-space relay logs.",
     "MULTI_HOP_AGENT"),
    ("Correlate R136 ionizing UV flux with SN 1987A neutrino timestamps.", "MULTI_HOP_AGENT"),
    ("What is the difference between the Tarantula Nebula before and after SN 1987A?", "MULTI_HOP_AGENT"),
    ("Reconcile the 1978 catalog entry for Sanduleak -69 202 with the 2026 LMC telemetry.", "MULTI_HOP_AGENT"),
]
SHORT = {"NO_RETRIEVAL": "A", "SINGLE_STEP_RAG": "B", "MULTI_HOP_AGENT": "C"}


def run_benchmark() -> None:
    router = AdaptiveRagTpuRouter(max_hops=3)
    print(f"\n--- Benchmark A: routing probe set ({len(PROBE_SET)} hand-labelled queries) ---")
    ok_new = ok_old = 0
    for q, gold in PROBE_SET:
        d = router.route_query(q)
        old = starter_route(router, q)
        ok_new += d.route == gold
        ok_old += old == gold
        mark = "" if d.route == gold and old == gold else "   <-- " + ", ".join(
            name for name, pred in (("starter", old), ("fixed", d.route)) if pred != gold) + " wrong"
        print(f"  gold={SHORT[gold]} starter={SHORT[old]} fixed={SHORT[d.route]} "
              f"s={d.complexity_score:4.2f} hops={d.planned_hops} | {q[:58]}{mark}")
    print(f"  Correct: starter {ok_old}/{len(PROBE_SET)} | fixed {ok_new}/{len(PROBE_SET)}")

    cmp_ = router.compare_against_static_baselines([q for q, _ in PROBE_SET])
    print(f"  Route mix: {cmp_['routes']}")
    print(f"  Estimated totals: adaptive {cmp_['adaptive_ttft_ms']:.1f} ms / {cmp_['adaptive_tokens']} tok | "
          f"naive RAG {cmp_['naive_rag_ttft_ms']:.1f} ms / {cmp_['naive_rag_tokens']} tok | "
          f"static 3-hop {cmp_['static_multihop_ttft_ms']:.1f} ms / {cmp_['static_multihop_tokens']} tok")
    print(f"  Savings vs static 3-hop: TTFT {cmp_['ttft_saving_vs_multihop_pct']:.2f}% | tokens "
          f"{cmp_['token_saving_vs_multihop_pct']:.2f}% ; vs naive RAG: TTFT "
          f"{cmp_['ttft_saving_vs_naive_pct']:.2f}% | tokens {cmp_['token_saving_vs_naive_pct']:.2f}%")

    print(f"\n--- Benchmark B: measured MaxSim latency on {router.device.type} "
          f"(32 query tok x 128 doc tok x 128 dim, median of 15) ---")
    pools = (16, 64, 256)
    fp32 = measure_maxsim_latency(pools, torch.float32, router.device)
    bf16 = measure_maxsim_latency(pools, torch.bfloat16, router.device)
    for m in pools:
        print(f"  M={m:3d}: float32 {fp32[m]:7.3f} ms | bfloat16 {bf16[m]:7.3f} ms "
              f"(bf16/fp32 = {bf16[m] / fp32[m]:.1f}x)")
    router.calibrate_candidate_pool(budget_ms=1.0)
    print(f"  Calibrated candidate pool for a 1.0 ms MaxSim budget: M={router.candidate_pool} "
          f"(default for {router.device.type}: {DEFAULT_CANDIDATE_POOL[router.device.type]})")


if __name__ == "__main__":
    hw = get_hardware_telemetry()
    print(f"[Architect Hardware Check] Device={hw.device_type} ({hw.device_name}) | Backend={hw.torch_compile_backend}")
    print(f"  storage dtype={hw.dtype} | compute dtype={hw.compute_dtype} | ColBERT pool M={hw.candidate_pool} "
          f"| torch {torch.__version__} | torch_tpu installed={HAS_TORCHTPU}")

    router = AdaptiveRagTpuRouter(max_hops=3)
    test_queries = [
        "What is the speed of light c in km/s?",
        "What is the bolometric luminosity of Wolf-Rayet star R136a1 in 30 Doradus?",
        "Compare the pre-collapse progenitor Sanduleak -69 202 with SN 1987A ring kinematics and determine how R136 UV flux ionizes the surrounding LMC filaments.",
    ]
    expected_routes: List[RouteType] = ["NO_RETRIEVAL", "SINGLE_STEP_RAG", "MULTI_HOP_AGENT"]

    for q, exp in zip(test_queries, expected_routes):
        dec = router.route_query(q)
        print(f"Query: {q[:68]}...")
        print(f" -> Route: {dec.route} (score={dec.complexity_score}, hops={dec.planned_hops}, TTFT={dec.estimated_ttft_ms}ms)")
        for i, sq in enumerate(dec.sub_queries if dec.route == "MULTI_HOP_AGENT" else [], 1):
            print(f"    sub-query {i}: {sq}")
        assert dec.route == exp, f"Expected {exp}, got {dec.route}"

    print("[PASS] Part 1 Adaptive RAG TorchTPU Router verified successfully!\n")

    _self_checks()
    run_benchmark()
