"""
holon_engine.py
Topological Holon Engine with Z2 Simplicial Homology (Beta_0, Beta_1, Beta_2),
EMA / Logarithmic Latency Guardrails, and Automatic Adapter Registration
for Unified3Plus1Kernel.
"""
from __future__ import annotations
import math
import time
from itertools import combinations
from typing import Any, Dict, List, Optional, Tuple
import networkx as nx
import numpy as np

from .core import (

    BaseDomainAdapter,
    SimplexState,
    Unified3Plus1Kernel,
)


class EMATelemetryNormalizer:
    """Self-calibrating EMA normalizer adapted from Iteration 5.0 Spec."""

    def __init__(self, alpha: float = 0.25):
        self.alpha = alpha
        self.ema_means: Dict[str, float] = {}
        self.ema_vars: Dict[str, float] = {}

    def update_and_score(self, metric_name: str, raw_value: float) -> float:
        if metric_name not in self.ema_means:
            self.ema_means[metric_name] = raw_value
            self.ema_vars[metric_name] = max(1e-6, (raw_value * 0.1) ** 2)
            return 0.0
        prev_mean = self.ema_means[metric_name]
        delta = raw_value - prev_mean
        new_mean = prev_mean + self.alpha * delta
        new_var = (1.0 - self.alpha) * (self.ema_vars[metric_name] + self.alpha * (delta ** 2))
        self.ema_means[metric_name] = new_mean
        self.ema_vars[metric_name] = max(1e-6, new_var)
        std_dev = math.sqrt(self.ema_vars[metric_name])
        return delta / std_dev if std_dev > 0 else 0.0


def _gf2_rank(matrix: np.ndarray) -> int:
    """Computes exact matrix rank over the finite field GF(2) (modulo-2 arithmetic)."""
    if matrix.size == 0:
        return 0
    M = matrix.copy() % 2
    rows, cols = M.shape
    rank = 0
    for col in range(cols):
        if rank >= rows:
            break
        pivot = None
        for r in range(rank, rows):
            if M[r, col] == 1:
                pivot = r
                break
        if pivot is None:
            continue
        if pivot != rank:
            M[[rank, pivot]] = M[[pivot, rank]]
        for r in range(rows):
            if r != rank and M[r, col] == 1:
                M[r] ^= M[rank]
        rank += 1
    return rank


