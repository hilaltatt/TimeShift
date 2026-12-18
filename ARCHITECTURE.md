# TimeShift Mimarisi

## 1. Ajan mimarisi ve koşullu akış (LangGraph StateGraph)

```mermaid
flowchart LR
    START((START)) --> H[Historian<br/>gerçek tarih · RAG]
    H --> S[Scenario Generator<br/>varsayımsal zaman çizelgesi]
    S --> I[Impact Analyzer<br/>8 kategori]
    I --> C[Consistency Critic<br/>LLM denetimi]
    C --> V{Rule Validator<br/>12 Python kuralı}
    V -- "geçti" --> END((END))
    V -- "hata & tur < 2<br/>(geri besleme)" --> S
    V -- "hata & tur = 2" --> END
```

| Ajan | Dosya | Giriş şeması | Çıkış şeması | Eriştiği bilgi |
|---|---|---|---|---|
| Historian | `agents/historian.py` | `HistorianInput` | `HistorianOutput` | Yalnızca RAG'den gelen kaynak parçaları |
| Scenario Generator | `agents/scenario_generator.py` | `ScenarioInput` | `ScenarioOutput` | Historian özeti, önceki zaman çizelgesi, karar geçmişi, few-shot yapı örnekleri, denetçi geri bildirimi |
| Impact Analyzer | `agents/impact_analyzer.py` | `ImpactInput` | `ImpactOutput` | Varsayımsal olaylar + tarihsel arka plan özeti |
| Consistency Critic | `agents/critic.py` | `CriticInput` | `CriticOutput` | Aday zaman çizelgesi, bağlantılar, etkiler, geçerli kaynak kimlikleri |
| Rule Validator | `core/validator.py` | `SimulationNode` | `ValidationReport` | Karar ağacı + gerçek tarih kayıtları (LLM yok) |

Her ajanın ayrı sistem talimatı `prompts/*.md` içindedir. Ortak güvenlik kuralları `prompts/_common_safety.md`.
Kullanıcı girdisi ve veri metinleri `<veri>` bloğunda **güvenilmeyen veri** olarak iletilir (`agents/base.py::wrap_untrusted`).
Ajanların dosya sistemi, komut çalıştırma veya API anahtarı erişimi yoktur; yalnızca `llm.generate()` çağırırlar.

Ajan çıktılarında deterministik son işlem vardır: örneğin Historian, getirilmemiş bir `source_id`'ye atıf yapan
iddiayı doğrulanmış listeden çıkarıp "Kaynakta doğrulanmadı" notuyla belirsizlikler listesine taşır.

## 2. Bir simülasyon adımının veri akışı

```mermaid
sequenceDiagram
    participant U as Kullanıcı (UI)
    participant E as SimulationEngine
    participant R as Retriever (TF-IDF)
    participant O as Orchestrator (LangGraph)
    participant L as LLM (Gemini / Mock)
    participant Q as QuotaManager
    participant DB as SQLite
    U->>E: run_step(sim, parent, müdahale, yıl)
    E->>E: girdi, derinlik (≤5), yıl aralığı kontrolü
    E->>R: search(sorgu, event_id, yıl aralığı)
    R-->>E: kaynak parçaları (source_id, skor)
    E->>O: run(historian_input, scenario_base)
    loop her ajan (+ en fazla 2 düzeltme turu)
        O->>Q: acquire() (adım bütçesi 10, RPM/RPD)
        O->>L: generate(system, <veri>, şema)
        L-->>O: JSON → Pydantic
    end
    O-->>E: aday düğüm + kural raporu + denetçi raporu
    alt kurallar geçti
        E->>DB: tek transaction: node, decision, timeline, causal_relations
    else hata / API hatası
        E->>DB: yalnızca agent_executions + validation_results (mevcut veri değişmez)
    end
    E-->>U: StepResult
```

## 3. Durum geçişleri (karar ağacı)

```mermaid
stateDiagram-v2
    [*] --> Kök: start_simulation (gerçek tarih, derinlik 0)
    Kök --> Müdahale1: run_step
    Müdahale1 --> Müdahale2: run_step
    Müdahale2 --> Müdahale3
    Müdahale3 --> Müdahale4
    Müdahale4 --> Müdahale5
    Müdahale5 --> [*]: derinlik sınırı (5)
    Kök --> DalB: önceki düğümden yeni dal
    Müdahale1 --> DalC: önceki düğümden yeni dal
```

* Her düğüm: `node_id, parent_id, simulation_id, historical_event_id, intervention, intervention_year, timeline,
  consequences, agent_outputs, validation_status, source_ids, created_at` (+ `decision_history`, pencere sınırları).
