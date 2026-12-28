"""
unified_3plus1_core.py
Unified 3+1 Conserved Simplex Kernel combining:
  - Exact integer Fibonacci golden-ratio phase routing (sieve_core.py, safe for n > 1e12)
  - Discrete governance & recursive fractal spawning (Universal3Plus1Kernel)
  - Continuous barycentric damping & bottom-up shock escalation (ConservedSeamCore)
"""
from __future__ import annotations
from dataclasses import dataclass
import math
from typing import Any, Dict, List, Optional, Tuple
import numpy as np

# --- Golden-Ratio Sieve Constants ---
PHI = (1.0 + 5.0 ** 0.5) / 2.0
INV_PHI = 1.0 / PHI  # 0.6180339887...
EXACT_PHASE_THRESHOLD = 10**12

# --- 3+1 Simplex Constants ---
EQUILIBRIUM_TARGET = 0.3333
OBSERVER_SEAM = 0.0001
TRIAD_BUDGET = 0.9999          # 1.0000 - 0.0001
DAMPING_FACTOR = 0.65
ESCALATION_ATTENUATION = 0.90
HARD_STOP_FLOOR = 0.0500

PROFILES = {
    "TIGHT": {"floor": 0.3000, "ceiling": 0.3600, "window": 0},
    "STANDARD": {"floor": 0.2000, "ceiling": 0.4000, "window": 1},
    "WIDE": {"floor": 0.1000, "ceiling": 0.5500, "window": 3},
}


# =====================================================================
# 1. EXACT FIBONACCI GOLDEN-RATIO PHASE & PILLAR ROUTER
# =====================================================================

def _fibonacci_convergent(min_denominator: int) -> Tuple[int, int]:
    """
    Returns consecutive Fibonacci integers (F_{k-1}, F_k) with F_k >= min_denominator.
    Since |F_{k-1}/F_k - 1/phi| < 1 / F_k^2, choosing F_k > n * 2^53 guarantees
    exact IEEE-754 float64 precision for frac(n / phi) at arbitrary integer scale.
    """
    f_prev, f_curr = 1, 1
    while f_curr < min_denominator:
        f_prev, f_curr = f_curr, f_prev + f_curr
    return f_prev, f_curr


def phase_exact(n: int) -> float:
    """Arbitrary-precision frac(n / phi) using exact integer Fibonacci arithmetic."""
    n_int = int(n)
    if n_int == 0:
        return 0.0
    # Require F_k > |n| * 2^56 so error < 2^-56 (beyond float64 mantissa resolution)
    target = abs(n_int) << 56
    f_prev, f_curr = _fibonacci_convergent(target)
    rem = (n_int * f_prev) % f_curr
    return rem / f_curr


def phase(n: int | np.ndarray) -> float | np.ndarray:
    """
    Computes frac(n / phi) in [0, 1).
    Uses fast float64 vectorization for n <= 1e12 and automatically upgrades
    to exact integer Fibonacci arithmetic for n > 1e12.
    """
    if isinstance(n, (int, np.integer)):
        if abs(int(n)) > EXACT_PHASE_THRESHOLD:
            return phase_exact(int(n))
        return float((int(n) * INV_PHI) % 1.0)

    arr = np.asarray(n)
    if arr.ndim == 0:
        val = int(arr.item())
        return phase_exact(val) if abs(val) > EXACT_PHASE_THRESHOLD else float((val * INV_PHI) % 1.0)

    # Check if any element exceeds float64 safe precision bound
    if np.issubdtype(arr.dtype, np.integer) or arr.dtype == object:
        max_abs = max(abs(int(x)) for x in arr.flat) if arr.size > 0 else 0
        if max_abs > EXACT_PHASE_THRESHOLD:
            return np.array([phase_exact(int(x)) for x in arr.flat], dtype=np.float64).reshape(arr.shape)

    return (arr.astype(np.float64) * INV_PHI) % 1.0


