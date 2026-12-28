"""
seam_3plus1
Unified 3+1 Conserved Simplex Kernel, Exact Fibonacci Sieve Router,
and Z2 Topological Holon Engine.
"""
from .core import (
    DAMPING_FACTOR,
    EQUILIBRIUM_TARGET,
    ESCALATION_ATTENUATION,
    HARD_STOP_FLOOR,
    INV_PHI,
    OBSERVER_SEAM,
    PHI,
    PROFILES,
    TRIAD_BUDGET,
    BaseDomainAdapter,
    SimplexState,
    Unified3Plus1Kernel,
    phase,
    phase_exact,
    route_positions_equal,
)
from .holon_engine import (
    EMATelemetryNormalizer,
    TopologicalDiscoveryAdapter,
    TopologicalHolonEngine,
)
from .llm_adapter import OpenAICompatibleAdapter
from .orchestrator import AgentNode, AgentSwarmRouter, TurnTelemetry

__all__ = [
    "DAMPING_FACTOR",
    "EQUILIBRIUM_TARGET",
    "ESCALATION_ATTENUATION",
    "HARD_STOP_FLOOR",
    "INV_PHI",
    "OBSERVER_SEAM",
    "PHI",
    "PROFILES",
    "TRIAD_BUDGET",
    "BaseDomainAdapter",
    "SimplexState",
    "Unified3Plus1Kernel",
    "phase",
    "phase_exact",
    "route_positions_equal",
    "EMATelemetryNormalizer",
    "TopologicalDiscoveryAdapter",
    "TopologicalHolonEngine",
    "OpenAICompatibleAdapter",
    "AgentNode",
    "AgentSwarmRouter",
    "TurnTelemetry",
]
