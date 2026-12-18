import pytest

from core.schemas import CausalLink, TimelineEvent
from core.validator import RuleValidator


def _step(engine):
    sim, root = engine.start_simulation("fall_of_constantinople")
    res = engine.run_step(sim, root.node_id, "Venedik donanması yetişir", 1453)
    assert res.success
    tree = engine.load_tree(sim)
    return tree, res.node


def _check(engine, tree, node):
    return RuleValidator(set(engine.retriever.by_id)).validate(node, tree, tree.get(tree.root_id).timeline)


def _rules(rep):
    return {i.rule for i in rep.errors}


def hyp(id, year, caused_by, title="x"):
    return TimelineEvent(id=id, year=year, title=title, description="d", kind="hypothetical", horizon="short",
                         certainty="medium", source_ids=[], caused_by=caused_by, rationale="r")


def test_valid_node_passes(engine):
    tree, node = _step(engine)
    assert _check(engine, tree, node).passed


def test_chronology_violation(engine):
    tree, node = _step(engine)
    tl = node.timeline + [hyp("late_cause", 1490, [node.intervention_event_id]), hyp("early_eff", 1460, ["late_cause"])]
    bad = node.model_copy(update={"node_id": "n2", "timeline": sorted(tl, key=lambda e: e.year)})
    tree.nodes.pop(node.node_id); tree.graph.remove_node(node.node_id)
    assert "R1" in _rules(_check(engine, tree, bad))


def test_pre_intervention_history_changed(engine):
    tree, node = _step(engine)
    tree.nodes.pop(node.node_id); tree.graph.remove_node(node.node_id)
    tl = [e.model_copy(update={"title": "DEĞİŞTİRİLDİ"}) if e.year < 1453 else e for e in node.timeline]
    rep = _check(engine, tree, node.model_copy(update={"timeline": tl}))
    assert "R2" in _rules(rep)


def test_hypothetical_before_intervention(engine):
    tree, node = _step(engine)
    tree.nodes.pop(node.node_id); tree.graph.remove_node(node.node_id)
    tl = sorted(node.timeline + [hyp("pre", 1440, [node.intervention_event_id])], key=lambda e: e.year)
    assert {"R2", "R9"} <= _rules(_check(engine, tree, node.model_copy(update={"timeline": tl})))


def test_invalid_source_id(engine):
    tree, node = _step(engine)
    rep = _check(engine, tree, node.model_copy(update={"source_ids": ["kb:uydurma:01"]}))
    assert "R3" in _rules(rep)


def test_lost_previous_decisions(engine):
    tree, node = _step(engine)
    rep = _check(engine, tree, node.model_copy(update={"decision_history": []}))
    assert "R6" in _rules(rep)


def test_invalid_parent(engine):
    tree, node = _step(engine)
    rep = _check(engine, tree, node.model_copy(update={"parent_id": "node_yok"}))
    assert "R5" in _rules(rep)


def test_causal_link_target_missing(engine):
    tree, node = _step(engine)
    links = node.causal_links + [CausalLink(cause_id=node.intervention_event_id, effect_id="olmayan",
                                            relation="hypothetical_causal", explanation="x")]
    assert "R7" in _rules(_check(engine, tree, node.model_copy(update={"causal_links": links})))


def test_hypothetical_marked_historical(engine):
    tree, node = _step(engine)
    tl = [e.model_copy(update={"kind": "historical"}) if e.kind == "hypothetical" else e for e in node.timeline]
    assert "R12" in _rules(_check(engine, tree, node.model_copy(update={"timeline": tl})))


def test_duplicate_events(engine):
    tree, node = _step(engine)
    ev = next(e for e in node.timeline if e.kind == "hypothetical")
    assert "R10" in _rules(_check(engine, tree, node.model_copy(update={"timeline": node.timeline + [ev]})))


def test_tech_constraint_is_warning_only(engine):
    tree, node = _step(engine)
    tl = sorted(node.timeline + [hyp("tel", 1460, [node.intervention_event_id], "Bizans telefon hattı kurar")],
                key=lambda e: e.year)
    rep = _check(engine, tree, node.model_copy(update={"timeline": tl}))
    assert any(w.rule == "R11" for w in rep.warnings)
    assert "R11" not in _rules(rep)


def test_tech_term_regex_does_not_match_inside_words(engine):
    tree, node = _step(engine)
    tl = sorted(node.timeline + [hyp("u", 1460, [node.intervention_event_id], "Kronikler olayı uydurmakla suçlanır")],
                key=lambda e: e.year)
    rep = _check(engine, tree, node.model_copy(update={"timeline": tl}))
    assert not any(w.rule == "R11" for w in rep.warnings)