def route_positions_equal(count: int, start: int = 1) -> List[str]:
    """Splits positions start .. start+count-1 into equal E, B, C channels."""
    pillars = ("E", "B", "C")
    if start + count > EXACT_PHASE_THRESHOLD:
        phases = np.array([phase_exact(start + i) for i in range(count)], dtype=np.float64)
    else:
        pos = np.arange(start, start + count, dtype=np.int64)
        phases = phase(pos)
    idx = np.floor(3 * phases).astype(np.int64)
    return [pillars[i] for i in idx]


# =====================================================================
# 2. CONSERVED 3+1 SIMPLEX STATE
# =====================================================================

@dataclass
class SimplexState:
    """
    Canonical 3+1 state at recursion depth d:
      E: Efficiency / Criticality / Focus
      B: Balance / Grounding / Binding
      C: Change / Entropy / Novelty
      O: Irreducible Observer Seam (locked at 0.0001)
    """
    E: float = EQUILIBRIUM_TARGET
    B: float = EQUILIBRIUM_TARGET
    C: float = EQUILIBRIUM_TARGET
    O: float = OBSERVER_SEAM
    depth: int = 0

    # Pre-damped coordinates preserved for H1/H2 topological void detection
    pre_E: float = EQUILIBRIUM_TARGET
    pre_B: float = EQUILIBRIUM_TARGET
    pre_C: float = EQUILIBRIUM_TARGET
    in_shock: bool = False

    def __post_init__(self) -> None:
        self.normalize()
        if (
            self.pre_E == EQUILIBRIUM_TARGET
            and self.pre_B == EQUILIBRIUM_TARGET
            and self.pre_C == EQUILIBRIUM_TARGET
        ):
            self.pre_E, self.pre_B, self.pre_C = self.E, self.B, self.C

    def normalize(self) -> None:
        """Projects (E, B, C) onto the 0.9999 triad while locking O = 0.0001."""
        total_triad = self.E + self.B + self.C
        if total_triad <= 0.0:
            self.E = self.B = self.C = EQUILIBRIUM_TARGET
        else:
            scale = TRIAD_BUDGET / total_triad
            self.E = round(self.E * scale, 6)
            self.B = round(self.B * scale, 6)
            self.C = round(TRIAD_BUDGET - (self.E + self.B), 6)
        self.O = OBSERVER_SEAM

    @property
    def weights_dict(self) -> Dict[str, float]:
        return {"E": self.E, "B": self.B, "C": self.C, "O": self.O}

    @property
    def total_conservation(self) -> float:
        return round(self.E + self.B + self.C + self.O, 6)

    @property
    def seam_shear(self) -> float:
        """Euclidean distance from 0.3333 triadic parity."""
        return math.sqrt(
            (self.E - EQUILIBRIUM_TARGET) ** 2
            + (self.B - EQUILIBRIUM_TARGET) ** 2
            + (self.C - EQUILIBRIUM_TARGET) ** 2
        )


# =====================================================================
# 3. UNIFIED KERNEL WITH AUTOMATIC FRACTAL SHOCK ESCALATION
# =====================================================================

class BaseDomainAdapter:
    """Interface for plugging domain engines (e.g. TopologicalHolonEngine)."""

    def sense(self, state: SimplexState) -> Dict[str, Any]:
        return {"variance": 0.0, "external_shift": False, "deltas": (0.0, 0.0, 0.0)}

    def act(self, state: SimplexState, mode: str) -> Dict[str, Any]:
        return {
            "mode": mode,
            "weights": state.weights_dict,
            "in_shock": state.in_shock,
            "seam_shear": round(state.seam_shear, 6),
        }


