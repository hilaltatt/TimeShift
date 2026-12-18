# TimeShift – Devam Rehberi (ekip için)

Son güncelleme: 18 Aralık 2026. Projeyi devralan kişinin önce bu dosyayı, sonra `PROGRESS.md`'yi okuması yeterli.

## 1. Proje ne durumda? (kısa cevap)

**Çalışan bir sistem var, akademik deney sonuçları henüz yok.**

| Parça | Durum |
|---|---|
| Kod (4 ajan, LangGraph, RAG, 12 kural, karar ağacı BFS/DFS, neden-sonuç grafiği, SQLite) | ✅ Bitti |
| Arayüz (8 sayfa, tema) | ✅ Bitti |
| Otomatik testler | ✅ 50 test geçiyor (`python -m pytest`) |
| Gemini bağlantısı | ✅ Çalışıyor (`gemini-3.1-flash-lite`) |
| İlk canlı simülasyon | ✅ 18 Aralık'ta yapıldı (Sputnik → "R-7 başarısız olur") |
| Hugging Face veri setleri (counterfactual, WhatIfBench) | ❌ İndirilmedi |
| A/B/C/D deneyleri | ❌ Henüz ölçülmedi |
| İnsan değerlendirmesi | ❌ Ekip yapacak |
| Rapor/sunum | ❌ Yazılmadı |

## 2. Bilgisayarında çalıştırma

Gereken: Python 3.11 veya üstü (3.15 ile de test edildi).

```powershell
cd <proje klasörü>\TimeShift
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m pytest            # 50 passed görmelisin
```
Uygulamayı başlatmak için: **`baslat.bat` dosyasına çift tıkla** (eski oturumları kapatır, tarayıcıyı açar).
Ya da: `streamlit run app.py` → http://localhost:8501

`Activate.ps1` hata verirse: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

## 3. API anahtarı (önemli)

* `.env` dosyası Git'e ve paylaşılan klasörlere **konmaz**; içinde kişisel API anahtarı var. Anahtarı WhatsApp'tan, sohbetten vb. **paylaşmayın**.
* Devralan kişi kendi ücretsiz anahtarını alır: https://aistudio.google.com → Get API key → Create API key (faturalandırma açmayın).
* `.env.example` dosyasını `.env` olarak kopyalayıp şunları yazın:
  ```
  GEMINI_API_KEY=<kendi anahtarın>
  GEMINI_MODEL=gemini-3.1-flash-lite
  TIMESHIFT_MODE=live
  GEMINI_RPM_LIMIT=5
  GEMINI_RPD_LIMIT=20
  ```
* Hangi modellerin hesabında çalıştığını görmek için: `python scripts\test_api.py --probe`
  (Bizim hesapta 2.5 serisi 404 verdi, 3.5-flash-lite zaman zaman 503 "aşırı yoğun" verdi.)
* **Deneylerin hepsi aynı modelle yapılmalı** (`gemini-3.1-flash-lite`), yoksa sonuçlar karşılaştırılamaz.
* Ücretsiz kota bizim projede: **dakikada 5, günde 20 istek**. Kota her gün **Türkiye saatiyle 11:00**'de sıfırlanır.
  AI Studio → Usage/Rate limit sayfasından kendi değerlerinizi kontrol edip `.env`'e yazın.

## 4. Bugüne kadar yapılanlar (kronolojik)

