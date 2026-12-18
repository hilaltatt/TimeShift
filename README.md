# TIMESHIFT – Tarihi Değiştiren Yapay Zekâ

> Tarihi Yeniden Yaz · *Rewrite the Timeline.*

TimeShift, kullanıcının gerçek bir tarihsel kırılma noktasına müdahale ettiği ve bu kararın olası
sonuçlarının çoklu ajan sistemiyle **varsayımsal** bir zaman çizelgesi olarak üretildiği bir simülasyondur.
Kaynaklı gerçek tarih (altın) ile model üretimi alternatif tarih (mor/turkuaz) her ekranda ayrı tutulur.

Yapay Zekâya Giriş dersi projesi (Gazi Üniversitesi, Bilgisayar Mühendisliği).

## İçindekiler
1. [Kurulum (Windows 11)](#kurulum-windows-11)
2. [Ücretsiz API yapılandırması](#ücretsiz-api-yapılandırması)
3. [Çalıştırma](#çalıştırma)
4. [Çalışma modları](#çalışma-modları)
5. [Testler](#testler)
6. [Veri setleri ve deneyler](#veri-setleri-ve-deneyler)
7. [Sorun giderme](#sorun-giderme)

## Kurulum (Windows 11)

Gerekenler: **Python 3.11 veya üstü** (python.org), VS Code. GPU gerekmez.

PowerShell'de (VS Code → Terminal):

```powershell
cd C:\Users\hilal\Desktop\TimeShift
py -3.11 -m venv .venv            # 3.11 yoksa: python -m venv .venv  (sürüm 3.11+ olmalı)
.\.venv\Scripts\Activate.ps1      # hata verirse "Sorun giderme"ye bakın
python -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env
```

## Ücretsiz API yapılandırması

1. https://aistudio.google.com → **Get API key → Create API key** (faturalandırma açmayın, kart girmeyin).
2. `.env` dosyasını açın, `GEMINI_API_KEY=` satırına anahtarı yapıştırın. Anahtarı kimseyle paylaşmayın,
   koda veya Git'e eklemeyin (`.env` zaten `.gitignore` içinde).
3. Erişilebilir modelleri listeleyin:
   ```powershell
   python scripts\test_api.py
   ```
   Listeden bir **Flash veya Flash-Lite** modeli seçip `.env` içine `GEMINI_MODEL=<model-adı>` yazın.
   Modelin ücretsiz katmanda olduğunu AI Studio'daki kota sayfasından doğrulayın.
4. Tek bir küçük istekle canlı test (1 API isteği):
   ```powershell
   python scripts\test_api.py --call
   ```
5. `.env` içinde `TIMESHIFT_MODE=live` yapın veya uygulamadaki ⚙️ menüsünden **Live** seçin.

Uygulama ücretli modele veya servise **otomatik geçmez**; anahtar/model yoksa Live Mode kapalı kalır.

## Çalıştırma

```powershell
streamlit run app.py
```
Tarayıcıda `http://localhost:8501` açılır.

## Çalışma modları

| Mod | Ne yapar | Akademik ölçüme dahil mi? |
|---|---|---|
| **Live** | Gerçek Gemini çağrıları (adım başına ≤10 istek, önbellekli) | Evet |
| **Demo** | API çağırmadan, `[ÖRNEK]` etiketli şablon kayıtlar üretir; arayüzü tanıtmak içindir | Hayır |
| **Test** | Deterministik MockLLM; otomatik testler için, hata enjeksiyonu destekler | Hayır |

## Testler

```powershell
python -m pytest
```
Testler gerçek API çağrısı yapmaz (48 test: LLM hata yönetimi, RAG, 12 kural, BFS/DFS, derinlik sınırı,
düzeltme döngüsü, SQLite, mod ayrımı, prompt injection, XSS, arayüz duman testi).

## Veri setleri ve deneyler

```powershell
python scripts\download_datasets.py --inspect     # boyut/lisans kontrolü (indirme yok)
python scripts\download_datasets.py               # 250 MB bütçe içinde indirir
python scripts\analyze_datasets.py                # DATASET_ANALYSIS için istatistik
python scripts\prepare_datasets.py                # few-shot + WhatIfBench alt kümesi
python scripts\build_retrieval_index.py           # RAG Recall@K / Precision@K (LLM yok)

python evaluation\benchmark.py --pilot --estimate # tahmini API çağrı sayısı
python evaluation\benchmark.py --pilot --yes      # 4 pilot senaryo × A/B/C/D (Live)
```
Ayrıntı: [DATASET_ANALYSIS.md](DATASET_ANALYSIS.md), [EVALUATION_PROTOCOL.md](EVALUATION_PROTOCOL.md).

## Sorun giderme

| Sorun | Çözüm |
|---|---|
| `Activate.ps1 cannot be loaded` | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` çalıştırıp tekrar deneyin |
| `py -3.11` bulunamadı | python.org'dan 3.11+ kurun; `python --version` ile kontrol edin |
| numpy/pandas kurulum hatası | Python sürümü 3.11'den eskidir |
| Live seçeneği görünmüyor | `.env` içinde `GEMINI_API_KEY` ve `GEMINI_MODEL` dolu mu? Uygulamayı yeniden başlatın |
| `API anahtarı geçersiz (401/403)` | Anahtarı AI Studio'dan yeniden kopyalayın; başında/sonunda boşluk olmasın |
| `Model bulunamadı` | `python scripts\test_api.py` çıktısındaki model adını aynen yazın |
| `429 / kota` | Ücretsiz kota dolmuştur; bekleyin. Yerel sınırlar `.env` → `GEMINI_RPM_LIMIT`, `GEMINI_RPD_LIMIT` |
| Yazı tipleri farklı görünüyor | İnternet yoksa Google Fonts yüklenmez; sistem yazı tipleri kullanılır |

## Belgeler
[PROJECT_SPECIFICATION](PROJECT_SPECIFICATION.md) · [ARCHITECTURE](ARCHITECTURE.md) · [DATASET_ANALYSIS](DATASET_ANALYSIS.md) ·
[EVALUATION_PROTOCOL](EVALUATION_PROTOCOL.md) · [LIMITATIONS](LIMITATIONS.md) · [DEVELOPMENT_LOG](DEVELOPMENT_LOG.md) · [PROGRESS](PROGRESS.md)