* Düğümler silinmez; eski dallar korunur.
* Yeni düğümün zaman çizelgesi = ebeveynin müdahale yılından önceki kayıtları (değiştirilmeden) + tüm önceki
  müdahale olayları + yeni müdahale + ajanın ürettiği yeni olaylar. Kural R2/R6 bunu ayrıca doğrular.
* Olası tüm dallar önceden üretilmez; yalnızca kullanıcının seçtiği dal genişletilir.

### Arama algoritmaları (`core/search_algorithms.py`)
Kütüphanenin traversal fonksiyonları kullanılmadan, `deque` ve yığınla yazılmıştır:
* **BFS** (`bfs_levels`, `bfs_order`): ağacı seviye seviye dolaşır → düğüm seçicisi, alternatif dalların listesi, YZ Lab görünümü.
* **DFS** (`dfs_preorder`): bir düğümün alt ağacı → bir dalın tüm devamları.
* `path_to_root`: kökten düğüme karar zinciri (dal geçmişi). `list_branches`: BFS ile bulunan yapraklara giden yollar.

## 4. Neden-sonuç grafiği (`core/knowledge_graph.py`)

* Düğüm sınıfları: müdahale (mor), gerçek tarih (altın), doğrudan etki (turkuaz), dolaylı etki (mavi), belirsiz (gri).
* Kenar türleri ve kökeni: `supported_historical` (kaynak), `hypothetical_causal` ve `dependency` (model),
  `temporal` (sistem – yalnızca sıra, nedensellik iddiası değildir).
* Varsayımsal kenarlar yalnızca ajanın açıkça belirttiği `caused_by`/`causal_links` ilişkilerinden gelir;
  kronolojik yakınlıktan nedensellik türetilmez.
* `check_graph`: eksik düğüm, döngü (`nx.simple_cycles`), zamansal ters kenar, yalnız varsayımsal düğüm kontrolü.
  Her olay ayrı kimlik ve yıl taşıdığı için döngüler zamansal olarak ayrışır; aynı yıl içindeki karşılıklı etkiler modellenmez.

## 5. Çok dilli erişim (Türkçe sorgu → İngilizce bilgi tabanı)

1. Olay tespiti: `events.json` içindeki Türkçe anahtar kelimelerle (kısa kelimeler tam eşleşme, uzunlar önek eşleşmesi – Türkçe ekler için).
2. Sorgu genişletme: tespit edilen olayın İngilizce adı ve anahtar kelimeleri + küçük TR→EN sözlüğü (`TR_EN_GLOSSARY`).
3. TF-IDF (1–2 gram, sublinear tf) + cosine; olay kimliği ve tarih aralığı metadata filtresi; eşik altı sonuçlar atılır.
Ücretli çeviri veya embedding API'si kullanılmaz.

## 6. Veritabanı ilişkileri

```mermaid
erDiagram
    historical_events ||--o{ historical_sources : "event_id"
    historical_events ||--o{ simulations : "event_id"
    simulations ||--o{ simulation_nodes : "simulation_id"
    simulation_nodes ||--o{ simulation_nodes : "parent_id"
    simulation_nodes ||--o{ user_decisions : "node_id"
    simulation_nodes ||--o{ timeline_events : "node_id"
    simulation_nodes ||--o{ causal_relations : "node_id"
    simulation_nodes ||--o{ agent_executions : "node_id (başarısızsa NULL)"
    simulation_nodes ||--o{ validation_results : "node_id (başarısızsa NULL)"
    api_usage }o--|| agent_executions : "zaman/ajan ile ilişkili"
    evaluation_results }o--|| simulations : "deney kayıtları (ayrı DB)"
```

Deney çalıştırmaları kullanıcının simülasyonlarını kirletmemek için `data/evaluation_runs.db` dosyasına yazılır.

## 7. Kota yönetimi (`core/quota_manager.py`, `core/llm_client.py`)
* Adım bütçesi: düzeltme ve ağ yeniden denemeleri dahil **≤10 istek**. Akış en kötü durumda 1 + 3×3 = 10 çağrı yapar.
* RPM/RPD sınırları `.env` ile ayarlanır; sayaç **yereldir** (gerçek kalan kota API'den öğrenilemez).
* Yerel SQLite yanıt önbelleği: aynı model+prompt tekrar gönderilmez; Streamlit yeniden çalıştırmaları butona bağlı olduğundan istek tekrarlanmaz.
* Timeout, sınırlı retry + exponential backoff; 429 (günlük) → yeni çağrılar durdurulur; 401/403/404 → yeniden denenmez.

## 8. Arayüz
`app.py` (gizli `st.navigation` + özel üst menü) → `ui/pages/*` (8 sayfa), `ui/components/*` (escape edilen HTML bileşenleri),
`ui/visualizations/charts.py` (Plotly), `ui/styles/theme.css` (tema, reduced-motion desteği).
