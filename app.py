"""TimeShift – Tarihi Değiştiren Yapay Zekâ. Başlatma: streamlit run app.py"""
from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ui.components.common import load_css  # noqa: E402
from ui.components.session import MODE_LABELS, init_state, live_available  # noqa: E402
from ui.pages import about, ai_lab, analysis, archive, causal_map, home, my_timelines, simulator  # noqa: E402

st.set_page_config(page_title="TimeShift · Tarihi Yeniden Yaz", page_icon="⏳", layout="wide",
                   initial_sidebar_state="collapsed")
load_css()
init_state()

PAGES = [
    st.Page(home.render, title="Ana Sayfa", icon="🏛️", url_path="home", default=True),
    st.Page(archive.render, title="Tarih Arşivi", icon="📜", url_path="arsiv"),
    st.Page(simulator.render, title="Zaman Yolculuğu", icon="⏳", url_path="zaman-yolculugu"),
    st.Page(analysis.render, title="Alternatif Dünya", icon="🌍", url_path="alternatif-dunya"),
    st.Page(causal_map.render, title="Neden-Sonuç", icon="🕸️", url_path="neden-sonuc"),
    st.Page(my_timelines.render, title="Arşivim", icon="🗂️", url_path="arsivim"),
    st.Page(ai_lab.render, title="YZ Laboratuvarı", icon="🧪", url_path="yz-lab"),
    st.Page(about.render, title="Hakkında", icon="ℹ️", url_path="hakkinda"),
]
nav = st.navigation(PAGES, position="hidden")
st.session_state["_pages"] = {p.url_path: p for p in PAGES}

# ---------------------------------------------------------------- üst bar
top = st.columns([6, 1.4], vertical_alignment="center")
with top[0]:
    st.markdown('<div class="ts-brand"><span class="logo">TIMESHIFT</span>'
                '<span class="sub">Tarihi Yeniden Yaz · Rewrite the Timeline.</span></div>', unsafe_allow_html=True)
with top[1]:
    with st.popover(f"⚙️ {MODE_LABELS[st.session_state.mode].split(' ·')[0]} modu", width="stretch"):
        ok, info = live_available()
        options = ["live", "demo", "test"] if ok else ["demo", "test"]
        cur = st.session_state.mode if st.session_state.mode in options else options[0]
        choice = st.radio("Çalışma modu", options, index=options.index(cur), format_func=lambda m: MODE_LABELS[m])
        if choice != st.session_state.mode:
            st.session_state.mode = choice
            st.rerun()
        if ok:
            st.caption(f"Model: `{info}` (.env → GEMINI_MODEL)")
        else:
            st.caption(f"Live Mode kapalı: {info}. README → 'Ücretsiz API yapılandırması'.")
        st.caption("Demo/Test çıktıları gerçek yapay zekâ çıkarımı değildir.")
SHORT = {"zaman-yolculugu": "Yolculuk", "alternatif-dunya": "Analiz", "yz-lab": "YZ Lab"}
cols = st.columns(len(PAGES))
for c, p in zip(cols, PAGES):
    with c:
        st.page_link(p, label=SHORT.get(p.url_path, p.title), icon=p.icon)
st.markdown('<div class="ts-navline"></div>', unsafe_allow_html=True)

nav.run()
