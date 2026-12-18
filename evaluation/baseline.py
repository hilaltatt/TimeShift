"""Deney A (tek LLM, RAG yok) ve Deney B (tek LLM + RAG) temel sistemleri.

Her iki sistem de çoklu ajan, kural geri beslemesi veya düzeltme döngüsü KULLANMAZ.
Çıktıları ölçüm için aynı düğüm yapısına dönüştürülür ve aynı kural doğrulayıcıyla
(yalnızca ÖLÇÜM amacıyla) değerlendirilir.
"""
from __future__ import annotations

import time

from agents.base import load_prompt, wrap_untrusted
from config import MAX_TIMELINE_SPAN_YEARS
from core.schemas import BaselineOutput, TimelineEvent, ValidationReport
from core.simulation_engine import SimulationEngine
from core.state import SimulationNode, new_id


def run_single_llm(engine: SimulationEngine, event_id: str, intervention: str, year: int,
                   use_rag: bool) -> tuple[SimulationNode, ValidationReport, dict]:
    ev = engine.events[event_id]
    sim, root = engine.start_simulation(event_id, title=f"[eval] {ev['name_tr']}")
    tree = engine.load_tree(sim)
    node_id = new_id("node")
    prefix = node_id.split("_")[-1]
    window_end = year + MAX_TIMELINE_SPAN_YEARS
    iv = TimelineEvent(id=f"{node_id}_iv", year=year, title=f"Müdahale: {intervention[:90]}", description=intervention,
                       kind="intervention", horizon="short", certainty="high", source_ids=[], caused_by=[],
                       rationale="Kullanıcı kararı.")
    kept = [e for e in root.timeline if e.year < year]
    payload = {"event_name": ev["name_tr"], "event_year": ev["year"], "intervention": intervention,
               "intervention_year": year, "intervention_event_id": iv.id, "window_end": window_end, "id_prefix": prefix}
    retrieved = []
    if use_rag:
        retrieved = engine.retriever.search(f"{ev['name_tr']} {intervention}", k=6, event_id=event_id)
        payload["sources"] = [{"source_id": c.source_id, "text": c.text, "year": c.start_year} for c in retrieved]
    system = load_prompt("baseline.md").replace("{id_prefix}", prefix) + "\n\n" + load_prompt("_common_safety.md")
    t0 = time.perf_counter()
    res = engine.llm.generate("baseline_rag" if use_rag else "baseline", system, wrap_untrusted(payload), BaselineOutput,
                              context={**payload, "intervention_year": year})
    elapsed = time.perf_counter() - t0
    out: BaselineOutput = res.parsed
    node = SimulationNode(
        node_id=node_id, parent_id=root.node_id, simulation_id=sim, historical_event_id=event_id,
        intervention=intervention, intervention_year=year, depth=1,
        timeline=sorted(kept + [iv] + list(out.new_events), key=lambda e: (e.year, e.kind != "historical")),
        causal_links=list(out.causal_links), validation_status="eval", decision_history=[intervention],
        alternative_state=out.alternative_state, window_start=year, window_end=window_end, mode=engine.mode,
        agent_outputs={"retrieved": [c.model_dump() for c in retrieved]},
    )
    report = engine.validator.validate(node, tree, root.timeline)
    meta = {"api_calls": 0 if res.cached else res.attempts, "total_time_s": round(elapsed, 3),
            "input_tokens": res.input_tokens, "output_tokens": res.output_tokens, "schema_ok": 1}
    return node, report, meta
