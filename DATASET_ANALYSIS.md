# Veri Seti Ön İncelemesi

İnceleme tarihi: 2026-12-17. Bu belgede yalnızca **doğrulanan** bilgiler sayı olarak verilmiştir.
"Doğrulanmadı" yazan alanlar, geliştirme ortamından erişilemediği için ölçülemeyen alanlardır;
`scripts/download_datasets.py` ve `scripts/analyze_datasets.py` kullanıcının bilgisayarında çalıştırıldığında
`data/processed/dataset_analysis.json` dosyası gerçek değerlerle dolar ve bu belge güncellenmelidir.

## Özet

| Veri seti | Erişim durumu | Projede kullanımı | Durum |
|---|---|---|---|
| TimeShift seed bilgi tabanı | Yerel | RAG – gerçek tarih | **Kullanılıyor** (58 parça, 11 olay) |
| HistoryBank (GitHub) | Erişildi | RAG (planlanan) | **Veri yok** – depo yalnızca kod içeriyor |
| HistoryBankQA (Microsoft Research) | Doğrulanmadı | Zaman muhakemesi değerlendirmesi | Veri bağlantısı bulunamadı |
| counterfactual_history_reasoning (HF) | Doğrulanmadı | Few-shot yapı örnekleri | Geliştirme ortamından engelli |
| WhatIfBench (HF) | Doğrulanmadı | Bağımsız değerlendirme | Geliştirme ortamından engelli |
| EventKG | Manuel | Bilgi grafiği (planlanan) | Boyut nedeniyle indirilmedi |

## 1. HistoryBank

* **Resmi kaynak:** https://github.com/mandalbiswadip/history-bank
* **Erişim:** `git clone --depth 1` ile başarıyla klonlandı (2,2 MB; son commit 15 Eylül 2025).
* **İçerik (doğrulandı):** Yalnızca Python/Jupyter kodu. `src/modules/preprocess` (Wikipedia dökümü ve
  OnThisDay ayrıştırma, çok dilli sayfa indirme) ve `src/processing_scripts` (QA veri seti üretimi, LLM çıkarımı,
  değerlendirme). Depoda `.json/.jsonl/.csv/.parquet` **veri dosyası bulunmuyor**. Kod `data/onthisday` ve
  `data/wikipedia` klasörlerini bekliyor; bu klasörler depoda yok.
* **Lisans:** Depoda LICENSE dosyası bulunamadı → **belirsiz**. Şartname gereği otomatik olarak dahil edilmedi.
* **Kayıt sayısı, sütunlar, dil dağılımı, tarih aralığı, eksik/tekrar eden veri:** veri olmadığı için ölçülemedi.
* **Kararımız:** HistoryBank verisi bulunana kadar RAG bilgi tabanı, 11 olay için elle hazırlanmış ve kaynak
  bağlantısı taşıyan özetlerden (seed KB) oluşur. Depodaki ön işleme kodunu çalıştırarak veri üretmek Wikipedia
  dökümü/web kazıma gerektirdiği için ilk sürüm kapsamı dışında bırakıldı.
* **HistoryBankQA:** Microsoft Research yayın sayfası (https://www.microsoft.com/en-us/research/publication/historybankqa-multilingual-temporal-question-answering-on-historical-events/)
  geliştirme ortamından incelenemedi; indirilebilir bir benchmark bağlantısı doğrulanmadı. Gerçek olay koleksiyonu
  ile QA benchmark bölümünü ayırma işi, veri erişildiğinde `prepare_datasets.py` içine eklenecektir.

## 2. TimeShift seed bilgi tabanı (`data/sources/historical_kb.json`)

| Özellik | Değer (doğrulandı) |
|---|---|
| Kayıt sayısı | 58 parça |
| Olay sayısı | 11 (her olay için 5–6 parça) |
| Sütunlar | source_id, event_id, title, title_tr, start_year, end_year, url, text (+ source_type) |
| Format | JSON |
| Dil | Metin İngilizce; `title_tr` Türkçe |
| Tarih aralığı | 1440 – 1991 |
| Tekrar eden source_id | 0 (yükleme sırasında otomatik kontrol edilir) |
| Eksik alan | 0 |
| Kaynak | Her parçada açık erişimli Wikipedia maddesi bağlantısı |
| Lisans | Özetler Wikipedia içeriğinin yeniden ifadesidir (CC BY-SA 4.0; atıf `url` alanıyla) |
| Kalite notu | Parçalar proje ekibince yazılmış **özetlerdir**, birincil kaynak değildir; ansiklopedik yanlılık ve eksiklik içerebilir |

`data/sources/events.json`: 11 olay meta verisi (Türkçe ad, tarih, kategori, aktörler, TR/EN anahtar kelimeler, 3 hazır müdahale).
`data/sources/tech_constraints.json`: 15 teknolojinin gerçek tarihteki ilk ortaya çıkış yılı (kural R11 uyarıları için).

## 3. counterfactual_history_reasoning

* **Resmi kaynak:** https://huggingface.co/datasets/strickvl/counterfactual_history_reasoning
* **Erişim:** geliştirme ortamının ağ politikası `huggingface.co` adresini engelledi (403) → lisans, boyut,
  sütunlar ve kayıt sayısı **doğrulanmadı**.
* **Planlanan kullanım:** Yalnızca kısa yapı örnekleri (müdahale + kısa sonuç) few-shot olarak alınır. Uzun
  muhakeme alanları (`reason/think/chain/analysis` içeren sütunlar) `prepare_datasets.py` tarafından atlanır.
  Sentetik veri RAG indeksine **eklenmez** (indeks yalnızca `data/sources` ve `data/processed/kb_chunks_*.jsonl` okur).
* **Şu anki durum:** `prompts/few_shot_scenario.json` elle yazılmış, açıkça işaretlenmiş bir yapı örneği içerir.

## 4. WhatIfBench

* **Resmi kaynak:** https://huggingface.co/datasets/zju-gt/WhatIfBench
* **Erişim:** engellendi → **doğrulanmadı**.
* **Planlanan kullanım:** Yalnızca bağımsız değerlendirme. İndirme hedefi `data/evaluation/whatifbench/`;
  tarih/toplum alt kümesi `data/evaluation/whatifbench_history.jsonl`. Bu dosyalar hiçbir prompt, RAG veya
  few-shot dosyası tarafından okunmaz (sızıntı önleme).

## 5. EventKG

* **Resmi kaynak:** https://eventkg.l3s.uni-hannover.de/data.html
* **Erişim:** Otomatik indirilmedi. EventKG tam sürümü çok GB boyutundadır ve 250 MB başlangıç bütçesini aşar.
  Küçük bir alt küme için kullanıcı onayı gerekir.
* **Alternatif (uygulandı):** Kaynaklı seed KB'den ve ajan çıktılarından NetworkX neden-sonuç grafiği kurulur.
  Bilgi grafiği ilişkilerinin her zaman nedensellik bildirmediği dikkate alınarak gerçek tarih kayıtları arasındaki
  kenarlar yalnızca `temporal` (sıra) olarak işaretlenir.

## 6. İndirme bütçesi
Başlangıç bütçesi 250 MB'dir. `download_datasets.py` önce boyutu ölçer; bütçeyi aşan veya lisansı belirsiz veri
`--allow-large` / elle doğrulama olmadan indirilmez. Bu oturumda indirilen veri: HistoryBank kod deposu (2,2 MB).
