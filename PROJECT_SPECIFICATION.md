# Proje Şartnamesi (özet)

Tam ekip şartnamesi: [docs/ORIGINAL_BRIEF.md](docs/ORIGINAL_BRIEF.md). Bu belge uygulanan kararları özetler.

## Amaç
Kullanıcı gerçek bir tarihsel kırılma noktasına müdahale eder; çoklu ajan sistemi kararın olası sonuçlarını
kaynaklı gerçek tarih ile varsayımsal senaryoyu ayırarak üretir. Kullanıcı önceki bir duruma dönüp yeni dallar açabilir.

## Kapsam (ilk sürüm)
* 11 olay: İstanbul'un Fethi, Kolomb, Matbaa, Fransız Devrimi, Sanayi Devrimi, Telefon, Wright Kardeşler,
  I. Dünya Savaşı'nın başlaması, Sputnik 1, Apollo 11, Berlin Duvarı. Yeni olay = `events.json` + `historical_kb.json` kaydı.
* 4 ajan + kural doğrulayıcı, LangGraph koşullu akış, ≤2 düzeltme turu.
* Dal başına ≤5 müdahale, ≤50 yıl pencere, her adımda 3 öneri + serbest karar.
* Live / Demo / Test modları; maliyet 0 TL (ücretsiz Gemini katmanı, ücretli servise geçiş yok).

## Uygulanan yapay zekâ teknikleri ve yerleri
| Teknik | Uygulama |
|---|---|
| LLM | `core/llm_client.py` (google-genai, structured output) |
| Multi-Agent Systems | `agents/*`, `core/orchestrator.py` |
| RAG | `core/retriever.py` (TF-IDF, cosine, Top-K, metadata filtre) |
| Counterfactual Reasoning | Scenario Generator + Impact Analyzer |
| Temporal Reasoning | Pencere/yıl kuralları (R1, R2, R9), zamansal kenarlar |
| Knowledge Representation / Graph | `core/knowledge_graph.py` (NetworkX) |
| State Space Search, Decision Tree | `core/decision_tree.py`, `core/state.py` |
| BFS / DFS | `core/search_algorithms.py` (elle yazıldı) |
| Rule-Based Validation | `core/validator.py` (12 kural) |
| Feedback Loop | Kural/denetçi bulguları → senaryo ajanına geri bildirim |
| Few-Shot Prompting | `prompts/few_shot_scenario.json` |
| Explainable AI | Kaynak kimlikleri, olay başına nedensel gerekçe, ajan kayıtları, YZ Laboratuvarı sayfası |

## Dosya mimarisi değişiklikleri (gerekçeli)
* `agents/base.py` eklendi: ortak çalıştırma, güvenilmeyen veri sarmalama.
* `ui/components/session.py`, `ui/components/common.py`: oturum ve güvenli (escape edilmiş) HTML bileşenleri.
* `data/cache/`: yerel LLM yanıt önbelleği. `data/evaluation_runs.db`: deneyler kullanıcı simülasyonlarından ayrı tutulur.
* `docs/ORIGINAL_BRIEF.md`: ekip şartnamesinin aynısı.
