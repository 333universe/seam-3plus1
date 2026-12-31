"""
tests/test_seam_3plus1.py
Full verification suite for the seam_3plus1 package:
  - Simplex conservation & quarantine reset
  - Arbitrary-precision Fibonacci golden-ratio phase at n = 10^20
  - H2 topological cavity shock, healing & multi-step seam_shear convergence
  - AgentSwarmRouter end-to-end orchestration & custom worker hooks
  - CLI (`seam sim` and `seam bench`) smoke tests
  - OpenAICompatibleAdapter mock HTTP payload & routing tests
"""
from decimal import Decimal, getcontext
import json
import math
from unittest.mock import patch

from seam_3plus1 import (
    EQUILIBRIUM_TARGET,
    OBSERVER_SEAM,
    TopologicalHolonEngine,
    Unified3Plus1Kernel,
    phase,
    phase_exact,
)
from seam_3plus1.cli import main as cli_main
from seam_3plus1.llm_adapter import OpenAICompatibleAdapter
from seam_3plus1.orchestrator import AgentSwarmRouter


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
    engine = TopologicalHolonEngine(kernel=root, step_gain=0.06)

    holon_id = "SubSystem_Holon_1"
    child = root.grow_sub_triad(holon_id, profile="STANDARD")

    # 1. Induce H2 cavity failure (Betti = [1, 0, 1]) -> Shock + Escalation to ROOT
    G_cavity = _build_octahedron_cavity(engine)
    report = engine.discover_and_promote(G_cavity, domain_name="SubSystem", target_kernel=child)
    assert report["betti_summary"]["betti"] == [1, 0, 1]

    root.step_tree(engine.adapters)
    assert child.state.in_shock is True
    assert len(root.escalation_log) == 1
    assert root.state.seam_shear > 0.05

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
        assert root.state.total_conservation == 1.0
        shear_history.append(root.state.seam_shear)

    assert all(shear_history[i + 1] <= shear_history[i] + 1e-6 for i in range(len(shear_history) - 1))
        assert all(shear_history[i + 1] <= shear_history[i] + 1e-6 for i in range(len(shear_history) - 1))
    assert root.state.seam_shear < 0.0005
    assert child.state.seam_shear < 0.0005
    assert math.isclose(root.state.E, EQUILIBRIUM_TARGET, abs_tol=5e-4)


def test_agent_swarm_router_orchestration():
    router = AgentSwarmRouter(profile="STANDARD", z_cutoff=2.0)
    router.register_agent("a1", pillar="E", label="Executor")
    router.register_agent("a2", pillar="B", label="Verifier")
    router.register_agent("a3", pillar="C", label="Explorer")

    custom_calls = []

    def custom_exec_worker(pillar, items, weights):
        custom_calls.append((pillar, len(items)))
        return {"handled": len(items)}

    router.bind_worker("E", custom_exec_worker)
    router.record_interaction("a1", "a2", "TRANSFORMS", 0.95)
    router.record_interaction("a2", "a3", "AMPLIFIES", 0.95)
    router.record_interaction("a3", "a1", "CONTAINS", 0.95)

    tel = router.step_cycle(stream_items=[f"t{i}" for i in range(12)])
    assert sum(tel.routed_counts.values()) == 12
    assert len(custom_calls) == 1
    assert len(tel.promoted_holons) == 1
    assert round(sum(tel.weights.values()), 6) == 1.0


def test_cli_sim_and_bench_commands(capsys):
    assert cli_main(["sim", "--turns", "3", "--profile", "STANDARD"]) == 0
    sim_out = capsys.readouterr().out
    assert "MODE_A_DAMPED_STABILIZE" in sim_out
    assert "Final Conservation Check (E+B+C+O): 1.000000" in sim_out

    assert cli_main(["bench", "--tokens", "500"]) == 0
    bench_out = capsys.readouterr().out
    assert "SEAM 3+1 PERFORMANCE BENCHMARK" in bench_out


def test_openai_compatible_adapter_mock_http():
    captured_requests = []

    class FakeHTTPResponse:
        def __init__(self, content_text: str):
            self._body = json.dumps({
                "choices": [{"message": {"content": content_text}}]
            }).encode("utf-8")

        def read(self) -> bytes:
            return self._body

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    def fake_urlopen(req, timeout=60.0):
        payload = json.loads(req.data.decode("utf-8"))
        captured_requests.append({
            "url": req.full_url,
            "auth": req.get_header("Authorization"),
            "payload": payload,
        })
        return FakeHTTPResponse("Synthesized response grounded in 3+1 simplex weights.")

    router = AgentSwarmRouter(profile="STANDARD")
    router.register_agent("exec_1", pillar="E", label="Executor")
    router.register_agent("ver_1", pillar="B", label="Verifier")
    router.register_agent("exp_1", pillar="C", label="Explorer")

    adapter = OpenAICompatibleAdapter(
        model="llama3.2",
        base_url="http://localhost:11434/v1",
        api_key="test-key",
        temperature=0.2,
    )
    adapter.bind_all(router)

    with patch("urllib.request.urlopen", side_effect=fake_urlopen):
        tel = router.step_cycle(
            stream_items=["chunk_alpha", "chunk_beta", "chunk_gamma"],
            weighted_routing=False,
        )

    assert len(captured_requests) == 3
    assert all(r["url"] == "http://localhost:11434/v1/chat/completions" for r in captured_requests)
    assert all(r["auth"] == "Bearer test-key" for r in captured_requests)

    temps = [r["payload"]["temperature"] for r in captured_requests]
    assert any(abs(t - 0.55) < 1e-6 for t in temps)

    for pillar in ("E", "B", "C"):
        out = tel.worker_outputs[pillar]
        assert out["processed_items"] == 1
        assert "Synthesized response" in out["response"]
        assert 0.40 <= out["coupling_score"] <= 0.98
