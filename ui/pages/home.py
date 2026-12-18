"""Sayfa 1 – Ana Sayfa."""
from __future__ import annotations

import streamlit as st

from ui.components.common import CATEGORIES, ESC, goto, html_block, section
from ui.components.session import get_engine

PORTAL_SVG = """
<svg class="ts-portal" viewBox="0 0 400 400" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Zaman portalı">
 <defs>
  <radialGradient id="g1" cx="50%" cy="50%" r="50%"><stop offset="0%" stop-color="#8B5CF6" stop-opacity=".55"/>
   <stop offset="60%" stop-color="#2DD4BF" stop-opacity=".12"/><stop offset="100%" stop-color="#0B1020" stop-opacity="0"/></radialGradient>
 </defs>
 <circle class="glow" cx="200" cy="200" r="190" fill="url(#g1)"/>
 <g class="ring r1"><circle cx="200" cy="200" r="168" fill="none" stroke="#D4AF37" stroke-opacity=".55" stroke-width="1.2"/>
  <g stroke="#D4AF37" stroke-width="2">
   <line x1="200" y1="28" x2="200" y2="44"/><line x1="200" y1="356" x2="200" y2="372"/>
   <line x1="28" y1="200" x2="44" y2="200"/><line x1="356" y1="200" x2="372" y2="200"/></g>
  <g fill="#D4AF37" font-family="Cinzel, Georgia, serif" font-size="13" text-anchor="middle">
   <text x="200" y="62">MCDLIII</text><text x="200" y="350">MCMLXIX</text>
   <text x="74" y="204">MDCCLXXXIX</text><text x="326" y="204">MCMLVII</text></g></g>
 <g class="ring r2"><circle cx="200" cy="200" r="130" fill="none" stroke="#8B5CF6" stroke-opacity=".7" stroke-dasharray="4 10" stroke-width="2"/></g>
 <g class="ring r3"><circle cx="200" cy="200" r="96" fill="none" stroke="#2DD4BF" stroke-opacity=".7" stroke-width="1.5"/>
  <circle cx="200" cy="104" r="5" fill="#2DD4BF"/><circle cx="296" cy="200" r="3" fill="#D4AF37"/></g>
 <circle cx="200" cy="200" r="58" fill="#0B1020" stroke="#D4AF37" stroke-width="1.5"/>
 <path d="M178 172 h44 l-18 28 l18 28 h-44 l18 -28 z" fill="none" stroke="#F1E9D2" stroke-width="2" stroke-linejoin="round"/>
 <path d="M188 222 h24 l-12 -14 z" fill="#D4AF37"/>
</svg>"""

FEATURES = [
    ("Dört uzman ajan", "Tarih uzmanı, senaryo üretici, etki analisti ve tutarlılık denetçisi LangGraph ile koşullu bir akışta çalışır."),
    ("Kaynaklı gerçek tarih", "TF-IDF tabanlı RAG; her gerçek bilgi bir kaynak kimliği taşır, kaynak yoksa uydurulmaz."),
    ("Dallanan zaman çizelgeleri", "Her karar yeni bir durumdur. Geçmiş bir düğüme dönüp yeni dal açabilir, BFS/DFS ile durum uzayını gezebilirsiniz."),
    ("Kural tabanlı denetim", "12 bağımsız Python kuralı kronolojiyi, kaynakları ve önceki kararları denetler; en fazla 2 düzeltme turu."),
]


def render() -> None:
    eng, err = get_engine()
    html_block(f"""
    <section class="ts-hero">
      <div>
        <div class="kicker">TIMESHIFT · TARİHİ YENİDEN YAZ</div>
        <h1>Tarih yazıldı.<br><em>Peki ya yeniden yazılabilseydi?</em></h1>
        <p class="lead">Geçmişin kırılma noktalarını keşfet, kararlarını değiştir ve yapay zekâ ile alternatif zaman çizelgeleri oluştur.</p>
      </div>
      <div>{PORTAL_SVG}</div>
    </section>""")
    c1, c2, _ = st.columns([1.3, 1, 3])
    with c1:
        if st.button("Zaman Yolculuğuna Başla  →", type="primary", width="stretch"):
            goto("arsiv")
    with c2:
        if st.button("Nasıl çalışır?", width="stretch"):
            goto("yz-lab")

    st.write("")
    section("Veri tabanında")
    if err or eng is None:
        st.warning(f"Motor başlatılamadı: {err}")
        return
    counts = eng.storage.counts()
    cats = {e["category"] for e in eng.retriever.events}
    stats = [(counts["events"], "Tarihsel olay"), (counts["sources"], "Kaynaklı bilgi parçası"),
             (len(cats), "Kategori"), (counts["simulations"], "Bu bilgisayarda oluşturulan simülasyon")]
    cols = st.columns(4)
    for c, (n, label) in zip(cols, stats):
        with c:
            html_block(f'<div class="ts-card ts-stat"><div class="n">{n}</div><div class="l">{ESC(label)}</div></div>')
    st.caption("Sayılar yerel SQLite veritabanından anlık okunur.")

    section("Özellikler")
    cols = st.columns(4)
    for c, (t, d) in zip(cols, FEATURES):
        with c:
            html_block(f'<div class="ts-card gold"><h4>{ESC(t)}</h4><p>{ESC(d)}</p></div>')
    section("Kategoriler")
    st.markdown(" ".join(f"`{v}`" for v in CATEGORIES.values()))
