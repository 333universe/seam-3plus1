def test_h2_cavity_recovery_when_balance_hub_added():
    root = Unified3Plus1Kernel(profile="STANDARD")
    engine = TopologicalHolonEngine(kernel=root, step_gain=0.04)

    holon_id = "SubSystem_Holon_1"
    child_kernel = root.grow_sub_triad(holon_id, profile="STANDARD")

    # Step 1: Induce H2 cavity shock (Betti = [1, 0, 1])
    G_cavity = build_octahedron_cavity_graph(engine)
    engine.discover_and_promote(G_cavity, domain_name="SubSystem", target_kernel=child_kernel)
    root.step_tree(engine.adapters)
    assert child_kernel.state.in_shock is True
    assert root.state.in_shock is True

    # Step 2: Heal the cavity by adding a central Balance ('B') hub node
    # Connecting v_hub to all 6 shell nodes creates 8 tetrahedra -> Betti = [1, 0, 0]
    G_healed = G_cavity.copy()
    G_healed.add_node("v_hub", pillar="B", domain_label="CentralBalanceHub")
    for i in range(6):
        G_healed.add_edge("v_hub", f"v{i}", type="CONTAINS", weight=0.90)
        G_healed.add_edge(f"v{i}", "v_hub", type="CONTAINS", weight=0.90)

    healed_report = engine.discover_and_promote(
        G_healed, domain_name="SubSystem", target_kernel=child_kernel
    )
    assert healed_report["betti_summary"]["betti"] == [1, 0, 0]
    assert healed_report["void_alert"] is None

    # Step 3: Next tree cycle clears shock and steps back toward 0.3333 parity
    recovery_step = root.step_tree(engine.adapters)
    child_rec = recovery_step["children"][holon_id]["result"]

    assert child_rec["in_shock"] is False
    assert child_rec["governance_mode"] == "STEADY_STATE"
    assert root.state.in_shock is False
    assert root.state.total_conservation == 1.0

