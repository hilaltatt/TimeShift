"""Sayfa 2 – Tarih Arşivi."""
from __future__ import annotations

import streamlit as st

from core.retriever import normalize
from ui.components.common import CATEGORIES, ESC, empty_state, goto, html_block, icon_svg, section
from ui.components.session import get_engine


def _matches(e: dict, q: str) -> bool:
    if not q:
        return True
    hay = normalize(" ".join([e["name_tr"], e["name_en"], e["short_desc_tr"], " ".join(e["keywords_tr"]),
                              " ".join(e["actors"]), str(e["year"])]))
    return all(tok in hay for tok in normalize(q).split())


def render() -> None:
    eng, err = get_engine()
    st.markdown("## Tarih Arşivi")
    st.caption("Bir kırılma noktası seç. Kartlardaki bilgiler kaynaklı bilgi tabanından gelir.")
    if eng is None:
        st.error(err)
        return
    c1, c2 = st.columns([2, 3])
    with c1:
        q = st.text_input("Ara", placeholder="ör. Apollo, matbaa, 1789, Gorbaçov…", label_visibility="collapsed")
    with c2:
        cats = st.pills("Kategori", list(CATEGORIES), format_func=lambda k: CATEGORIES[k], selection_mode="multi",
                        label_visibility="collapsed")
    events = [e for e in eng.retriever.events if _matches(e, q) and (not cats or e["category"] in cats)]
    events.sort(key=lambda e: e["year"])
    section(f"{len(events)} olay")
    if not events:
        empty_state("Aramanızla eşleşen olay bulunamadı. Filtreleri temizlemeyi deneyin.")
        return
    per_row = 3
    for i in range(0, len(events), per_row):
        cols = st.columns(per_row)
        for c, e in zip(cols, events[i:i + per_row]):
            with c:
                n_src = len(eng.retriever.event_chunks(e["id"]))
                html_block(f"""<div class="ts-card ts-event-card">
                  <div class="img">{icon_svg(e['category'])}</div>
                  <div class="body"><span class="year">{e['year']}</span>
                  <span class="ts-badge real">{ESC(CATEGORIES[e['category']])}</span>
                  <h4>{ESC(e['name_tr'])}</h4><div class="meta">{ESC(e['date'])} · {n_src} kaynak parçası</div>
                  <p>{ESC(e['short_desc_tr'])}</p></div></div>""")
                if st.button("Keşfet →", key=f"explore_{e['id']}", width="stretch"):
                    st.session_state.event_id = e["id"]
                    st.session_state.sim_id = None
                    st.session_state.node_id = None
                    st.session_state.last_result = None
                    goto("zaman-yolculugu")
