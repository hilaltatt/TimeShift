"""Sayfa 8 – Proje Hakkında."""
from __future__ import annotations

import streamlit as st

from config import ROOT
from ui.components.common import html_block, section


def render() -> None:
    st.markdown("## Proje Hakkında")
    html_block('<div class="ts-card gold"><h4>TimeShift – Tarihi Değiştiren Yapay Zekâ</h4><p>Gazi Üniversitesi Bilgisayar '
               'Mühendisliği, Yapay Zekâya Giriş dersi projesi. Kullanıcı gerçek bir tarihsel kırılma noktasına müdahale eder; '
               'çoklu ajan sistemi bu kararın olası sonuçlarını kaynaklı gerçek tarih ile varsayımsal senaryoyu ayırarak '
               'açıklanabilir biçimde üretir.</p></div>')
    section("Tarihsel gerçek ile karşıolgusal simülasyon arasındaki fark")
    c1, c2 = st.columns(2)
    with c1:
        html_block('<div class="ts-card gold"><h4>Gerçek tarih (altın)</h4><p>Bilgi tabanındaki kaynaklı kayıtlardan gelir. '
                   'Her kayıt bir source_id ve açık erişimli kaynak bağlantısı taşır. Tarih uzmanı ajanı yalnızca bu kayıtlara '
                   'dayanır; kaynakta olmayan iddialar "belirsiz" olarak işaretlenir.</p></div>')
    with c2:
        html_block('<div class="ts-card purple"><h4>Karşıolgusal senaryo (mor/turkuaz)</h4><p>Bir "ya şöyle olsaydı?" '
                   'sorusuna verilen varsayımsal yanıttır. Gerçekleşme olasılığı ölçülmez; tutarlılık denetiminden geçmesi '
                   'tarihsel olarak doğru olduğu anlamına gelmez. Amaç neden-sonuç düşüncesini keşfetmektir.</p></div>')
    section("Yöntemler")
    st.markdown("""
- **LLM:** Google Gemini (ücretsiz katman, structured output + Pydantic şemaları)
- **Çoklu ajan sistemi:** LangGraph StateGraph, 4 ayrı ajan + kural tabanlı doğrulayıcı, ≤2 düzeltme turu (geri besleme döngüsü)
- **RAG:** TF-IDF, cosine benzerliği, Top-K, olay kimliği ve tarih aralığı filtreleri, TR→EN sorgu genişletme
- **Bilgi temsili:** NetworkX yönlü neden-sonuç grafiği, kenar türleri ve köken (kaynak/model/sistem)
- **Durum uzayı:** dallanan karar ağacı, BFS (seviye dolaşımı), DFS (alt ağaç), kökten yola karar geçmişi
- **Few-shot prompting:** senaryo ajanına yapı örnekleri (değerlendirme verisi hariç tutulur)
- **Açıklanabilirlik:** her olayda nedensel gerekçe, her gerçek bilgide kaynak kimliği, ajan yürütme kayıtları
""")
    section("Sınırlılıklar")
    lim = ROOT / "LIMITATIONS.md"
    st.markdown(lim.read_text(encoding="utf-8") if lim.exists() else "LIMITATIONS.md bulunamadı.")