class TopologicalDiscoveryAdapter(BaseDomainAdapter):
    """Translates Betti numbers and void_alert states into (delta_e, delta_b, delta_c) vectors."""

    def __init__(
        self,
        engine: TopologicalHolonEngine,
        latest_report: Optional[Dict[str, Any]] = None,
        step_gain: float = 0.04,
    ) -> None:
        self.engine = engine
        self.latest_report = latest_report or {}
        self.step_gain = step_gain
        self._prev_betti: Optional[Tuple[int, int, int]] = None
        self._pending_promoted_count = len(self.latest_report.get("promoted_holons", []))
        self._pending_void_alert = self.latest_report.get("void_alert")
        self._pending_promotions = len(self.latest_report.get("promoted_holons", []))

    def update_report(self, report: Dict[str, Any]) -> None:
        previous_ids = {
            item.get("holon_id")
            for item in self.latest_report.get("promoted_holons", [])
            if item.get("holon_id") is not None
        }
        new_ids = {
            item.get("holon_id")
            for item in report.get("promoted_holons", [])
            if item.get("holon_id") is not None
        }
        added_ids = new_ids - previous_ids
        if added_ids:
            self._pending_promotions = len(added_ids)
        self.latest_report = report
        self._pending_promoted_count = len(report.get("promoted_holons", []))
        self._pending_void_alert = report.get("void_alert")

    def _compute_betti_deltas(
        self, betti: Tuple[int, int, int], promoted_count: int, void_alert: Optional[Dict[str, Any]]
    ) -> Tuple[float, float, float]:
        b0, b1, b2 = betti
        de, db, dc = 0.0, 0.0, 0.0

        if self._prev_betti is not None:
            prev_b0, prev_b1, prev_b2 = self._prev_betti
            db0, db1, db2 = b0 - prev_b0, b1 - prev_b1, b2 - prev_b2

            if db0 > 0:
                db += self.step_gain * min(2.0, float(db0))
                de -= 0.5 * self.step_gain * min(2.0, float(db0))
            if db1 > 0:
                de += self.step_gain * min(2.0, float(db1))
                dc -= 0.5 * self.step_gain * min(2.0, float(db1))
            if db2 > 0:
                db += 1.5 * self.step_gain * float(db2)
                dc += 1.0 * self.step_gain * float(db2)
                de -= 2.5 * self.step_gain * float(db2)

        self._prev_betti = betti

        if promoted_count > 0:
            gain = min(0.08, promoted_count * (self.step_gain * 0.5))
            de += gain
            dc -= gain

        if void_alert is not None:
            vtype = void_alert.get("type", "")
            if vtype == "TOPOLOGICAL_2D_CAVITY_H2":
                impulse = self.step_gain * (1.5 + 0.5 * b2)
                db += impulse
                dc += 0.5 * impulse
                de -= 1.5 * impulse
            elif vtype == "TOPOLOGICAL_VOID_OPEN_LOOP":
                impulse = self.step_gain * 1.25
                dc += impulse
                de -= impulse

        return (round(de, 6), round(db, 6), round(dc, 6))

    def sense(self, state: SimplexState) -> Dict[str, Any]:
        promoted_count = self._pending_promoted_count
        void_alert = self._pending_void_alert
        self._pending_promoted_count = 0
        self._pending_void_alert = None
        betti_list = self.latest_report.get("betti_summary", {}).get("betti", [1, 0, 0])
        betti = (int(betti_list[0]), int(betti_list[1]), int(betti_list[2]))

        deltas = self._compute_betti_deltas(betti, promoted_count, void_alert)
        variance = 0.0 if promoted_count == 0 else min(1.0, promoted_count * 0.25)
        deltas = self._compute_betti_deltas(betti, self._pending_promotions, void_alert)
        self._pending_promotions = 0
        variance = 0.0 if len(promoted) == 0 else min(1.0, len(promoted) * 0.25)

        return {
            "variance": variance,
            "external_shift": void_alert is not None,
            "deltas": deltas,
            "betti": betti,
        }

    def act(self, state: SimplexState, mode: str) -> Dict[str, Any]:
        directives = {
            "MODE_A_DAMPED_STABILIZE": "PRUNE_NOISE_AND_CAP_SIMPLEX_DEPTH",
            "MODE_B_GENERATIVE_SPARK": "RELAX_EDGE_CONSTRAINTS_FOR_ANALOGY_SEARCH",
            "QUARANTINE_RESET": "HALT_HYPOTHESIS_GEN_AND_RESTORE_SEED",
            "STEADY_STATE": "SCAN_AND_PROMOTE_HOLONS",
        }
        return {
            "mode": mode,
            "governance_mode": mode,
            "directive": directives.get(mode, "SCAN_AND_PROMOTE_HOLONS"),
            "weights": state.weights_dict,
            "pre_damped_coords": (state.pre_E, state.pre_B, state.pre_C),
            "in_shock": state.in_shock,
            "seam_shear": round(state.seam_shear, 6),
        }


