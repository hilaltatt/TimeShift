"""Sayfa 5 – Neden-Sonuç Haritası."""
from __future__ import annotations

import streamlit as st

from core.knowledge_graph import NODE_CLASS_LABELS, RELATION_LABELS, build_causal_graph, check_graph
from ui.components.common import ESC, badge, disclaimer, empty_state, goto, html_block, section
from ui.components.session import current_tree, get_engine
from ui.visualizations.charts import causal_figure


def render() -> None:
    eng, err = get_engine()
    st.markdown("## Neden-Sonuç Haritası")
    if eng is None:
        st.error(err)
        return
    tree = current_tree(eng)
    node = tree.get(st.session_state.get("node_id") or tree.root_id) if tree else None
    if node is None or node.is_root:
        empty_state("Harita için bir müdahale düğümü seçin.")
        if st.button("Zaman Yolculuğu Merkezi", type="primary"):
            goto("zaman-yolculugu")
        return
    disclaimer(eng.storage.get_simulation(tree.simulation_id)["mode"])
    G = build_causal_graph(node)
    st.caption("Renkler: mor = müdahale · altın = gerçek tarih · turkuaz = doğrudan etki · mavi = dolaylı etki · gri = belirsiz. "
               "Kesikli mor çizgi varsayımsal neden-sonuç, düz altın çizgi kaynakla desteklenen ilişki, noktalı gri çizgi yalnızca zaman sırasıdır.")
    classes = st.multiselect("Kategori filtresi", list(NODE_CLASS_LABELS), default=list(NODE_CLASS_LABELS),
                             format_func=lambda k: NODE_CLASS_LABELS[k])
    sel = st.plotly_chart(causal_figure(G, set(classes)), width="stretch", on_select="rerun",
                          selection_mode="points", key="causal_chart",
                          config={"displaylogo": False, "scrollZoom": True})
    try:
        pts = sel["selection"]["points"]
    except (TypeError, KeyError):
        pts = []
    picked = pts[0].get("customdata") if pts else None
    ids = [n for n in sorted(G.nodes, key=lambda n: G.nodes[n]["year"]) if G.nodes[n]["node_class"] in classes]
    if not ids:
        empty_state("Seçili kategorilerde düğüm yok.")
        return
    idx = ids.index(picked) if picked in ids else 0
    nid = st.selectbox("Düğüm incele", ids, index=idx,
                       format_func=lambda n: f"{G.nodes[n]['year']} · {G.nodes[n]['title'][:70]}")
    d = G.nodes[nid]
    c1, c2 = st.columns([3, 2])
    with c1:
        html_block(f'<div class="ts-card {"gold" if d["kind"] == "historical" else "purple"}"><div class="meta">{d["year"]} · '
                   f'{ESC(NODE_CLASS_LABELS[d["node_class"]])}</div><h4>{ESC(d["title"])}</h4><p>{ESC(d["description"])}</p>'
                   f'<div class="meta">Gerekçe: {ESC(d["rationale"])}</div>'
                   + "".join(badge(s, "real") for s in d["source_ids"]) + "</div>")
    with c2:
        st.markdown("**Gelen bağlantılar**")
        for u, _, ed in G.in_edges(nid, data=True):
            st.markdown(f"- {ESC(G.nodes[u]['title'][:60])} · _{RELATION_LABELS[ed['relation']]}_")
        st.markdown("**Giden bağlantılar**")
        for _, v, ed in G.out_edges(nid, data=True):
            st.markdown(f"- {ESC(G.nodes[v]['title'][:60])} · _{RELATION_LABELS[ed['relation']]}_")
    section("Grafik kontrolleri")
    chk = check_graph(G, node.causal_links)
    html_block(badge("Döngü yok (DAG)" if chk["is_dag"] else f"{len(chk['cycles'])} döngü", "ok" if chk["is_dag"] else "err")
               + badge(f"{len(chk['missing_nodes'])} eksik düğüm", "ok" if not chk["missing_nodes"] else "err")
               + badge(f"{len(chk['temporal_inversions'])} zamansal ters bağlantı", "ok" if not chk["temporal_inversions"] else "err")
               + badge(f"{chk['n_nodes']} düğüm · {chk['n_edges']} bağlantı", "muted"))
    st.caption(chk["note"])
