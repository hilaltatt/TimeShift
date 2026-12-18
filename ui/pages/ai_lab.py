"""Sayfa 7 – Yapay Zekâ Laboratuvarı (akademik sunum sayfası)."""
from __future__ import annotations

import json

import pandas as pd
import plotly.express as px
import streamlit as st

from config import PROCESSED_DIR, RESULTS_DIR
from core.search_algorithms import bfs_levels, dfs_preorder, list_branches
from ui.components.common import AGENTS, ESC, html_block, section
from ui.components.session import MODE_LABELS, current_tree, get_engine

ARCH_DOT = """digraph G {
 rankdir=LR; bgcolor="transparent"; node [shape=box style="rounded,filled" fontname="Helvetica" fontcolor="#F1E9D2" color="#D4AF37" fillcolor="#151C30"];
 edge [color="#A8A6B8" fontcolor="#A8A6B8" fontname="Helvetica" fontsize=10];
 U [label="Kullanıcı müdahalesi" color="#2DD4BF"];
 R [label="RAG\\nTF-IDF + cosine\\nolay/tarih filtresi"]; KB [label="Kaynaklı bilgi tabanı\\n(source_id)" shape=cylinder];
 H [label="Historian\\n(gerçek tarih)"]; S [label="Scenario Generator\\n(varsayımsal)" color="#8B5CF6"];
 I [label="Impact Analyzer\\n8 kategori" color="#8B5CF6"]; C [label="Consistency Critic\\n(LLM)" color="#8B5CF6"];
 V [label="Rule Validator\\n12 Python kuralı" color="#2DD4BF"]; DB [label="SQLite\\nkarar ağacı" shape=cylinder];
 U -> H; KB -> R -> H; H -> S -> I -> C -> V; V -> S [label="hata → düzeltme (≤2 tur)" style=dashed color="#F87171"];
 V -> DB [label="geçti"];
}"""

RAG_DOT = """digraph R { rankdir=LR; bgcolor="transparent"; node [shape=box style="rounded,filled" fontname="Helvetica" fontcolor="#F1E9D2" color="#D4AF37" fillcolor="#151C30"]; edge [color="#A8A6B8"];
 q [label="Türkçe sorgu"]; e [label="Olay tespiti\\n(TR anahtar kelime)"]; x [label="Sorgu genişletme\\nTR→EN sözlük + olay EN kelimeleri"];
 v [label="TF-IDF (1-2 gram)"]; f [label="Metadata filtre\\nevent_id + yıl aralığı"]; k [label="Top-K + eşik\\n(boşsa kaynak uydurulmaz)"];
 q -> e -> x -> v -> f -> k; }"""


def _not_measured() -> None:
    html_block('<div class="ts-empty">Henüz ölçülmedi</div>')


