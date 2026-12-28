"""
test_h2_cavity_failure.py
Simulates an H2 hollow topological cavity (octahedron shell, Betti = [1, 0, 1])
inside a child holon and verifies MODE_A_DAMPED_STABILIZE + upward escalation to ROOT.
"""
import math
from unified_3plus1_core import (
    DAMPING_FACTOR,
    EQUILIBRIUM_TARGET,
    ESCALATION_ATTENUATION,
    OBSERVER_SEAM,
    Unified3Plus1Kernel,
)
from holon_engine import TopologicalHolonEngine


def build_octahedron_cavity_graph(engine: TopologicalHolonEngine):
    """
    Constructs a 6-node, 12-edge, 8-triangle hollow octahedron shell with
    0 tetrahedra (Betti = [1, 0, 1]) and no Balance ('B') nodes inside the shell.
    """
    pillars = ["E", "C", "E", "C", "E", "C"]
    nodes = {
        f"v{i}": {"pillar": pillars[i], "label": f"ShellNode_{i}"}
        for i in range(6)
    }
    antipodal = {(0, 1), (1, 0), (2, 3), (3, 2), (4, 5), (5, 4)}
    edges = []
    for i in range(6):
        for j in range(i + 1, 6):
            if (i, j) not in antipodal:
                edges.append((f"v{i}", f"v{j}", "AMPLIFIES", 0.90))
    return engine.build_graph(nodes, edges)


def test_h2_cavity_triggers_damped_stabilize_and_escalates_to_root():
    root = Unified3Plus1Kernel(profile="STANDARD")
    engine = TopologicalHolonEngine(kernel=root, step_gain=0.04)

    # 1. Spawn a Depth-1 child holon (representing a promoted subsystem)
    holon_id = "SubSystem_Holon_1"
    child_kernel = root.grow_sub_triad(holon_id, profile="STANDARD")

    # 2. Scan a hollow octahedron graph targeted at the child sub-triad
    G_cavity = build_octahedron_cavity_graph(engine)
    report = engine.discover_and_promote(
        G_cavity, domain_name="SubSystem", target_kernel=child_kernel
    )

    # Verify Z2 homology detected the 2D void: Beta_0=1, Beta_1=0, Beta_2=1
    assert report["betti_summary"]["betti"] == [1, 0, 1]
    assert report["void_alert"] is not None
    assert report["void_alert"]["type"] == "TOPOLOGICAL_2D_CAVITY_H2"

    # 3. Execute bottom-up tree step: child steps first, detects shock, and escalates to ROOT
    tree_step = root.step_tree(engine.adapters)
    child_step = tree_step["children"][holon_id]["result"]

    # Child breached Balance ceiling (pre_B = 0.4133 > 0.40) -> MODE_A_DAMPED_STABILIZE
    assert child_step["governance_mode"] == "MODE_A_DAMPED_STABILIZE"
    assert child_step["directive"] == "PRUNE_NOISE_AND_CAP_SIMPLEX_DEPTH"
    assert child_step["in_shock"] is True
    assert child_step["pre_damped_coords"] == (0.2133, 0.4133, 0.3733)

    # Child weights are smoothly damped by 0.65 toward 0.3333 parity
    assert math.isclose(child_kernel.state.E, 0.2553, abs_tol=1e-4)
    assert math.isclose(child_kernel.state.B, 0.3853, abs_tol=1e-4)
    assert math.isclose(child_kernel.state.C, 0.3593, abs_tol=1e-4)
    assert child_kernel.state.total_conservation == 1.0

    # 4. Verify 0.90x shock vector escalated upward into ROOT
    assert len(root.escalation_log) == 1
    escalation = root.escalation_log[0]
    assert escalation["source_holon"] == holon_id
    assert escalation["child_depth"] == 1
    assert escalation["shock_vector"] == (-0.108, 0.072, 0.036)

    # ROOT itself entered damped stabilization from the escalated void shock
    assert root.state.in_shock is True
    assert root.state.O == OBSERVER_SEAM
    assert root.state.total_conservation == 1.0

