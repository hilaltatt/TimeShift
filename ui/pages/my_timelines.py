"""Sayfa 6 – Zaman Çizelgesi Arşivim."""
from __future__ import annotations

import streamlit as st

from core.search_algorithms import bfs_order, leaves
from database.storage import export_html, export_json
from ui.components.common import ESC, badge, empty_state, goto, html_block
from ui.components.session import MODE_LABELS, get_engine, open_simulation

STATUS_TR = {"passed": "Denetimden geçti", "critic_warnings": "Denetçi uyarılı", "root": "Yalnızca gerçek tarih"}


def _preview(tree, eng) -> str:
    node = tree.get(leaves(tree)[-1])
    evs = [e for e in node.timeline]
    if not evs:
        return ""
    lo, hi = min(e.year for e in evs), max(e.year for e in evs)
    span = max(1, hi - lo)
    dots = "".join(
        f'<span title="{e.year} {ESC(e.title)}" style="position:absolute;left:{(e.year - lo) / span * 96 + 2:.1f}%;'
        f'top:4px;width:8px;height:8px;border-radius:50%;background:'
        f'{"#D4AF37" if e.kind == "historical" else ("#2DD4BF" if e.kind == "intervention" else "#8B5CF6")}"></span>'
        for e in evs)
    return (f'<div style="position:relative;height:16px;margin:10px 0 4px;border-bottom:1px solid rgba(212,175,55,.3)">{dots}</div>'
            f'<div class="meta">{lo} — {hi}</div>')


def render() -> None:
    eng, err = get_engine()
    st.markdown("## Zaman Çizelgesi Arşivim")
    if eng is None:
        st.error(err)
        return
    sims = eng.storage.list_simulations()
    if not sims:
        empty_state("Henüz oluşturulmuş alternatif evren yok. Tarih Arşivi'nden bir olay seçerek başlayın.")
        if st.button("Tarih Arşivi", type="primary"):
            goto("arsiv")
        return
    st.caption(f"{len(sims)} simülasyon · yerel SQLite veritabanı")
    for s in sims:
        tree = eng.load_tree(s["simulation_id"])
        last_leaf = leaves(tree)[-1]
        last_node = tree.get(last_leaf)
        with st.container():
            c1, c2 = st.columns([3, 2])
            with c1:
                html_block(f'<div class="ts-card purple"><div class="meta">{ESC(s["created_at"][:16].replace("T", " "))} · '
                           f'{ESC(MODE_LABELS.get(s["mode"], s["mode"]))}</div><h4>{ESC(s["title"])}</h4>'
                           + badge(f'{s["n_interventions"]} müdahale', "hyp") + badge(f'{len(leaves(tree))} dal', "iv")
                           + badge(STATUS_TR.get(last_node.validation_status, last_node.validation_status), "ok")
                           + _preview(tree, eng) + "</div>")
            with c2:
                if st.button("Simülasyona devam et", key=f"cont_{s['simulation_id']}", width="stretch", type="primary"):
                    open_simulation(s["simulation_id"], last_leaf, s["event_id"])
                    goto("zaman-yolculugu")
                order = bfs_order(tree)
                pick = st.selectbox("Bu düğümden yeni dal oluştur", order, key=f"br_{s['simulation_id']}",
                                    format_func=lambda n, t=tree: "Kök · gerçek tarih" if t.get(n).is_root
                                    else f"{t.get(n).depth}. müdahale · {t.get(n).intervention_year} · {(t.get(n).intervention or '')[:40]}")
                if st.button("Dal oluştur", key=f"branch_{s['simulation_id']}", width="stretch"):
                    open_simulation(s["simulation_id"], pick, s["event_id"])
                    goto("zaman-yolculugu")
                d1, d2 = st.columns(2)
                with d1:
                    st.download_button("JSON", export_json(eng.storage, s["simulation_id"]), file_name=f"{s['simulation_id']}.json",
                                       mime="application/json", key=f"j_{s['simulation_id']}", width="stretch")
                with d2:
                    st.download_button("HTML rapor", export_html(eng.storage, s["simulation_id"]), file_name=f"{s['simulation_id']}.html",
                                       mime="text/html", key=f"h_{s['simulation_id']}", width="stretch")