class Unified3Plus1Kernel:
    """
    Unified 3+1 Kernel with exact Fibonacci token routing, continuous barycentric
    damping, and automatic bottom-up shock escalation across sub-triads.
    """

    def __init__(
        self,
        profile: str = "STANDARD",
        depth: int = 0,
        parent: Optional[Unified3Plus1Kernel] = None,
        pillar_key: Optional[str] = None,
        auto_escalate: bool = True,
    ) -> None:
        if profile not in PROFILES:
            raise ValueError(f"Unknown tolerance profile: {profile}")
        self.profile = profile
        self.bounds = PROFILES[profile]
        self.depth = depth
        self.parent = parent
        self.pillar_key = pillar_key
        self.auto_escalate = auto_escalate

        self.state = SimplexState(depth=depth)
        self.sub_kernels: Dict[str, Unified3Plus1Kernel] = {}
        self.elasticity_timer = 0
        self.escalation_log: List[Dict[str, Any]] = []

    def verify_core_integrity(self) -> bool:
        """Holographic Quarantine check (+/- 1% tolerance on 0.0001 Observer Seam)."""
        if abs(self.state.O - OBSERVER_SEAM) > 1e-6 or abs(self.state.total_conservation - 1.0) > 1e-5:
            self.state = SimplexState(depth=self.depth)
            self.elasticity_timer = 0
            return False
        return True

    def route_tokens(self, count: int, start: int = 1, weighted: bool = True) -> List[str]:
        """
        Routes token positions into E, B, or C using golden-ratio phase spacing.
        Automatically uses exact integer Fibonacci arithmetic when start + count > 1e12.
        """
        if not weighted:
            return route_positions_equal(count, start=start)

        if start + count > EXACT_PHASE_THRESHOLD:
            phases = np.array([phase_exact(start + i) for i in range(count)], dtype=np.float64)
        else:
            pos = np.arange(start, start + count, dtype=np.int64)
            phases = phase(pos)

        e_cut = self.state.E / TRIAD_BUDGET
        b_cut = (self.state.E + self.state.B) / TRIAD_BUDGET

        routed = []
        for p in phases:
            if p < e_cut:
                routed.append("E")
            elif p < b_cut:
                routed.append("B")
            else:
                routed.append("C")
        return routed

    def apply_trajectory(
        self, delta_e: float, delta_b: float, delta_c: float, escalate: Optional[bool] = None
    ) -> SimplexState:
        """
        Continuous barycentric step bounded by active profile.
        Applies 0.65 damping on breach and automatically escalates 0.90x shock
        vectors upward to parent if auto_escalate is enabled.
        """
        raw_e = max(HARD_STOP_FLOOR, self.state.E + delta_e)
        raw_b = max(HARD_STOP_FLOOR, self.state.B + delta_b)
        raw_c = max(HARD_STOP_FLOOR, self.state.C + delta_c)

        raw_sum = raw_e + raw_b + raw_c
        pre_e = (raw_e / raw_sum) * TRIAD_BUDGET
        pre_b = (raw_b / raw_sum) * TRIAD_BUDGET
        pre_c = TRIAD_BUDGET - (pre_e + pre_b)

        floor, ceiling = self.bounds["floor"], self.bounds["ceiling"]
        shock_triggered = any(val < floor or val > ceiling for val in (pre_e, pre_b, pre_c))

        if shock_triggered:
            next_e = EQUILIBRIUM_TARGET + DAMPING_FACTOR * (pre_e - EQUILIBRIUM_TARGET)
            next_b = EQUILIBRIUM_TARGET + DAMPING_FACTOR * (pre_b - EQUILIBRIUM_TARGET)
            next_c = EQUILIBRIUM_TARGET + DAMPING_FACTOR * (pre_c - EQUILIBRIUM_TARGET)
        else:
            next_e, next_b, next_c = pre_e, pre_b, pre_c

        self.state = SimplexState(
            E=next_e,
            B=next_b,
            C=next_c,
            O=OBSERVER_SEAM,
            depth=self.depth,
            pre_E=round(pre_e, 6),
            pre_B=round(pre_b, 6),
            pre_C=round(pre_c, 6),
            in_shock=shock_triggered,
        )

        should_escalate = self.auto_escalate if escalate is None else escalate
        if shock_triggered and should_escalate and self.parent is not None and self.pillar_key is not None:
            self.parent.escalate_child_shock(self.pillar_key)

        return self.state

    def step(self, domain_adapter: BaseDomainAdapter) -> Dict[str, Any]:
        """Executes one closed-loop governance + continuous trajectory cycle."""
        if not self.verify_core_integrity():
            return domain_adapter.act(self.state, mode="QUARANTINE_RESET")

        telemetry = domain_adapter.sense(self.state)
        de, db, dc = telemetry.get("deltas", (0.0, 0.0, 0.0))

        # 1. Apply continuous domain perturbation if present
        if any(d != 0.0 for d in (de, db, dc)):
            self.apply_trajectory(de, db, dc)
            if self.state.in_shock:
                return domain_adapter.act(self.state, mode="MODE_A_DAMPED_STABILIZE")

        # 2. MODE B: Generative Spark (symmetry-breaking shift toward Change 'C')
        if telemetry.get("variance", 0.0) == 0.0 and telemetry.get("external_shift", False):
            shift = min(0.0667, self.bounds["ceiling"] - self.state.C)
            self.apply_trajectory(delta_e=-shift, delta_b=0.0, delta_c=shift)
            self.elasticity_timer = self.bounds["window"]
            return domain_adapter.act(self.state, mode="MODE_B_GENERATIVE_SPARK")

        # 3. Smooth Return-to-Center Timer (0.65 damped decay back toward parity)
        if self.elasticity_timer > 0:
            self.elasticity_timer -= 1
            if self.elasticity_timer == 0:
                self.state = SimplexState(
                    E=EQUILIBRIUM_TARGET + DAMPING_FACTOR * (self.state.E - EQUILIBRIUM_TARGET),
                    B=EQUILIBRIUM_TARGET + DAMPING_FACTOR * (self.state.B - EQUILIBRIUM_TARGET),
                    C=EQUILIBRIUM_TARGET + DAMPING_FACTOR * (self.state.C - EQUILIBRIUM_TARGET),
                    depth=self.depth,
                )

        return domain_adapter.act(self.state, mode="STEADY_STATE")

    def grow_sub_triad(
        self, pillar_key: str, profile: Optional[str] = None, auto_escalate: Optional[bool] = None
    ) -> Unified3Plus1Kernel:
        """Spawns a child 3+1 simplex at depth + 1 wired for automatic shock escalation."""
        child = Unified3Plus1Kernel(
            profile=profile or self.profile,
            depth=self.depth + 1,
            parent=self,
            pillar_key=pillar_key,
            auto_escalate=self.auto_escalate if auto_escalate is None else auto_escalate,
        )
        self.sub_kernels[pillar_key] = child
        return child

    def escalate_child_shock(self, pillar_key: str) -> SimplexState:
        """
        Routes a 0.90x attenuated shock vector upward from a child sub-triad
        into this parent kernel, recording the escalation event.
        """
        child = self.sub_kernels[pillar_key]
        shock_e = round(ESCALATION_ATTENUATION * (child.state.pre_E - EQUILIBRIUM_TARGET), 6)
        shock_b = round(ESCALATION_ATTENUATION * (child.state.pre_B - EQUILIBRIUM_TARGET), 6)
        shock_c = round(ESCALATION_ATTENUATION * (child.state.pre_C - EQUILIBRIUM_TARGET), 6)

        self.escalation_log.append({
            "source_holon": pillar_key,
            "child_depth": child.depth,
            "shock_vector": (shock_e, shock_b, shock_c),
        })
        return self.apply_trajectory(shock_e, shock_b, shock_c)

    def step_tree(self, adapters: Dict[str, BaseDomainAdapter]) -> Dict[str, Any]:
        """
        Bottom-up fractal step: steps all deepest sub-triads first so any shocks
        naturally escalate upward before parent nodes evaluate their own adapters.
        """
        child_results = {
            k: child.step_tree(adapters) for k, child in self.sub_kernels.items()
        }
        key = self.pillar_key or "ROOT"
        adapter = adapters.get(key, BaseDomainAdapter())
        own_result = self.step(adapter)
        return {
            "node": key,
            "depth": self.depth,
            "result": own_result,
            "escalations_received": list(self.escalation_log),
            "children": child_results,
        }

    def get_fractal_tree(self) -> Dict[str, Any]:
        """Recursively exports the Depth 0 -> Depth N state hierarchy."""
        return {
            "depth": self.depth,
            "pillar_key": self.pillar_key or "ROOT",
            "profile": self.profile,
            "state": self.state.weights_dict,
            "in_shock": self.state.in_shock,
            "seam_shear": round(self.state.seam_shear, 6),
            "escalations_received": len(self.escalation_log),
            "children": {k: v.get_fractal_tree() for k, v in self.sub_kernels.items()},
        }

