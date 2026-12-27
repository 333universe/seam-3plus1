"""
seam_3plus1/cli.py
Command-line interface for seam-3plus1:
  - `seam sim`: Live multi-turn agent swarm echo-chamber shock & recovery simulation
  - `seam bench`: Throughput and latency benchmarks for Fibonacci phase & Z2 homology
"""
from __future__ import annotations
import argparse
import sys
import time
from typing import List
import networkx as nx

from .core import Unified3Plus1Kernel, phase, phase_exact
from .holon_engine import TopologicalHolonEngine
from .orchestrator import AgentSwarmRouter


def _print_header(title: str) -> None:
    bar = "=" * 68
    print(f"\n{bar}\n  {title}\n{bar}")


def run_simulation(turns_recovery: int = 5, profile: str = "STANDARD") -> int:
    """Runs an end-to-end multi-agent simulation: healthy -> H2 echo chamber -> healed."""
    _print_header(f"SEAM 3+1 MULTI-AGENT SWARM SIMULATION (Profile: {profile})")

    router = AgentSwarmRouter(profile=profile, z_cutoff=1.8, step_gain=0.04)

    # Register 6 core agents across Efficiency (E) and Change (C)
    for i in range(6):
        pillar = "E" if i % 2 == 0 else "C"
        role = "Executor" if pillar == "E" else "Explorer"
        router.register_agent(f"agent_{i}", pillar=pillar, label=f"{role}_{i}")

    sample_tokens = [f"tok_{i}" for i in range(30)]

    print(
        f"{'Turn':<5} | {'Phase':<14} | {'Betti':<10} | {'Mode':<24} | "
        f"{'E / B / C / O':<31} | {'Shear':<8}"
    )
    print("-" * 105)

    def _log_turn(label: str, tel) -> None:
        w = tel.weights
        weights_str = f"{w['E']:.3f}/{w['B']:.3f}/{w['C']:.3f}/{w['O']:.4f}"
        betti_str = str(tel.betti)
        print(
            f"{tel.turn:<5} | {label:<14} | {betti_str:<10} | "
            f"{tel.governance_mode:<24} | {weights_str:<31} | {tel.seam_shear:.5f}"
        )

    # --- Phase 1: Healthy Closed H1 Feedback Cycle (Turn 1) ---
    cycle_edges = [
        ("agent_0", "agent_1", "TRANSFORMS", 0.94),
        ("agent_1", "agent_2", "AMPLIFIES", 0.95),
        ("agent_2", "agent_3", "TRANSFORMS", 0.93),
        ("agent_3", "agent_0", "CONTAINS", 0.95),
    ]
    for u, v, etype, w in cycle_edges:
        router.record_interaction(u, v, etype, w)

    tel1 = router.step_cycle(stream_items=sample_tokens)
    _log_turn("Healthy H1", tel1)

    # --- Phase 2: Echo-Chamber Cavity H2 Injection (Turn 2) ---
    # Form a hollow 6-node octahedron shell (8 triangles, 0 tetrahedra, no Balance hub)
    router.clear_interactions()
    antipodal = {(0, 1), (1, 0), (2, 3), (3, 2), (4, 5), (5, 4)}
    for i in range(6):
        for j in range(i + 1, 6):
            if (i, j) not in antipodal:
                router.record_interaction(f"agent_{i}", f"agent_{j}", "AMPLIFIES", 0.90)

    tel2 = router.step_cycle(stream_items=sample_tokens)
    _log_turn("H2 Cavity!", tel2)

    # --- Phase 3: Inject Central Balance ('B') Verifier Hub & Relax (Turns 3..N) ---
    router.register_agent("verifier_hub", pillar="B", label="BalanceGrounder")
    for i in range(6):
        router.record_interaction("verifier_hub", f"agent_{i}", "CONTAINS", 0.90)
        router.record_interaction(f"agent_{i}", "verifier_hub", "CONTAINS", 0.90)

    for step_idx in range(turns_recovery):
        tel = router.step_cycle(stream_items=sample_tokens)
        tag = "Healed" if step_idx == 0 else f"Relax +{step_idx}"
        _log_turn(tag, tel)

    print("-" * 105)
    final = router.history[-1]
    conserved = round(sum(final.weights.values()), 6)
    print(f"Final Conservation Check (E+B+C+O): {conserved:.6f} | Promoted Holons: {len(router.engine.macro_holons)}")
    return 0