class TopologicalHolonEngine:
    """Scans typed relational graphs and auto-wires adapters for spawned sub-triads."""

    VALID_EDGES = {"AMPLIFIES", "INHIBITS", "DELAYS", "TRANSFORMS", "CONTAINS"}

    def __init__(
        self,
        kernel: Unified3Plus1Kernel,
        persistence_threshold: float = 0.35,
        z_cutoff: float = 2.5,
        base_latency_limit_ms: float = 50.0,
        step_gain: float = 0.04,
    ):
        self.kernel = kernel
        self.persistence_threshold = persistence_threshold
        self.z_cutoff = z_cutoff
        self.base_latency_limit_ms = base_latency_limit_ms
        self.step_gain = step_gain
        self.ema = EMATelemetryNormalizer(alpha=0.25)
        self.macro_holons: Dict[str, Any] = {}
        # Registry of adapters keyed by pillar_key ("ROOT" and promoted holon IDs)
        self.adapters: Dict[str, TopologicalDiscoveryAdapter] = {
            "ROOT": TopologicalDiscoveryAdapter(engine=self, step_gain=step_gain)
        }

    def get_scaled_latency_limit(self, active_nodes: int) -> float:
        return self.base_latency_limit_ms * math.log2(max(1, active_nodes) + 1)

    def build_graph(
        self,
        nodes: Dict[str, Dict[str, Any]],
        edges: List[Tuple[str, str, str, float]],
    ) -> nx.DiGraph:
        G = nx.DiGraph()
        for n_id, meta in nodes.items():
            G.add_node(
                n_id,
                pillar=meta.get("pillar", "E"),
                domain_label=meta.get("label", n_id),
            )
        for u, v, etype, weight in edges:
            if etype not in self.VALID_EDGES:
                raise ValueError(f"Invalid edge type '{etype}'. Must be in {self.VALID_EDGES}")
            G.add_edge(u, v, type=etype, weight=float(weight))
        return G

    def filter_persistence(self, G: nx.DiGraph) -> Tuple[nx.DiGraph, int]:
        G_clean = nx.DiGraph()
        G_clean.add_nodes_from(G.nodes(data=True))
        pruned = 0
        for u, v, data in G.edges(data=True):
            self.ema.update_and_score("edge_coupling", data["weight"])
            if data["weight"] >= self.persistence_threshold:
                G_clean.add_edge(u, v, **data)
            else:
                pruned += 1
        return G_clean, pruned

    def compute_betti_numbers(self, G: nx.DiGraph) -> Dict[str, Any]:
        start_ms = time.perf_counter() * 1000.0
        n_nodes = G.number_of_nodes()
        budget_ms = self.get_scaled_latency_limit(n_nodes)

        U = G.to_undirected()
        vertices = sorted(U.nodes())
        v_idx = {v: i for i, v in enumerate(vertices)}

        edges = sorted(tuple(sorted((u, v))) for u, v in U.edges() if u != v)
        e_idx = {e: i for i, e in enumerate(edges)}

        cliques = list(nx.enumerate_all_cliques(U))
        triangles = sorted(tuple(sorted(c)) for c in cliques if len(c) == 3)
        t_idx = {t: i for i, t in enumerate(triangles)}

        elapsed = (time.perf_counter() * 1000.0) - start_ms
        capped_3simplices = elapsed > budget_ms
        tetrahedra = [] if capped_3simplices else sorted(tuple(sorted(c)) for c in cliques if len(c) == 4)

        d1 = np.zeros((len(vertices), len(edges)), dtype=np.uint8)
        for j, (u, v) in enumerate(edges):
            d1[v_idx[u], j] = 1
            d1[v_idx[v], j] = 1

        d2 = np.zeros((len(edges), len(triangles)), dtype=np.uint8)
        for j, (u, v, w) in enumerate(triangles):
            for face in [(u, v), (u, w), (v, w)]:
                d2[e_idx[face], j] = 1

        d3 = np.zeros((len(triangles), len(tetrahedra)), dtype=np.uint8)
        for j, tet in enumerate(tetrahedra):
            for face in combinations(tet, 3):
                d3[t_idx[tuple(sorted(face))], j] = 1

        r1 = _gf2_rank(d1)
        r2 = _gf2_rank(d2)
        r3 = _gf2_rank(d3)

        beta_0 = len(vertices) - r1
        beta_1 = (len(edges) - r1) - r2
        beta_2 = (len(triangles) - r2) - r3

        return {
            "betti": [int(beta_0), int(beta_1), int(beta_2)],
            "simplices": {
                "vertices": len(vertices),
                "edges": len(edges),
                "triangles": len(triangles),
                "tetrahedra": len(tetrahedra),
            },
            "latency_capped": capped_3simplices,
        }

    def compute_surprise_score(
        self, cycle_nodes: List[str], G_clean: nx.DiGraph, num_null_samples: int = 500
    ) -> Tuple[float, float]:
        cycle_edges = [
            G_clean[cycle_nodes[i]][cycle_nodes[(i + 1) % len(cycle_nodes)]]["weight"]
            for i in range(len(cycle_nodes))
        ]
        obs_p = float(np.mean(cycle_edges))
        rng = np.random.default_rng(42)
        null_means = [
            float(np.mean(rng.beta(2.0, 2.0, size=len(cycle_nodes))))
            for _ in range(num_null_samples)
        ]
        mu = float(np.mean(null_means))
        sigma = float(np.std(null_means)) + 1e-6
        z_score = (obs_p - mu) / sigma
        return round(obs_p, 4), round(z_score, 2)

    def evaluate_mdl_compression(self, nodes: List[str], edges: List[Tuple[str, str]]) -> Tuple[int, int, int]:
        raw_bits = (len(nodes) * 8) + (len(edges) * 12)
        compressed_bits = 18 + 8
        return raw_bits, compressed_bits, raw_bits - compressed_bits

    def discover_and_promote(
        self,
        G: nx.DiGraph,
        domain_name: str,
        target_kernel: Optional[Unified3Plus1Kernel] = None,
    ) -> Dict[str, Any]:
        """
        Scans G, promotes surprising cycles into child sub-triads on `target_kernel`
        (defaults to self.kernel), and automatically registers a TopologicalDiscoveryAdapter
        for both the parent node and every newly spawned child sub-triad.
        """
        host_kernel = target_kernel or self.kernel
        host_key = host_kernel.pillar_key or "ROOT"

        G_clean, pruned = self.filter_persistence(G)
        homology = self.compute_betti_numbers(G_clean)
        raw_cycles = list(nx.simple_cycles(G_clean))
        seen_node_sets = set()
        cycles = []
        for c in sorted(raw_cycles, key=len, reverse=True):
            sig = frozenset(c)
            if sig not in seen_node_sets:
                seen_node_sets.add(sig)
                cycles.append(c)

        promoted = []
        rejected = []

        for idx, cycle in enumerate(cycles):
            obs_p, z_score = self.compute_surprise_score(cycle, G_clean)
            sub_edges = [(cycle[i], cycle[(i + 1) % len(cycle)]) for i in range(len(cycle))]
            _, _, savings = self.evaluate_mdl_compression(cycle, sub_edges)

            counts = {"E": 0, "B": 0, "C": 0, "O": 0}
            for n in cycle:
                counts[G_clean.nodes[n]["pillar"]] += 1
            missing = [p for p in ("E", "B", "C") if counts[p] == 0]

            if z_score >= self.z_cutoff and savings > 0:
                holon_id = f"{domain_name}_Holon_{idx + 1}"
                child_kernel = host_kernel.grow_sub_triad(holon_id, profile="STANDARD")

                # Compute localized subgraph homology for the child holon's adapter
                sub_G = G_clean.subgraph(cycle).copy()
                sub_homology = self.compute_betti_numbers(sub_G)
                child_report = {
                    "domain": holon_id,
                    "pruned_noise_edges": 0,
                    "betti_summary": sub_homology,
                    "promoted_holons": [{"holon_id": holon_id, "nodes": cycle}],
                    "rejected_coincidences": [],
                    "void_alert": None,
                }
                child_adapter = TopologicalDiscoveryAdapter(
                    engine=self,
                    latest_report=child_report,
                    step_gain=self.step_gain,
                )
                self.adapters[holon_id] = child_adapter

                record = {
                    "holon_id": holon_id,
                    "nodes": cycle,
                    "labels": [G_clean.nodes[n]["domain_label"] for n in cycle],
                    "persistence": obs_p,
                    "z_surprise": z_score,
                    "mdl_savings_bits": savings,
                    "pillar_balance": counts,
                    "missing_pillars": missing,
                    "assigned_depth": child_kernel.depth,
                }
                self.macro_holons[holon_id] = record
                promoted.append(record)
            else:
                rejected.append({"nodes": cycle, "persistence": obs_p, "z_surprise": z_score})

        void_alert = None
        b0, b1, b2 = homology["betti"]
        if b2 > 0:
            void_alert = {
                "type": "TOPOLOGICAL_2D_CAVITY_H2",
                "signature": f"Betti={homology['betti']} ({b2} hollow 2D shell(s) detected)",
                "missing_pillars": ["O", "B"],
                "exposed_nodes": [{"id": n, **G_clean.nodes[n]} for n in G_clean.nodes()],
            }
        elif len(cycles) == 0 and G_clean.number_of_nodes() >= 3:
            counts = {"E": 0, "B": 0, "C": 0}
            for n in G_clean.nodes():
                p = G_clean.nodes[n]["pillar"]
                if p in counts:
                    counts[p] += 1
            missing = [p for p, c in counts.items() if c == 0]
            void_alert = {
                "type": "TOPOLOGICAL_VOID_OPEN_LOOP",
                "signature": f"H1=0 (Broken Feedback Cycle, Betti={homology['betti']})",
                "missing_pillars": missing,
                "exposed_nodes": [{"id": n, **G_clean.nodes[n]} for n in G_clean.nodes()],
            }

        report = {
            "domain": domain_name,
            "pruned_noise_edges": pruned,
            "betti_summary": homology,
            "promoted_holons": promoted,
            "rejected_coincidences": rejected,
            "void_alert": void_alert,
        }

        if host_key not in self.adapters:
            self.adapters[host_key] = TopologicalDiscoveryAdapter(engine=self, step_gain=self.step_gain)
        self.adapters[host_key].update_report(report)

        return report
