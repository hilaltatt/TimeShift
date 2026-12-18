import pytest

from core.decision_tree import DepthLimitError
from core.search_algorithms import bfs_levels, bfs_order, dfs_preorder, leaves, list_branches, path_to_root
from core.simulation_engine import StepRejected


def test_depth_limit_after_five(engine):
    sim, root = engine.start_simulation("sputnik_launch")
    parent, year = root.node_id, 1957
    for i in range(5):
        r = engine.run_step(sim, parent, f"Karar {i}", year)
        assert r.success, r.error
        parent, year = r.node.node_id, year + 1
    with pytest.raises(StepRejected):
        engine.run_step(sim, parent, "Altıncı karar", year)
    tree = engine.load_tree(sim)
    assert max(n.depth for n in tree.nodes.values()) == 5
    with pytest.raises(DepthLimitError):
        tree.add_node(tree.get(parent).model_copy(update={"node_id": "x", "parent_id": parent, "depth": 6}))


def test_branch_from_previous_node_keeps_old_branches(engine):
    sim, root = engine.start_simulation("wright_flight")
    a = engine.run_step(sim, root.node_id, "A dalı", 1903).node
    a2 = engine.run_step(sim, a.node_id, "A2", 1910).node
    b = engine.run_step(sim, root.node_id, "B dalı", 1905).node
    tree = engine.load_tree(sim)
    assert {a.node_id, a2.node_id, b.node_id} <= set(tree.nodes)
    assert tree.get(b.node_id).decision_history == ["B dalı"]
    assert tree.get(a2.node_id).decision_history == ["A dalı", "A2"]
    assert len(list_branches(tree)) == 2


def test_bfs_dfs_results(engine):
    sim, root = engine.start_simulation("telephone_invention")
    a = engine.run_step(sim, root.node_id, "A", 1876).node
    b = engine.run_step(sim, root.node_id, "B", 1876).node
    a1 = engine.run_step(sim, a.node_id, "A1", 1880).node
    tree = engine.load_tree(sim)
    R = root.node_id
    assert bfs_levels(tree) == [[R], [a.node_id, b.node_id], [a1.node_id]]
    assert bfs_order(tree) == [R, a.node_id, b.node_id, a1.node_id]
    assert dfs_preorder(tree) == [R, a.node_id, a1.node_id, b.node_id]
    assert dfs_preorder(tree, a.node_id) == [a.node_id, a1.node_id]
    assert path_to_root(tree, a1.node_id) == [R, a.node_id, a1.node_id]
    assert set(leaves(tree)) == {a1.node_id, b.node_id}


def test_year_and_input_guards(engine):
    sim, root = engine.start_simulation("apollo11_moon_landing")
    with pytest.raises(StepRejected):
        engine.run_step(sim, root.node_id, "", 1969)
    with pytest.raises(StepRejected):
        engine.run_step(sim, root.node_id, "çok erken", 1900)
    n = engine.run_step(sim, root.node_id, "ok", 1969).node
    with pytest.raises(StepRejected):  # önceki müdahaleden önceki yıl
        engine.run_step(sim, n.node_id, "geri", 1965)