def render() -> None:
    eng, err = get_engine()
    st.markdown("## Yapay Zekâ Laboratuvarı")
    st.caption("Bu sayfadaki tüm sayılar yerel kayıtlardan okunur; ölçülmemiş metrikler için değer gösterilmez.")
    if eng is None:
        st.error(err)
        return

    section("Çoklu ajan mimarisi (LangGraph StateGraph)")
    st.graphviz_chart(ARCH_DOT, width="stretch")
    cols = st.columns(5)
    for c, (k, n, r) in zip(cols, AGENTS):
        with c:
            html_block(f'<div class="ts-card"><h4>{ESC(n)}</h4><p>{ESC(r)}</p></div>')

    section("RAG iş akışı")
    st.graphviz_chart(RAG_DOT, width="stretch")
    c1, c2 = st.columns([2, 3])
    with c1:
        q = st.text_input("RAG'i dene", value="İstanbul'un fethi topçular")
    with c2:
        st.caption("Skor cosine benzerliğidir, tarihsel doğruluk yüzdesi değildir.")
    if q:
        res = eng.retriever.search(q, k=5)
        if res:
            st.dataframe(pd.DataFrame([{"source_id": r.source_id, "başlık": r.title, "olay": r.event_id,
                                        "yıl": f"{r.start_year}–{r.end_year}", "skor": r.score, "url": r.url} for r in res]),
                         width="stretch", hide_index=True)
        else:
            st.info("Eşik üzerinde kayıt bulunamadı – sahte kaynak üretilmez.")

    section("Veri setleri")
    status_file = PROCESSED_DIR / "dataset_status.json"
    if status_file.exists():
        st.dataframe(pd.DataFrame(json.loads(status_file.read_text(encoding="utf-8"))), width="stretch", hide_index=True)
    else:
        _not_measured()
    st.caption("Ayrıntı: DATASET_ANALYSIS.md")

    section("Kullanılan LLM")
    html_block(f'<div class="ts-card"><b>{ESC(MODE_LABELS[eng.mode])}</b> · model: <code>{ESC(eng.llm.model_name)}</code>'
               f'<div class="meta">Gerçek çıkarım: {"evet" if eng.llm.is_real_inference else "hayır (şablon/mock)"}</div></div>')

    section("Durum uzayı arama algoritmaları")
    tree = current_tree(eng)
    if tree is None or len(tree) < 2:
        st.caption("Bir simülasyon açıp en az bir müdahale yaptığınızda BFS/DFS çıktıları burada görünür.")
    else:
        lab = lambda n: "kök" if tree.get(n).is_root else f"{tree.get(n).depth}:{tree.get(n).intervention_year}"  # noqa: E731
        c1, c2, c3 = st.columns(3)
        with c1:
            st.markdown("**BFS – seviyeler**")
            for i, lvl in enumerate(bfs_levels(tree)):
                st.markdown(f"Seviye {i}: " + ", ".join(lab(n) for n in lvl))
        with c2:
            st.markdown("**DFS – önce-sıra (preorder)**")
            st.markdown(" → ".join(lab(n) for n in dfs_preorder(tree)))
        with c3:
            st.markdown("**Alternatif dallar (kök → yaprak)**")
            for b in list_branches(tree):
                st.markdown("- " + " → ".join(lab(n) for n in b))

    section("Gerçek deney sonuçları")
    summ = RESULTS_DIR / "summary.csv"
    if summ.exists():
        df = pd.read_csv(summ)
        df = df[df["mode"] == "live"] if "mode" in df.columns else df
        if df.empty:
            _not_measured()
        else:
            st.dataframe(df, width="stretch", hide_index=True)
            num = [c for c in df.columns if c not in ("experiment", "mode", "model", "n")]
            metric = st.selectbox("Karşılaştırma metriği", num)
            st.plotly_chart(px.bar(df, x="experiment", y=metric, color="experiment",
                                   color_discrete_sequence=["#6B7280", "#D4AF37", "#2DD4BF", "#8B5CF6"]),
                            width="stretch")
    else:
        _not_measured()
    st.caption("Yalnızca Live Mode (Gemini) deneyleri gösterilir; demo ve mock sonuçları akademik ölçümlere dahil edilmez.")

    section("Yanıt süreleri ve API kullanımı (yalnızca Live Mode)")
    ex = pd.DataFrame(eng.storage.executions(real_only=True))
    if ex.empty:
        _not_measured()
    else:
        agg = ex[ex.status == "ok"].groupby("agent").agg(çalıştırma=("agent", "size"), ort_süre_sn=("duration_s", "mean"),
                                                          önbellek=("cached", "sum")).reset_index()
        st.dataframe(agg, width="stretch", hide_index=True)
    usage = eng.storage.api_usage_summary()
    c = st.columns(4)
    c[0].metric("Toplam API isteği (yerel)", usage["total_requests"])
    c[1].metric("Bugün", usage["today_requests"])
    c[2].metric("Girdi token", usage["input_tokens"])
    c[3].metric("Çıktı token", usage["output_tokens"])