**17 Aralık**
* Şartnameye göre tüm proje iskeleti, kodlar, arayüz, testler ve dokümanlar yazıldı.
* HistoryBank GitHub deposu incelendi: **içinde veri yok, sadece kod var, lisans dosyası yok.** Bu yüzden 11 olay için Wikipedia'dan özetlenmiş, kaynak linkli 58 parçalık bir bilgi tabanı hazırlandı (`data/sources/historical_kb.json`).
* RAG ölçüldü (LLM'siz): 26 Türkçe sorguda K=5 kaynak recall 0,923 (iyimser olabilir, bkz. `EVALUATION_PROTOCOL.md`).
* İlk canlı deneme yarıda kaldı (sunucu hataları bütçeyi tüketti) → kod düzeltildi.

**18 Aralık**
* Kurulum Python 3.15'e uyarlandı, `pytest.ini` eklendi.
* Model sorunu çözüldü: `test_api.py --probe` ile çalışan model bulundu (`gemini-3.1-flash-lite`).
* Kod iyileştirmeleri: 503 için anlaşılır hata, düzeltme turunda bütçe biterse son tam turun korunması, her turun bulgularının kaydı, `.env`'in her çalıştırmada yeniden okunması, `baslat.bat`.
* **İlk canlı simülasyon başarılı** (10 istek, API hatası yok, kurallardan geçti).
* Bulgu: Denetçi ajan alternatif tarihin gerçek tarihten sapmasını hata sayıyordu → gereksiz 2 düzeltme turu. `prompts/critic.md` düzeltildi. **Etkisi henüz canlıda doğrulanmadı.**

## 5. Sıradaki işler (sırayla)

1. **Denetçi düzeltmesini doğrula** – Live modda 1 simülasyon adımı yap. Beklenen: düzeltme turu olmadan 4 istekte bitmesi.
   Sonucu görmek: Yapay Zekâ Laboratuvarı sayfası veya `data/timeshift.db` → `validation_results` tablosu.
2. **Veri setleri** (API kotası harcamaz):
   ```powershell
   python scripts\download_datasets.py --inspect   # boyut + lisans
   python scripts\download_datasets.py
   python scripts\analyze_datasets.py
   python scripts\prepare_datasets.py
   ```
   Sonuçları `DATASET_ANALYSIS.md`'ye işle (şu an "doğrulanmadı" yazan alanlar).
3. **Pilot deney** (4 senaryo × A/B/C/D ≈ 40–64 istek → 2–4 gün):
   ```powershell
   python evaluation\benchmark.py --pilot --estimate
   python evaluation\benchmark.py --pilot --yes
   ```
   Kota bitince kendisi durur; ertesi gün aynı komutu çalıştırınca **kaldığı yerden devam eder**.
4. **Daha fazla senaryo**: `--limit 10` veya `--limit 12` (30'un tamamı ~300–480 istek, kotaya göre karar verin).
5. **İnsan değerlendirmesi**: `evaluation\human_eval_template.csv` – her senaryo için en az 2 kişi, deney harfini görmeden puanlasın.
6. **Raporlama**: `evaluation\results\summary.csv` → `EVALUATION_PROTOCOL.md` §5 ve rapor/sunum. Yapay Zekâ Laboratuvarı sayfası grafikleri otomatik gösterir.

## 6. Dikkat edilecekler

* **Demo/Test modunda üretilen sonuçlar gerçek değildir** (`[ÖRNEK]`/`[TEST]` etiketli). Raporda kullanılmaz.
* Hedef değerleri veya tahmini sonuçları deney sonucu gibi yazmayın; ölçülmemiş yerde "Henüz ölçülmedi" kalsın.
* Seed bilgi tabanının Wikipedia özeti olduğu ve HistoryBank verisinin bulunamadığı raporda açıkça yazmalı (`LIMITATIONS.md`).
* RAG sözlüğü test sorguları görülerek genişletildi → raporda bu not düşülmeli veya yeni bir sorgu kümesiyle tekrar ölçülmeli.
* Bir adımda en fazla 10 istek gider; adım çalışırken butona tekrar basmayın.

## 7. Dosya haritası (en çok bakılacaklar)

| Ne | Nerede |
|---|---|
| Ajanların talimatları | `prompts/*.md` |
| Ajan kodları | `agents/` |
| Akış (LangGraph), düzeltme döngüsü | `core/orchestrator.py` |
| Simülasyon adımı, kayıt | `core/simulation_engine.py` |
| 12 kural | `core/validator.py` |
| BFS/DFS | `core/search_algorithms.py` |
| Gemini istemcisi, kota | `core/llm_client.py`, `core/quota_manager.py` |
| Olaylar ve bilgi tabanı | `data/sources/` |
| Test senaryoları | `data/evaluation/pilot_scenarios.json` |
| Deneyler | `evaluation/benchmark.py` |
| Arayüz | `app.py`, `ui/pages/` |
| Mimari diyagramlar | `ARCHITECTURE.md` |