def run_benchmark(token_batch: int = 50_000, node_counts: List[int] | None = None) -> int:
    """Benchmarks Fibonacci phase precision/speed and Z2 simplicial homology latency."""
    _print_header("SEAM 3+1 PERFORMANCE BENCHMARK")
    nodes_list = node_counts or [8, 16, 24, 32]

    # 1. Float64 Vectorized Phase Benchmark (n <= 1e12)
    kernel = Unified3Plus1Kernel(profile="STANDARD")
    t0 = time.perf_counter()
    _ = kernel.route_tokens(count=token_batch, start=1, weighted=True)
    dt_vec_ms = (time.perf_counter() - t0) * 1000.0
    vec_rate = (token_batch / (dt_vec_ms / 1000.0)) / 1e6

    print(f"[Sieve Vectorized]   {token_batch:,} tokens @ start=1     : {dt_vec_ms:7.2f} ms ({vec_rate:.2f} M tok/s)")

    # 2. Exact Integer Fibonacci Phase Benchmark (n = 10^20)
    exact_batch = min(5_000, token_batch)
    t0 = time.perf_counter()
    for i in range(exact_batch):
        _ = phase_exact(10**20 + i)
    dt_exact_ms = (time.perf_counter() - t0) * 1000.0
    exact_rate = (exact_batch / (dt_exact_ms / 1000.0)) / 1e3

    print(f"[Sieve Fibonacci]    {exact_batch:,} tokens @ start=10^20 : {dt_exact_ms:7.2f} ms ({exact_rate:.2f} K tok/s)")

    # 3. Z2 Simplicial Homology Clique Complex Scaling
    print("\n[Z2 Simplicial Homology Latency]")
    print(f"{'Nodes':<8} | {'Edges':<8} | {'Triangles':<10} | {'Betti':<12} | {'Elapsed (ms)':<12}")
    print("-" * 62)

    engine = TopologicalHolonEngine(kernel=kernel)
    for n in nodes_list:
        G_undir = nx.watts_strogatz_graph(n=n, k=min(4, n - 1), p=0.35, seed=42)
        G = nx.DiGraph()
        for idx in G_undir.nodes():
            G.add_node(f"n{idx}", pillar=("E", "B", "C")[idx % 3], label=f"N{idx}")
        for u, v in G_undir.edges():
            G.add_edge(f"n{u}", f"n{v}", type="AMPLIFIES", weight=0.85)

        t0 = time.perf_counter()
        res = engine.compute_betti_numbers(G)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        s = res["simplices"]
        print(
            f"{s['vertices']:<8} | {s['edges']:<8} | {s['triangles']:<10} | "
            f"{str(res['betti']):<12} | {elapsed_ms:8.3f}"
        )

    return 0


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="seam",
        description="Conserved 3+1 Simplex Kernel & Topological Holon Orchestrator CLI",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sim_p = sub.add_parser("sim", help="Run a multi-turn H2 echo-chamber shock & recovery simulation")
    sim_p.add_argument("--turns", type=int, default=5, help="Recovery relaxation turns after healing")
    sim_p.add_argument(
        "--profile",
        choices=["TIGHT", "STANDARD", "WIDE"],
        default="STANDARD",
        help="Kernel tolerance profile",
    )

    bench_p = sub.add_parser("bench", help="Benchmark Fibonacci phase routing and Z2 homology latency")
    bench_p.add_argument("--tokens", type=int, default=50_000, help="Token batch size for routing test")

    args = parser.parse_args(argv)
    if args.command == "sim":
        return run_simulation(turns_recovery=args.turns, profile=args.profile)
    if args.command == "bench":
        return run_benchmark(token_batch=args.tokens)
    return 1


if __name__ == "__main__":
    sys.exit(main())

