"""Sayfa 4 – Alternatif Dünya Analizi."""
from __future__ import annotations

import streamlit as st

from core.schemas import HORIZON_LABELS_TR, IMPACT_LABELS_TR
from ui.components.common import ESC, badge, disclaimer, empty_state, goto, html_block, section, timeline_list
from ui.components.session import current_tree, get_engine

ICONS = {"economy": "💰", "politics": "🏛️", "society": "👥", "culture": "🎭", "science": "🔬",
         "technology": "⚙️", "education": "📚", "international_relations": "🌐"}


def render() -> None:
    eng, err = get_engine()
    st.markdown("## Alternatif Dünya Analizi")
    if eng is None:
        st.error(err)
        return
    tree = current_tree(eng)
    node = tree.get(st.session_state.get("node_id") or tree.root_id) if tree else None
    if node is None or node.is_root:
        empty_state("Analiz için önce Zaman Yolculuğu Merkezi'nde bir müdahale yapın veya bir müdahale düğümü seçin.")
        if st.button("Zaman Yolculuğu Merkezi", type="primary"):
            goto("zaman-yolculugu")
        return
    sim = eng.storage.get_simulation(tree.simulation_id)
    disclaimer(sim["mode"])
    ev = eng.events[node.historical_event_id]
    html_block(f'<div class="ts-card teal"><div class="meta">{ESC(ev["name_tr"])} · {node.depth}. müdahale · '
               f'{node.intervention_year}</div><h4>{ESC(node.intervention or "")}</h4><p>{ESC(node.alternative_state)}</p>'
               + "".join(badge(a, "hyp") for a in node.agent_outputs.get("scenario", {}).get("assumptions", [])[:4])
               + "</div>")

    section("Etki kategorileri (varsayımsal)")
    imps = node.consequences
    if not imps:
        empty_state("Bu düğüm için etki analizi kaydı yok.")
    for i in range(0, len(imps), 4):
        cols = st.columns(4)
        for c, imp in zip(cols, imps[i:i + 4]):
            with c:
                cat = imp["category"]
                html_block(f'<div class="ts-card purple"><div class="meta">{ICONS.get(cat, "")} VARSAYIMSAL</div>'
                           f'<h4>{ESC(IMPACT_LABELS_TR[cat])}</h4><p>{ESC(imp["change"])}</p></div>')
                with st.expander("Ayrıntı"):
                    st.markdown(f"**Gerekçe:** {ESC(imp['rationale'])}")
                    for lab, key in [("Doğrudan etkiler", "direct_effects"), ("Dolaylı etkiler", "indirect_effects"),
                                     ("Belirsizlikler", "uncertainties"), ("Alternatif sonuç ihtimalleri", "alternative_outcomes")]:
                        if imp.get(key):
                            st.markdown(f"**{lab}**")
                            for x in imp[key]:
                                st.markdown(f"- {ESC(x)}")

    section("Gerçek tarih ↔ alternatif tarih")
    real = [e for e in eng.real_timeline(ev["id"]) if e.year >= (node.window_start or 0) - 5]
    alt = [e for e in node.timeline if e.kind != "historical"]
    c1, c2 = st.columns(2)
    with c1:
        html_block('<div class="ts-card gold"><h4>Gerçekte ne oldu?</h4><div class="meta">Kaynaklı kayıtlar</div></div>')
        html_block(timeline_list(real, max_desc=240))
    with c2:
        html_block('<div class="ts-card purple"><h4>Bu dalda ne olabilirdi?</h4><div class="meta">Varsayımsal senaryo</div></div>')
        html_block(timeline_list(alt, show_sources=False, max_desc=240))

    section("Vadelere göre sonuçlar")
    tabs = st.tabs([HORIZON_LABELS_TR[h] for h in ("short", "medium", "long")])
    for tab, h in zip(tabs, ("short", "medium", "long")):
        with tab:
            evs = [e for e in node.timeline if e.kind == "hypothetical" and e.horizon == h]
            if not evs:
                empty_state("Bu vadede olay yok.")
            for e in evs:
                html_block(f'<div class="ts-card purple"><div class="meta">{e.year} · kesinlik: {ESC(e.certainty)} · '
                           f'{badge("VARSAYIMSAL", "hyp")}</div><h4>{ESC(e.title)}</h4><p>{ESC(e.description)}</p>'
                           f'<div class="meta">Neden: {ESC(e.rationale)}</div></div>')
