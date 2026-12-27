"""
examples/echo_chamber_recovery.py
Standalone runnable example demonstrating:
  1. Registering E (Executor) and C (Explorer) agents in AgentSwarmRouter
  2. Triggering an H2 hollow echo-chamber void (Betti = [1, 0, 1]) -> MODE_A_DAMPED_STABILIZE
  3. Healing the cavity with a central Balance ('B') verifier hub -> exponential decay back to 0.3333 parity
"""
from seam_3plus1.orchestrator import AgentSwarmRouter


def main() -> None:
    router = AgentSwarmRouter(profile="STANDARD", z_cutoff=1.8, step_gain=0.04)

    # 1. Register 6 worker agents split between Efficiency (E) and Change (C)
    for i in range(6):
        pillar = "E" if i % 2 == 0 else "C"
        router.register_agent(f"worker_{i}", pillar=pillar, label=f"Worker_{pillar}_{i}")

    tokens = [f"chunk_{i}" for i in range(24)]

    # 2. Construct an H2 hollow octahedron shell (8 triangles, 0 tetrahedra, no Balance node)
    antipodal = {(0, 1), (1, 0), (2, 3), (3, 2), (4, 5), (5, 4)}
    for i in range(6):
        for j in range(i + 1, 6):
            if (i, j) not in antipodal:
                router.record_interaction(f"worker_{i}", f"worker_{j}", "AMPLIFIES", 0.90)

    shock_turn = router.step_cycle(stream_items=tokens)
    print(f"[Turn {shock_turn.turn}] Betti={shock_turn.betti} | Mode={shock_turn.governance_mode}")
    print(f"         Void={shock_turn.void_alert['type']} | Shear={shock_turn.seam_shear:.5f}")
    print(f"         Weights={shock_turn.weights}\n")

    # 3. Heal the void by adding a central Balance ('B') verifier hub connected to all 6 shell nodes
    router.register_agent("grounding_hub", pillar="B", label="VerifierHub")
    for i in range(6):
        router.record_interaction("grounding_hub", f"worker_{i}", "CONTAINS", 0.90)
        router.record_interaction(f"worker_{i}", "grounding_hub", "CONTAINS", 0.90)

    for _ in range(6):
        tel = router.step_cycle(stream_items=tokens)
        print(
            f"[Turn {tel.turn}] Betti={tel.betti} | Mode={tel.governance_mode:<24} | "
            f"Shear={tel.seam_shear:.5f} | Weights={tel.weights}"
        )


if __name__ == "__main__":
    main()

