"""
test_unified_3plus1.py
Verification suite for Unified3Plus1Kernel and TopologicalHolonEngine integration.
"""
from decimal import Decimal, getcontext
import math
import pytest

from unified_3plus1_core import (
    DAMPING_FACTOR,
    EQUILIBRIUM_TARGET,
    ESCALATION_ATTENUATION,
    OBSERVER_SEAM,
    SimplexState,
    Unified3Plus1Kernel,
    phase,
    phase_exact,
)
from holon_engine import TopologicalHolonEngine


# ---------------------------------------------------------------------
# 1. Simplex Conservation & Quarantine Reset Tests
# ---------------------------------------------------------------------

def test_simplex_conservation_under_extreme_perturbations():
    kernel = Unified3Plus1Kernel(profile="STANDARD")
    perturbations = [
        (0.50, -0.25, -0.25),
        (-0.30, 0.45, -0.15),
        (0.0, 0.0, 0.99),
        (-0.90, -0.90, -0.90),
    ]
    for de, db, dc in perturbations:
        state = kernel.apply_trajectory(de, db, dc)
        assert state.O == OBSERVER_SEAM
        assert math.isclose(state.E + state.B + state.C + state.O, 1.0, abs_tol=1e-6)
        assert state.total_conservation == 1.0


def test_holographic_quarantine_reset():
    kernel = Unified3Plus1Kernel(profile="STANDARD")
    # Corrupt the immutable 0.0001 observer seam
    kernel.state.O = 0.0050
    assert kernel.verify_core_integrity() is False
    assert kernel.state.O == OBSERVER_SEAM
    assert kernel.state.E == EQUILIBRIUM_TARGET
    assert kernel.state.B == EQUILIBRIUM_TARGET
    assert kernel.state.C == EQUILIBRIUM_TARGET


# ---------------------------------------------------------------------
# 2. Exact Fibonacci Arithmetic Precision at n = 10^20
# ---------------------------------------------------------------------

def test_fibonacci_phase_precision_at_10_pow_20():
    # Compute ground-truth frac(10^20 / phi) with 120-digit Decimal arithmetic
    getcontext().prec = 120
    five = Decimal(5)
    phi = (Decimal(1) + five.sqrt()) / Decimal(2)
    n = 10**20
    expected = float((Decimal(n) / phi) % Decimal(1))

    # Float64 multiplication loses all fractional precision at 10^20 (returns 0.0)
    naive_float64 = (float(n) * (1.0 / ((1.0 + 5.0**0.5) / 2.0))) % 1.0
    assert naive_float64 == 0.0

    # phase() / phase_exact() must match 120-digit ground truth to full float64 precision
    exact_val = phase(n)
    assert math.isclose(exact_val, expected, rel_tol=1e-14, abs_tol=1e-15)
    assert exact_val == phase_exact(n)


def test_high_position_token_routing_three_gap_balance():
    kernel = Unified3Plus1Kernel(profile="STANDARD")
    assignments = kernel.route_tokens(count=300, start=10**20, weighted=True)
    counts = {p: assignments.count(p) for p in ("E", "B", "C")}
    # At parity (0.3333 each), 300 consecutive positions split ~100/100/100
    for p in ("E", "B", "C"):
        assert 98 <= counts[p] <= 102


# ---------------------------------------------------------------------
# 3. Multi-Depth Bottom-Up Shock Propagation (step_tree)
# ---------------------------------------------------------------------

def test_multidepth_shock_escalation():
    root = Unified3Plus1Kernel(profile="STANDARD")
    child = root.grow_sub_triad("Holon_L1", profile="STANDARD")
    grandchild = child.grow_sub_triad("Holon_L2", profile="STANDARD")

    # Apply a shock to Depth 2 (breaching ceiling 0.40 -> pre_B > 0.40)
    grandchild.apply_trajectory(delta_e=-0.15, delta_b=0.15, delta_c=0.0)

    assert grandchild.state.in_shock is True
    # Grandchild damped locally toward 0.3333
    expected_gc_b = EQUILIBRIUM_TARGET + DAMPING_FACTOR * (grandchild.state.pre_B - EQUILIBRIUM_TARGET)
    assert math.isclose(grandchild.state.B, expected_gc_b, abs_tol=1e-5)

    # Depth 1 received 0.90x shock escalation from Depth 2
    assert len(child.escalation_log) == 1
    assert child.escalation_log[0]["source_holon"] == "Holon_L2"
    expected_l1_shock_b = round(ESCALATION_ATTENUATION * (grandchild.state.pre_B - EQUILIBRIUM_TARGET), 6)
    assert child.escalation_log[0]["shock_vector"][1] == expected_l1_shock_b

    # Depth 0 (Root) also received attenuated shock if Depth 1 breached bounds
    assert root.state.total_conservation == 1.0


# ---------------------------------------------------------------------
# 4. End-to-End TopologicalHolonEngine + step_tree Integration
# ---------------------------------------------------------------------

def test_holon_engine_auto_wires_adapters_and_steps_tree():
    root = Unified3Plus1Kernel(profile="STANDARD")
    engine = TopologicalHolonEngine(kernel=root, z_cutoff=2.0)

    # Strong 4-cycle across E, B, C pillars (high weights -> high z_surprise)
    nodes = {
        "n1": {"pillar": "E", "label": "FastIngest"},
        "n2": {"pillar": "B", "label": "SchemaBind"},
        "n3": {"pillar": "C", "label": "NoveltyProbe"},
        "n4": {"pillar": "E", "label": "CacheCommit"},
    }
    edges = [
        ("n1", "n2", "AMPLIFIES", 0.95),
        ("n2", "n3", "TRANSFORMS", 0.94),
        ("n3", "n4", "AMPLIFIES", 0.96),
        ("n4", "n1", "CONTAINS", 0.95),
    ]

    G = engine.build_graph(nodes, edges)
    report = engine.discover_and_promote(G, domain_name="Pipeline")

    assert len(report["promoted_holons"]) == 1
    holon_id = report["promoted_holons"][0]["holon_id"]

    # Both the sub-triad and its TopologicalDiscoveryAdapter were auto-created
    assert holon_id in root.sub_kernels
    assert holon_id in engine.adapters

    # Step the entire fractal tree in one bottom-up call
    tree_result = root.step_tree(engine.adapters)
    assert tree_result["node"] == "ROOT"
    assert holon_id in tree_result["children"]
    assert tree_result["children"][holon_id]["result"]["weights"]["O"] == OBSERVER_SEAM

