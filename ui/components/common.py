"""Ortak arayüz bileşenleri. Kullanıcı metni ve LLM çıktıları HER ZAMAN html.escape ile
işlenir (XSS koruması); yalnızca bu modülde üretilen sabit HTML iskeleti escape edilmez."""
from __future__ import annotations

import html
from pathlib import Path

import streamlit as st

from config import ROOT

ESC = html.escape
CATEGORIES = {
    "science_tech": "Bilim ve Teknoloji",
    "war_politics": "Savaş ve Siyaset",
    "exploration": "Keşifler",
    "social": "Toplumsal Dönüşümler",
    "culture": "Kültür ve Sanat",
}
AGENTS = [
    ("historian", "Tarih Uzmanı", "RAG ile kaynaklı tarihsel bağlam"),
    ("scenario_generator", "Senaryo Üretici", "Varsayımsal zaman çizelgesi"),
    ("impact_analyzer", "Etki Analisti", "8 alanda etki analizi"),
    ("critic", "Tutarlılık Denetçisi", "LLM tabanlı tutarlılık denetimi"),
    ("rule_validator", "Kural Denetimi", "12 yapısal Python kuralı (LLM değil)"),
]
STATUS_TR = {"idle": "Beklemede", "running": "Çalışıyor", "done": "Tamamlandı", "error": "Hata"}


def load_css() -> None:
    css = (ROOT / "ui" / "styles" / "theme.css").read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def html_block(markup: str) -> None:
    st.markdown(markup, unsafe_allow_html=True)


def icon_svg(category: str) -> str:
    p = ROOT / "assets" / "icons" / f"{category}.svg"
    return p.read_text(encoding="utf-8") if p.exists() else ""


def section(title: str) -> None:
    html_block(f'<div class="ts-section-title">{ESC(title)}</div>')


def badge(text: str, kind: str = "muted") -> str:
    return f'<span class="ts-badge {ESC(kind)}">{ESC(text)}</span>'


def kind_badge(kind: str) -> str:
    return {"historical": badge("GERÇEK TARİH", "real"), "hypothetical": badge("VARSAYIMSAL", "hyp"),
            "intervention": badge("MÜDAHALE", "iv")}.get(kind, badge(kind))


def card(title: str, body: str = "", meta: str = "", tone: str = "", extra_html: str = "") -> None:
    html_block(f'<div class="ts-card {ESC(tone)}"><h4>{ESC(title)}</h4>'
               + (f'<div class="meta">{ESC(meta)}</div>' if meta else "")
               + (f"<p>{ESC(body)}</p>" if body else "") + extra_html + "</div>")


def timeline_list(events, show_sources: bool = True, max_desc: int = 220) -> str:
    items = []
    for e in events:
        src = ""
        if show_sources and e.source_ids:
            src = " " + " ".join(badge(s, "real") for s in e.source_ids)
        desc = e.description if len(e.description) <= max_desc else e.description[:max_desc] + "…"
        items.append(f'<div class="ts-tl-item {ESC(e.kind)}"><span class="y">{e.year}</span>{kind_badge(e.kind)}'
                     f'<div class="t">{ESC(e.title)}</div><div class="d">{ESC(desc)}</div>{src}</div>')
    return '<div class="ts-tl">' + "".join(items) + "</div>"


def disclaimer(mode: str) -> None:
    if mode in ("demo", "test"):
        html_block('<div class="ts-disclaimer demo"><b>ÖRNEK MOD:</b> Bu ekrandaki alternatif tarih içerikleri '
                   'şablonla üretilmiş örnek kayıtlardır; gerçek yapay zekâ çıkarımı değildir ve akademik '
                   'ölçümlere dahil edilmez.</div>')
    else:
        html_block('<div class="ts-disclaimer">Mor/turkuaz içerikler <b>varsayımsaldır</b> (Gemini ile üretildi). '
                   'Altın renkli kayıtlar kaynaklı gerçek tarihtir. Denetimden geçmek kesin doğruluk anlamına gelmez.</div>')


def empty_state(text: str) -> None:
    html_block(f'<div class="ts-empty">{ESC(text)}</div>')


def agent_card(key: str, name: str, role: str, status: str = "idle", detail: str = "") -> str:
    return (f'<div class="ts-card"><div class="ts-agent"><div class="dot {ESC(status)}"></div><div>'
            f'<div class="name">{ESC(name)}</div><div class="role">{ESC(role)}</div>'
            f'<div class="meta">{ESC(STATUS_TR.get(status, status))}{(" · " + ESC(detail)) if detail else ""}</div>'
            f"</div></div></div>")


def asset_path(*parts: str) -> Path:
    return ROOT.joinpath("assets", *parts)


def goto(url_path: str) -> None:
    """Sayfalar arası programatik geçiş (app.py PAGES kaydını kullanır)."""
    pages = st.session_state.get("_pages", {})
    if url_path in pages:
        st.switch_page(pages[url_path])
