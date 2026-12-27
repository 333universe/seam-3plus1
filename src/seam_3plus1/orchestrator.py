"""
seam_3plus1/orchestrator.py
Adaptive Multi-Agent AI Orchestrator and Golden-Ratio Context Router.
Connects Unified3Plus1Kernel and TopologicalHolonEngine to live token/task
streams, worker callbacks, and dynamic agent interaction topologies.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple
import networkx as nx

from .core import (
    EQUILIBRIUM_TARGET,
    OBSERVER_SEAM,
    Unified3Plus1Kernel,
)
from .holon_engine import TopologicalHolonEngine

WorkerFn = Callable[[str, Sequence[Any], Dict[str, float]], Dict[str, Any]]


@dataclass
class AgentNode:
    """Represents a registered agent or context worker bound to a 3+1 pillar."""
    agent_id: str
    pillar: str  # "E", "B", "C", or "O"
    label: str

    def __post_init__(self) -> None:
        if self.pillar not in {"E", "B", "C", "O"}:
            raise ValueError(f"Invalid pillar '{self.pillar}'. Must be E, B, C, or O.")


@dataclass
class TurnTelemetry:
    """Structured snapshot returned after each orchestrator execution cycle."""
    turn: int
    token_cursor: int
    routed_counts: Dict[str, int]
    worker_outputs: Dict[str, Any]
    betti: List[int]
    promoted_holons: List[str]
    void_alert: Optional[Dict[str, Any]]
    governance_mode: str
    directive: str
    weights: Dict[str, float]
    in_shock: bool
    seam_shear: float


def _default_worker(pillar: str, items: Sequence[Any], weights: Dict[str, float]) -> Dict[str, Any]:
    """Deterministic zero-dependency worker used when no external LLM hook is bound."""
    roles = {
        "E": "execute_exploit",
        "B": "verify_ground",
        "C": "explore_synthesize",
    }
    return {
        "pillar": pillar,
        "role": roles.get(pillar, "observe"),
        "processed_items": len(items),
        "allocated_weight": weights.get(pillar, 0.0),
    }


class AgentSwarmRouter:
    """
    Closed-loop multi-agent orchestrator governed by a Conserved 3+1 Simplex
    and Z2 Simplicial Homology.
    """

    def __init__(
        self,
        profile: str = "STANDARD",
        persistence_threshold: float = 0.35,
        z_cutoff: float = 2.0,
        step_gain: float = 0.04,
        domain_name: str = "AgentSwarm",
    ) -> None:
        self.kernel = Unified3Plus1Kernel(profile=profile)
        self.engine = TopologicalHolonEngine(
            kernel=self.kernel,
            persistence_threshold=persistence_threshold,
            z_cutoff=z_cutoff,
            step_gain=step_gain,
        )
        self.domain_name = domain_name
        self.agents: Dict[str, AgentNode] = {}
        self.interactions: List[Tuple[str, str, str, float]] = []
        self.workers: Dict[str, WorkerFn] = {
            "E": _default_worker,
            "B": _default_worker,
            "C": _default_worker,
        }
        self.token_cursor: int = 1
        self.turn_count: int = 0
        self.history: List[TurnTelemetry] = []

    def register_agent(self, agent_id: str, pillar: str, label: Optional[str] = None) -> AgentNode:
        """Registers an agent node in the swarm interaction topology."""
        node = AgentNode(agent_id=agent_id, pillar=pillar, label=label or agent_id)
        self.agents[agent_id] = node
        return node

    def bind_worker(self, pillar: str, fn: WorkerFn) -> None:
        """Binds a custom callable (e.g., an LLM agent runner) to pillar E, B, or C."""
        if pillar not in {"E", "B", "C"}:
            raise ValueError("Workers can only be bound to active triad pillars: E, B, or C.")
        self.workers[pillar] = fn

    def record_interaction(
        self,
        source_agent: str,
        target_agent: str,
        edge_type: str = "AMPLIFIES",
        weight: float = 0.85,
    ) -> None:
        """Records a directed agent-to-agent handoff or critique edge."""
        if source_agent not in self.agents or target_agent not in self.agents:
            raise KeyError("Both source_agent and target_agent must be registered first.")
        self.interactions.append((source_agent, target_agent, edge_type, float(weight)))

    def clear_interactions(self) -> None:
        """Clears transient interaction edges between episodes while preserving kernel state."""
        self.interactions.clear()

    def build_interaction_graph(self) -> nx.DiGraph:
        """Builds the current directed agent interaction graph."""
        node_dict = {
            aid: {"pillar": node.pillar, "label": node.label}
            for aid, node in self.agents.items()
        }
        return self.engine.build_graph(node_dict, self.interactions)

    def route_stream(
        self, items: Sequence[Any], weighted: bool = True
    ) -> Dict[str, List[Any]]:
        """
        Partitions a sequence of tokens, context chunks, or tasks into E, B, and C
        buckets using exact Fibonacci golden-ratio phase spacing.
        """
        count = len(items)
        if count == 0:
            return {"E": [], "B": [], "C": []}

        assignments = self.kernel.route_tokens(
            count=count, start=self.token_cursor, weighted=weighted
        )
        self.token_cursor += count

        buckets: Dict[str, List[Any]] = {"E": [], "B": [], "C": []}
        for item, pillar in zip(items, assignments):
            buckets[pillar].append(item)
        return buckets

    def step_cycle(
        self,
        stream_items: Optional[Sequence[Any]] = None,
        weighted_routing: bool = True,
    ) -> TurnTelemetry:
        """
        Executes one complete orchestration turn:
          1. Routes incoming tokens/tasks across E/B/C via golden-ratio phase.
          2. Runs bound E, B, and C worker hooks on their allocated slices.
          3. Scans the agent interaction graph for H1 cycles & H2 echo-chamber voids.
          4. Steps the fractal 3+1 kernel tree (applying damping & shock escalation).
        """
        self.turn_count += 1
        items = list(stream_items) if stream_items is not None else []

        # 1. Golden-ratio context/task routing
        buckets = self.route_stream(items, weighted=weighted_routing)
        routed_counts = {p: len(buckets[p]) for p in ("E", "B", "C")}

        # 2. Execute pillar workers
        live_weights = self.kernel.state.weights_dict
        worker_outputs = {
            p: self.workers[p](p, buckets[p], live_weights)
            for p in ("E", "B", "C")
        }

        # 3. Topological homology scan over agent interactions
        if len(self.agents) > 0:
            G = self.build_interaction_graph()
            report = self.engine.discover_and_promote(G, domain_name=self.domain_name)
        else:
            report = {
                "betti_summary": {"betti": [0, 0, 0]},
                "promoted_holons": [],
                "void_alert": None,
            }

        # 4. Bottom-up fractal governance step
        tree_out = self.kernel.step_tree(self.engine.adapters)
        root_res = tree_out["result"]

        telemetry = TurnTelemetry(
            turn=self.turn_count,
            token_cursor=self.token_cursor,
            routed_counts=routed_counts,
            worker_outputs=worker_outputs,
            betti=report["betti_summary"]["betti"],
            promoted_holons=[h["holon_id"] for h in report["promoted_holons"]],
            void_alert=report["void_alert"],
            governance_mode=root_res["mode"],
            directive=root_res["directive"],
            weights=root_res["weights"],
            in_shock=root_res["in_shock"],
            seam_shear=root_res["seam_shear"],
        )
        self.history.append(telemetry)
        return telemetry

    def summary(self) -> Dict[str, Any]:
        """Returns a compact diagnostic overview of the orchestrator and fractal tree."""
        return {
            "domain": self.domain_name,
            "turns_executed": self.turn_count,
            "tokens_routed": self.token_cursor - 1,
            "registered_agents": len(self.agents),
            "active_edges": len(self.interactions),
            "fractal_tree": self.kernel.get_fractal_tree(),
        }

