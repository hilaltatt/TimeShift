# Değerlendirme Protokolü

Bu protokol alternatif tarihin "gerçekten yaşanıp yaşanmayacağını" **ölçmez**. Ölçülen şey; üretilen
senaryoların yapısal tutarlılığı, kaynak kullanımı, önceki kararlara bağlılığı ve maliyetidir.

## 1. Deney yapılandırmaları

| Deney | LLM | RAG | 4 ajan | Kural denetimi geri beslemesi | Düzeltme döngüsü | Senaryo başına API isteği |
|---|---|---|---|---|---|---|
| A – Baseline | tek çağrı | – | – | – | – | 1 |
| B – RAG | tek çağrı | ✓ | – | – | – | 1 |
| C – Multi-Agent | 4 ajan | ✓ | ✓ | – | – | 4 |
| D – TimeShift | 4 ajan | ✓ | ✓ | ✓ | ≤2 tur | 4–10 |

* Tüm deneylerde aynı model (`.env → GEMINI_MODEL`), aynı sıcaklık (0.7) ve aynı 50 yıllık pencere kullanılır.
* A/B/C çıktıları da **yalnızca ölçüm için** aynı kural doğrulayıcıdan geçirilir; sonuç akışı etkilemez.
* Senaryolar: `data/evaluation/pilot_scenarios.json` (proje ekibinin yazdığı 30 bağımsız senaryo; 4'ü pilot).
  Bu senaryolar senaryo üretici promptuna, few-shot dosyasına veya RAG indeksine eklenmez.
* WhatIfBench indirildiğinde tarih/toplum alt kümesi ayrı bir bağımsız değerlendirme seti olarak eklenecektir.
* Çalıştırma kaldığı yerden devam eder (`evaluation_results` tablosunda UNIQUE(deney, senaryo, mod, model)).
* Toplu çalıştırma öncesi tahmini çağrı sayısı yazdırılır (`--estimate`); Live Mode'da `--yes` onayı gerekir.
  30 senaryo × A/B/C/D için tahmin: **300–480 istek** → ücretsiz günlük kota dikkate alınarak birkaç güne bölünmelidir.

## 2. Otomatik metrikler (`evaluation/metrics.py`)

Notasyon: *H* = adımda üretilen varsayımsal olaylar, *y(e)* = olay yılı, *y₀* = müdahale yılı, *W* = pencere sonu (y₀+50).

| Metrik | Formül |
|---|---|
| Kronolojik tutarlılık oranı | \|{e ∈ H : y₀ ≤ y(e) ≤ W ∧ ∀c ∈ cause(e): y(c) ≤ y(e)}\| / \|H\| |
| Kaynak kimliği geçerliliği | geçerli atıf sayısı / toplam atıf sayısı (Historian iddiaları + zaman çizelgesi) |
| Kaynakların iddiayı destekleme oranı (vekil) | atıf yaptığı parçalardan biriyle ≥2 içerik kelimesi paylaşan **ve** geçen yılları o parçada da bulunan iddia oranı |
| JSON şemasına uygunluk | şemaya uygun ayrıştırılan çağrı / toplam çağrı |
| Önceki kararları koruma oranı | R2 veya R6 hatası olmayan adım oranı |
| Nedensel tutarlılık | \|{e ∈ H : cause(e) ≠ ∅ ∧ gerekçe ≠ "" ∧ nedenler mevcut ve önce}\| / \|H\| |
| Düzeltme öncesi/sonrası hata | ilk turdaki kural (ve denetçi) hata sayısı – son turdaki hata sayısı |
| Ajan başına süre, toplam süre | `agent_executions.duration_s` toplamı, uçtan uca duvar saati |
| API çağrısı, token | `QuotaManager.step_count`; `usage_metadata` (prompt/candidates token) |
| RAG Recall@K / Precision@K | etiketli sorgularda: \|ilgili ∩ ilk K\| / \|ilgili\| ve \|ilgili ∩ ilk K\| / K |
| Gerçek tarihsel bilgi doğruluğu | İnsan değerlendirmesi (aşağıda) + kaynak destekleme vekil ölçüsü |

Vekil ölçünün sınırı: Türkçe iddia ile İngilizce kaynak arasındaki kelime örtüşmesi düşük kalabilir; bu nedenle
düşük değerler yanlışlık değil, ölçüm sınırı olabilir. İnsan değerlendirmesiyle birlikte raporlanır.

## 3. İnsan değerlendirmesi
`evaluation/human_eval_template.csv`: her senaryo-deney çifti için en az 2 değerlendirici, kör (deney etiketi
gizli) olarak puanlar: tarihsel doğruluk (1–5), akla yatkınlık (1–5), nedensel açıklık (1–5), aşırı kesinlik (0/1).
Değerlendiriciler arası uyum (ör. Cohen's κ) raporlanır.

## 4. LLM değerlendirmesi ile insan değerlendirmesinin ayrımı
Critic ajanı aynı modeli kullanır; bir modelin kendi çıktısını denetlemesi **öz-değerlendirme yanlılığı** taşır
(aynı bilgi boşlukları ve aynı yanlılıklar). Bu nedenle:
* Critic bulguları "LLM denetimi" olarak ayrı sütunlarda tutulur, başarı metriği olarak tek başına kullanılmaz.
* Kural tabanlı metrikler LLM'den bağımsızdır.
* Nihai kalite yargısı insan değerlendirmesine dayanır.

## 5. Ölçülmüş sonuçlar

### RAG erişim değerlendirmesi (LLM yok, deterministik) – `evaluation/results/rag_retrieval_eval.json`
26 Türkçe sorgu, 58 İngilizce parça, sorgu başına 1 ilgili parça etiketi (olay filtresi **kapalı**):

| K | Olay isabet oranı | Kaynak Recall@K | Kaynak Precision@K |
|---|---|---|---|
| 1 | 0,769 | 0,346 | 0,346 |
| 3 | 0,846 | 0,808 | 0,269 |
| 5 | 0,923 | 0,923 | 0,185 |

Önemli not: TR→EN sözlüğü bu sorgu kümesi görülerek genişletildi (genişletme öncesi K=1 kaynak recall 0,231,
K=5 0,846 idi). Bu yüzden değerler iyimser olabilir; geliştirme sırasında görülmemiş ayrı bir sorgu kümesiyle
yeniden ölçülmelidir. Uygulama içinde arama olay kimliğine göre filtrelendiği için gerçek kullanımda
olay isabeti sorunu oluşmaz.

### A/B/C/D deneyleri
**Henüz ölçülmedi.** Live Mode (Gemini API anahtarı) gerektirir. Altyapı Test Mode'da uçtan uca çalıştırılarak
denendi; mock sonuçları akademik sonuç olmadığı için dosyalara kaydedilmedi.
