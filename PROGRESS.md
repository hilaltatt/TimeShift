# İlerleme Durumu

Son güncelleme: 2026-12-17 (Oturum 1). Sonraki oturumlar bu dosyadan devam etmelidir.

## Aşama durumu
| # | Aşama | Durum |
|---|---|---|
| 1 | Ortam ve klasör analizi | ✅ Klasör boştu; Linux'ta Python 3.11/3.13 ile geliştirildi |
| 2 | Dokümantasyon ve iskelet | ✅ |
| 3 | Veri seti erişim/lisans/boyut analizi | ⚠️ Kısmi – HistoryBank incelendi (veri yok); HF veri setleri ve EventKG doğrulanamadı |
| 4 | Veri alt kümeleri | ⚠️ Seed KB (58 parça) hazır; HF alt kümeleri için script hazır, çalıştırılmadı |
| 5 | RAG / TF-IDF | ✅ Recall@K ölçüldü (bkz. EVALUATION_PROTOCOL.md §5) |
| 6 | Şemalar ve LLM istemcisi | ✅ Live istemci sahte istemciyle test edildi; gerçek API ile **test edilmedi** |
| 7 | 4 ajan | ✅ |
| 8 | LangGraph + düzeltme döngüsü | ✅ |
| 9 | Kural tabanlı doğrulama (12 kural) | ✅ |
| 10 | Durum uzayı, BFS, DFS, karar ağacı | ✅ |
| 11 | Neden-sonuç grafiği | ✅ |
| 12 | SQLite + simülasyon hafızası + JSON/HTML dışa aktarma | ✅ |
| 13 | Arayüz (8 sayfa) | ✅ Masaüstü (1440 px) ve mobil (390 px) ekran görüntüsüyle kontrol edildi |
| 14 | Entegrasyon ve otomatik testler | ✅ 48/48 |
| 15 | Ücretsiz Gemini ile canlı test | ✅ 2026-12-18: gemini-3.1-flash-lite ile ilk canlı adım (Sputnik, R-7 başarısız) kaydedildi; 10 istek, 0 hata |
| 16 | A/B/C/D deneyleri | ⏳ Altyapı hazır, Live Mode gerekiyor – **Henüz ölçülmedi** |
| 17 | Son kalite kontrolü | ⏳ Windows'ta çalıştırma ve canlı testten sonra |

## Test sonuçları (gerçek)
* `python -m pytest`: **48 passed** (Python 3.11.18 ve 3.13, Linux). Gerçek API çağrısı yok.
* Kapsanan durumlar: API anahtarı yok, geçersiz anahtar, 429 kota, timeout (retry sayımı), geçersiz model, bozuk JSON,
  önbellek ile tekrar gönderilmeme, adım bütçesi, RPM bekleme, boş RAG sonucu, geçersiz kaynak kimliği, kronolojik
  tutarsızlık, müdahale öncesi tarihin değiştirilmesi, önceki kararların kaybolması, geçersiz ebeveyn, bağlantı
  hedefi, tekrar eden olay, teknoloji uyarısı, varsayımsal→gerçek işaretleme, 5. müdahaleden sonra derinlik sınırı,
  önceki düğümden dal oluşturma, eski dalların korunması, BFS/DFS çıktıları, düzeltme döngüsünün 2 tur sınırı
  (tam 10 çağrı), SQLite kayıt/yükleme, başarısız API'nin veriyi bozmaması, Demo/Live ayrımı, prompt injection
  sarmalama, XSS escape, arayüz duman testi (8 sayfa + müdahale akışı).
* RAG: 26 Türkçe sorgu, K=5'te kaynak Recall 0,923 (iyimser olabilir, bkz. açık sorun 3).

## Tamamlanma kriterleri
| Kriter | Durum |
|---|---|
| Uygulama yerel ortamda çalışıyor | ✅ Linux'ta; Windows'ta doğrulanacak |
| Gerçek tarihsel veri seti entegrasyonu | ❌ HistoryBank verisi yok; seed KB Wikipedia özetleri |
| RAG gerçek veriler üzerinde çalışıyor | ⚠️ Kaynaklı özetler üzerinde çalışıyor |
| 4 ajan ayrı görevlerde | ✅ |
| LangGraph koşullu akış | ✅ |
| Kararlar yeni durum, geri dönme, dalların saklanması | ✅ |
| BFS/DFS | ✅ |
| Neden-sonuç grafiği | ✅ |
| Kural tabanlı doğrulama | ✅ |
| Kota yönetimi | ✅ (sahte istemciyle test edildi) |
| Gerçek/alternatif tarih ayrımı | ✅ |
| SQLite | ✅ |
| Temalı arayüz | ✅ |
| Testler | ✅ |
| Deney altyapısı | ✅ |
| Gerçekleştirilen deneylerin sonuçları | ❌ Yalnızca RAG ölçümü; A/B/C/D Live Mode bekliyor |
| Kullanım kılavuzu | ✅ README.md |

**Proje tamamlanmış olarak işaretlenmemiştir.**

## Açık sorunlar
0. (Çözüldü 12-18) Denetçi, müdahale sonrası gerçek tarihten sapmayı 'çelişki' sayıp gereksiz düzeltme turları açıyordu; critic.md güncellendi. Etkisi bir sonraki canlı adımda doğrulanmalı.
1. Gemini ile canlı test yapılmadı: gerçek modelin structured output'u bu şemalarla doğrulanmalı
   (özellikle `Literal` alanları ve iç içe listeler).
2. HF veri setleri (counterfactual, WhatIfBench) indirilip `analyze_datasets.py` ile incelenmeli; sonuçlar DATASET_ANALYSIS.md'ye işlenmeli.
3. RAG sözlüğü etiketli sorgular görülerek genişletildi → geliştirmede görülmemiş ikinci bir sorgu kümesi hazırlanmalı.
4. Windows 11 + PowerShell'de kurulum ve çalıştırma henüz denenmedi.
5. Tarihsel görseller eklenmedi (Wikimedia erişimi yoktu); kartlarda özgün SVG ikonlar var.
6. `source_support_rate` sözcüksel vekil ölçüdür; Türkçe iddia–İngilizce kaynak durumunda düşük çıkabilir.

## Sonraki görevler (öncelik sırasıyla)
1. Windows'ta kurulum: `README.md → Kurulum`. `python -m pytest` ile 48 testi doğrula.
2. `.env` → `GEMINI_API_KEY`, `python scripts\test_api.py` → `GEMINI_MODEL` seç → `--call` ile tek istek.
3. Live Mode'da 1–2 adımlık el ile simülasyon; şema/parsing sorunlarını düzelt.
4. `python scripts\download_datasets.py --inspect` → lisans/boyut onayı → indir → analyze → prepare.
5. `python evaluation\benchmark.py --pilot --estimate` → onay → pilot (4 senaryo × 4 deney, ~40–64 istek).
6. Pilot sonrası 30 senaryoya genişlet (300–480 istek, birkaç güne bölünerek).
7. İnsan değerlendirmesi (human_eval_template.csv) ve sonuçların EVALUATION_PROTOCOL.md §5'e işlenmesi.
