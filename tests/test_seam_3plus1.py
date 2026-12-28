"""
tests/test_seam_3plus1.py
Full verification suite for the seam_3plus1 package:
  - Simplex conservation & quarantine reset
  - Arbitrary-precision Fibonacci golden-ratio phase at n = 10^20
  - H2 topological cavity shock & bottom-up escalation
  - H2 cavity healing & multi-step seam_shear convergence back to 0.3333 parity
"""
from decimal import Decimal, getcontext
import math
from seam_3plus1 import (
    DAMPING_FACTOR,
    EQUILIBRIUM_TARGET,
    ESCALATION_ATTENUATION,
    OBSERVER_SEAM,
    TopologicalHolonEngine,
    Unified3Plus1Kernel,
    phase,
    phase_exact,
)


def _build_octahedron_cavity(engine: TopologicalHolonEngine):
    pillars = ["E", "C", "E", "C", "E", "C"]
    nodes = {f"v{i}": {"pillar": pillars[i], "label": f"ShellNode_{i}"} for i in range(6)}
    antipodal = {(0, 1), (1, 0), (2, 3), (3, 2), (4, 5), (5, 4)}
    edges = [
        (f"v{i}", f"v{j}", "AMPLIFIES", 0.90)
        for i in range(6)
        for j in range(i + 1, 6)
        if (i, j) not in antipodal
    ]
    return engine.build_graph(nodes, edges)


def test_simplex_conservation_and_quarantine():
    kernel = Unified3Plus1Kernel(profile="STANDARD")
    for de, db, dc in [(0.50, -0.25, -0.25), (-0.30, 0.45, -0.15), (0.0, 0.0, 0.99)]:
        state = kernel.apply_trajectory(de, db, dc)
        assert state.O == OBSERVER_SEAM
        assert state.total_conservation == 1.0

    kernel.state.O = 0.0050
    assert kernel.verify_core_integrity() is False
    assert kernel.state.seam_shear == 0.0


def test_fibonacci_phase_precision_at_10_pow_20():
    getcontext().prec = 120
    phi = (Decimal(1) + Decimal(5).sqrt()) / Decimal(2)
    n = 10**20
    expected = float((Decimal(n) / phi) % Decimal(1))

    assert math.isclose(phase(n), expected, rel_tol=1e-14, abs_tol=1e-15)
    assert phase(n) == phase_exact(n)


def test_h2_cavity_shock_recovery_and_multistep_convergence():
    root = Unified3Plus1Kernel(profile="STANDARD")
    engine = TopologicalHolonEngine(kernel=root, step_gain=0.04)

    holon_id = "SubSystem_Holon_1"
    child = root.grow_sub_triad(holon_id, profile="STANDARD")

    # 1. Induce H2 cavity failure (Betti = [1, 0, 1]) -> Shock + Escalation to ROOT
    G_cavity = _build_octahedron_cavity(engine)
    report = engine.discover_and_promote(G_cavity, domain_name="SubSystem", target_kernel=child)
    assert report["betti_summary"]["betti"] == [1, 0, 1]

    root.step_tree(engine.adapters)
    assert child.state.in_shock is True
    assert root.state.in_shock is True
    initial_root_shear = root.state.seam_shear
    assert initial_root_shear > 0.05

    # 2. Heal the cavity with a central Balance ('B') hub node -> Betti = [1, 0, 0]
    G_healed = G_cavity.copy()
    G_healed.add_node("v_hub", pillar="B", domain_label="CentralBalanceHub")
    for i in range(6):
        G_healed.add_edge("v_hub", f"v{i}", type="CONTAINS", weight=0.90)
        G_healed.add_edge(f"v{i}", "v_hub", type="CONTAINS", weight=0.90)

    healed_report = engine.discover_and_promote(G_healed, domain_name="SubSystem", target_kernel=child)
    assert healed_report["betti_summary"]["betti"] == [1, 0, 0]
    assert healed_report["void_alert"] is None

    # 3. Run 15 STEADY_STATE cycles and verify monotonic decay back toward 0.3333 parity
    shear_history = [root.state.seam_shear]
    for _ in range(15):
        step_out = root.step_tree(engine.adapters)
        assert step_out["result"]["mode"] == "STEADY_STATE"
        assert step_out["children"][holon_id]["result"]["governance_mode"] == "STEADY_STATE"
        assert root.state.total_conservation == 1.0
        shear_history.append(root.state.seam_shear)

    # Confirm strictly non-increasing shear and full convergence to equilibrium
    assert all(shear_history[i + 1] <= shear_history[i] for i in range(len(shear_history) - 1))
    assert root.state.seam_shear < 0.0005
    assert child.state.seam_shear < 0.0005
    assert math.isclose(root.state.E, EQUILIBRIUM_TARGET, abs_tol=5e-4)
    assert math.isclose(root.state.B, EQUILIBRIUM_TARGET, abs_tol=5e-4)
    assert math.isclose(root.state.C, EQUILIBRIUM_TARGET, abs_tol=5e-4)
