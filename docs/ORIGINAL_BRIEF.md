# TIMESHIFT – TARİHİ DEĞİŞTİREN YAPAY ZEKÂ

## 1. GÖREV TANIMI

Kıdemli bir yapay zekâ mühendisi, Python geliştiricisi, yazılım mimarı, veri bilimci ve UI/UX tasarımcısı olarak hareket et.

Üniversite 4. sınıf Bilgisayar Mühendisliği Yapay Zekâya Giriş dersi kapsamında TimeShift isimli kapsamlı bir proje geliştireceğiz.

Proje yalnızca bir LLM API'sine istek gönderen basit bir sohbet robotu olmayacaktır. Akademik olarak açıklanabilir, modüler, test edilebilir, birden fazla yapay zekâ tekniğini içeren ve görsel açıdan profesyonel bir uygulama olacaktır.

Projenin bütün dosyalarını açık olan VS Code çalışma klasöründe oluştur. Mevcut dosyaları incelemeden silme veya değiştirme. Yalnızca kod örnekleri vermekle kalma; dosyaları gerçekten oluştur, gerekli testleri gerçekleştir ve uygulamayı çalıştırılabilir duruma getir.

## 2. PROJENİN AMACI

TimeShift, kullanıcıların geçmişte yaşanmış tarihsel olaylara müdahale ederek farklı kararların tarihin akışını nasıl değiştirebileceğini keşfetmesini sağlayan yapay zekâ destekli interaktif bir simülasyon sistemidir.

Kullanıcı bir tarihsel olay seçer, olayın gerçek tarihsel arka planını inceler ve alternatif bir karar verir. Yapay zekâ ajanları bu kararın olası sonuçlarını analiz eder, neden-sonuç ilişkileri oluşturur ve alternatif bir zaman çizelgesi üretir.

Kullanıcı oluşan alternatif zaman çizelgesine tekrar müdahale edebilir, önceki bir karara dönebilir ve farklı tarihsel dallar oluşturabilir.

Gerçek tarihsel bilgiler ve varsayımsal alternatif tarih birbirinden kesin biçimde ayrılmalıdır.

Projenin temel teknik bileşenleri:

- Large Language Models (LLM)
- Multi-Agent Systems
- Retrieval Augmented Generation (RAG)
- Counterfactual Reasoning
- Temporal Reasoning
- Knowledge Representation
- Knowledge Graph
- State Space Search
- Decision Tree
- Breadth-First Search
- Rule-Based Validation
- Feedback Loop
- Few-Shot Prompting
- Explainable AI

## 3. ZORUNLU MALİYET SINIRLAMASI

Bu proje için hiçbir ücretli API, ücretli servis, abonelik veya ücretli veri seti kullanılmayacaktır.

Hedef ek proje maliyeti 0 TL'dir.

Ana dil modeli olarak Google Gemini API'nin ücretsiz kullanım katmanı kullanılacaktır.

- Resmi google-genai Python SDK'sını kullan.
- Güncel Gemini API belgelerini incele.
- Kullanıcı hesabında erişilebilir ve ücretsiz katmanda desteklenen modeller arasından uygun bir Flash veya Flash-Lite sınıfı model seç.
- Eski, kullanımdan kaldırılmış veya erişilemeyen model adlarını doğrudan koda yazma.
- Model adını .env üzerinden değiştirilebilir yap.
- Ücretli faturalandırma etkinleştirme.
- Ücretli modele otomatik geçiş yapma.
- Ücretli arama ve grounding servisleri kullanma.
- Embedding için ücretli API kullanma.
- API kotasını aşmaya yönelik işlemler gerçekleştirme.
- Kullanıcıdan kredi kartı veya ödeme bilgisi isteme.

API anahtarını .env dosyasından al.

.env.example dosyası oluştur. Gerçek API anahtarını kaynak koda, loglara, raporlara veya Git geçmişine yazma.

API anahtarı henüz yoksa projenin diğer bileşenlerini geliştirmeye devam et.

Aşağıdaki çalışma modlarını oluştur:

1. Live Mode: Gerçek Gemini API entegrasyonu.
2. Demo Mode: Önceden hazırlanmış ve açıkça örnek olarak işaretlenmiş simülasyon kayıtları.
3. Test Mode: API çağrısı yapmayan deterministik MockLLM.

Demo Mode çıktıları gerçek yapay zekâ çıkarımı gibi gösterilmemelidir. Demo ve mock sonuçları akademik performans ölçümlerine dahil edilmemelidir.

Ücretsiz API erişimi bulunmuyorsa kullanıcıya bildir. Kendiliğinden ücretli bir çözüm kullanma.

## 4. GELİŞTİRME ORTAMI

Proje Windows 11 işletim sisteminde VS Code üzerinden geliştirilecektir.

Bilgisayarda NVIDIA GPU bulunduğunu varsayma. CPU üzerinde çalışabilecek bir mimari oluştur.

Kullanılacak teknolojiler:

- Python 3.11 veya uyumlu mevcut Python sürümü
- Google GenAI SDK
- LangGraph
- Streamlit
- HTML, CSS ve gerektiğinde JavaScript
- Scikit-learn
- Pandas
- NumPy
- Hugging Face Datasets
- NetworkX
- Plotly
- Pydantic
- SQLite
- Python-dotenv
- Pytest

Kütüphanelerin güncel ve birbiriyle uyumlu sürümlerini kontrol et.

Sanal ortam oluştur. Doğrulanmış bağımlılıkları requirements.txt dosyasına kaydet.

Gereksiz büyük bağımlılıklar ekleme. Docker, ücretli bulut sunucuları veya güçlü GPU gerektiren yöntemler kullanma.

## 5. HAZIR VERİ SETLERİ

Yapay zekâ modeli sıfırdan eğitilmeyecektir. İlk sürümde fine-tuning yapılmayacaktır.

Bunun yerine gerçek tarihsel veri setleri, bilgi erişimi, örnek tabanlı yönlendirme ve bağımsız değerlendirme verileri kullanılacaktır.

### 5.1. HistoryBank ve HistoryBankQA

Kaynaklar:

https://github.com/mandalbiswadip/history-bank

https://www.microsoft.com/en-us/research/publication/historybankqa-multilingual-temporal-question-answering-on-historical-events/

Kullanım amacı:

- Gerçek tarihsel olayların elde edilmesi.
- Olayların gerçekleşme tarihleri.
- Tarihsel zaman çizelgeleri.
- RAG bilgi tabanı oluşturulması.
- Tarih uzmanı ajanının desteklenmesi.
- Tarihsel zaman muhakemesinin değerlendirilmesi.

Veri setinin gerçek olay koleksiyonu ile soru-cevap benchmark bölümlerini birbirinden ayır.

HistoryBank'in tamamını kontrolsüz şekilde indirme. Öncelikle dosya boyutlarını, veri formatını ve alt küme seçeneklerini incele.

### 5.2. Counterfactual History Reasoning Dataset

Kaynak:

https://huggingface.co/datasets/strickvl/counterfactual_history_reasoning

Kullanım amacı:

- Alternatif tarih senaryolarını incelemek.
- Karşıolgusal muhakeme örneklerini belirlemek.
- Senaryo üretici ajanına few-shot örnekleri sağlamak.
- Neden-sonuç ilişkilerinin yapılandırılmasına yardımcı olmak.

Bu veri seti sentetik örnekler içermektedir. Gerçek tarihsel bilgi kaynağı olarak kullanılmamalıdır.

Sentetik veri ile gerçek tarihsel veriyi aynı koleksiyonda karıştırma.

Veri setindeki uzun muhakeme metinlerini doğrudan modelin güvenilir iç düşüncesi olarak kabul etme. Yalnızca doğrulanabilir senaryo yapısını, varsayımları ve kısa nedensel açıklamaları örnek olarak kullan.

### 5.3. WhatIfBench

Kaynak:

https://huggingface.co/datasets/zju-gt/WhatIfBench

Kullanım amacı:

- Karşıolgusal muhakeme değerlendirmesi.
- Alternatif tarih senaryolarının tutarlılık analizi.
- Uzun vadeli neden-sonuç ilişkilerinin değerlendirilmesi.
- Tek ajan ve çoklu ajan sistemlerinin karşılaştırılması.

Tarih ve toplum bilimleriyle ilgili alt kümeleri incele.

Bu veri setini bağımsız değerlendirme amacıyla kullan.

Test sorularını ve referans değerlendirme kriterlerini senaryo üretici ajanının promptuna, RAG veri tabanına veya few-shot örneklerine dahil etme.

### 5.4. EventKG

Kaynak:

https://eventkg.l3s.uni-hannover.de/data.html

Kullanım amacı:

- Tarihsel bilgi grafiği oluşturma.
- Olaylar arasındaki ilişkiler.
- Aktör ve olay ilişkileri.
- Olayların zamansal ve coğrafi bağlantıları.

Veri setinin gerekli küçük alt kümelerini kullanmayı araştır.

Her bilgi grafiği ilişkisinin nedensellik ifade etmediğini dikkate al.

EventKG erişimi veya veri boyutu proje koşullarına uygun değilse bunu raporla. Kaynaklandırılmış HistoryBank verilerinden sınırlı bir NetworkX grafiği oluşturmayı alternatif olarak değerlendir.

### 5.5. Veri seti ön incelemesi

Her veri seti için aşağıdaki bilgileri belirle:

- Erişim durumu
- Resmi kaynak
- Lisans
- Veri boyutu
- Kayıt sayısı
- Sütunlar
- Veri formatı
- Örnek kayıtlar
- Dil dağılımı
- Tarih aralığı
- Eksik veriler
- Tekrar eden kayıtlar
- Veri kalitesi
- Projede kullanılma amacı
- İndirme ve işleme gereksinimleri

Sonuçları DATASET_ANALYSIS.md dosyasına yaz.

Doğrulamadığın veri seti bilgilerini uydurma.

Lisansı belirsiz veya kullanıma uygun olmayan verileri otomatik olarak dahil etme.

Başlangıçta toplam 250 MB'ı aşmayacak veri indirme bütçesi kullan. Daha büyük indirmeler öncesinde gerekçesini açıkla ve kullanıcı onayı al.

### 5.6. Başlangıç tarihsel olayları

İlk işlevsel sürüm için aşağıdaki olayları destekle:

- İstanbul'un Fethi
- Kristof Kolomb'un Amerika'ya ulaşması
- Matbaanın Avrupa'da yaygınlaşması
- Fransız Devrimi
- Sanayi Devrimi
- Telefonun geliştirilmesi
- Wright Kardeşler'in motorlu uçuşu
- Birinci Dünya Savaşı'nın başlaması
- Sputnik 1'in uzaya gönderilmesi
- Apollo 11 ve Ay'a ilk insanlı iniş
- Berlin Duvarı'nın yıkılması

Bu olaylar için veri setlerinden ulaşılabilir kayıtları seç. Yetersiz kalan tarihsel bağlamı güvenilir ve açık erişimli kaynaklarla tamamla. Her bilgi parçasına kaynak kimliği ekle.

Veri mimarisini daha fazla olay eklenebilecek biçimde tasarla.

## 6. MULTI-AGENT MİMARİSİ

LangGraph kullanarak gerçek bir çoklu ajan iş akışı oluştur.

Dört ayrı ajan bulunmalıdır. Yalnızca dört farklı isimle aynı promptun çalıştırılması kabul edilmez.

Her ajanın ayrı sistem talimatı, sorumluluğu, giriş şeması, çıkış şeması ve ihtiyaç duyduğu bilgiye erişimi bulunmalıdır.

### Agent 1 – Historian Agent

Tarih Uzmanı Ajanı.

Görevleri:

- RAG sisteminden ilgili tarihsel kayıtları getirmek.
- Olayın tarihsel arka planını oluşturmak.
- Olayın nedenlerini ve sonuçlarını belirlemek.
- Önemli aktörleri ve dönemin teknolojik koşullarını belirlemek.
- Kaynak kimliklerini göstermek.
- Müdahalenin gerçekleştiği tarihsel kırılma noktasını belirlemek.
- Doğrulanmış gerçekler ile belirsiz bilgileri ayırmak.

Kaynakta bulunmayan bilgileri kesin gerçek olarak sunmamalıdır.

### Agent 2 – Scenario Generator Agent

Alternatif Senaryo Üretici Ajanı.

Görevleri:

- Kullanıcı müdahalesini analiz etmek.
- Tarihsel koşullara göre yeni bir alternatif durum oluşturmak.
- Kısa, orta ve uzun vadeli sonuçlar üretmek.
- Kronolojik bir alternatif zaman çizelgesi oluşturmak.
- Her önemli sonuç için kısa nedensel açıklama oluşturmak.
- Önceki simülasyon durumunu ve kararları korumak.
- Kullanıcıya üç yeni müdahale önermek.
- Alternatif sonuçları varsayımsal olarak işaretlemek.

### Agent 3 – Impact Analysis Agent

Etki Analizi Ajanı.

Alternatif senaryonun aşağıdaki alanlardaki etkilerini incelemelidir:

- Ekonomi
- Siyaset
- Toplum
- Kültür
- Bilim
- Teknoloji
- Eğitim
- Uluslararası ilişkiler

Her kategori için:

- Olası değişim
- Değişimin gerekçesi
- Doğrudan ve dolaylı etkiler
- Belirsizlikler
- Alternatif sonuç ihtimalleri

üretilmelidir.

Gerçek veriye dayanmayan sayısal tahminler, kesin olasılık yüzdeleri veya ekonomik büyüme oranları uydurulmamalıdır.

### Agent 4 – Consistency Critic Agent

Tutarlılık Denetçisi Ajanı.

Görevleri:

- Kronolojik tutarsızlıkları belirlemek.
- Döneme ait olmayan teknolojileri tespit etmek.
- Önceki kararlarla çelişen sonuçları bulmak.
- Açıklanmamış neden-sonuç ilişkilerini tespit etmek.
- Kaynağı olmayan gerçek tarihsel iddiaları belirlemek.
- Gereğinden fazla kesin ifadeleri tespit etmek.
- Senaryo üretici ajanına yapılandırılmış düzeltme önerileri vermek.

Bir senaryonun denetimden geçmesi onun tarihsel olarak kesin doğru olduğu anlamına gelmez.

### Orchestrator

Ajanları yöneten merkezi kontrol mekanizması oluştur.

LangGraph StateGraph kullanarak koşullu bir iş akışı tasarla:

START → Historian → Scenario Generator → Impact Analyzer → Critic → Rule Validator → END

Tutarsızlık bulunursa:

Critic/Rule Validator → Scenario Generator → Impact Analyzer → Critic → Rule Validator

Düzeltme döngüsü en fazla iki tur çalışmalıdır.

Son denetim başarısızsa hata nedenleri kullanıcıya açıkça gösterilmelidir.

Ajanların çalışma sürelerini, çıktı durumlarını, çağrı sayılarını ve gerçek denetim bulgularını kaydet.

## 7. RAG BİLGİ ERİŞİMİ

Gerçek tarihsel bilgiler için bağımsız bir retrieval sistemi geliştir.

İlk aşamada aşağıdaki yöntemleri kullan:

- Metin ön işleme
- TF-IDF Vectorization
- Cosine Similarity
- Top-K Retrieval
- Metadata Filtering
- Tarih aralığına göre filtreleme
- Olay kimliğine göre filtreleme

Türkçe kullanıcı sorgularıyla İngilizce veri setleri arasındaki dil farkını dikkate al. Çok dilli arama, yerel çeviri veya Türkçe-İngilizce olay anahtar kelimeleri gibi ücretsiz yöntemleri değerlendir ve uygulanan çözümü belgele.

Her tarihsel bilgi parçası için benzersiz bir source_id oluştur.

RAG sonuçları aşağıdaki bilgileri içermelidir:

- Source ID
- Belge başlığı
- Olay kimliği
- Tarih aralığı
- Metin içeriği
- Benzerlik skoru
- Orijinal kaynak URL'si

Benzerlik skorunun tarihsel doğruluk yüzdesi olmadığını dikkate al.

Bilgi tabanında uygun kayıt bulunamadığında modelin sahte kaynak üretmesini engelle.

Gerçek tarihsel bilgi getirme aşamasıyla varsayımsal senaryo üretimini birbirinden ayır.

## 8. DURUM UZAYI VE KARAR AĞACI

Kullanıcının her müdahalesini yeni bir durum olarak temsil et.

Her düğüm aşağıdaki alanlara sahip olmalıdır:

- node_id
- parent_id
- simulation_id
- historical_event_id
- intervention
- intervention_year
- timeline
- consequences
- agent_outputs
- validation_status
- source_ids
- created_at

Her durumun önceki durumla bağlantısı korunmalıdır.

Kullanıcı önceki bir düğüme dönerek yeni bir dal oluşturabilmelidir. Eski alternatif dallar silinmemelidir.

NetworkX kullanarak dallanan karar ağacı oluştur.

BFS algoritmasını oluşturulmuş düğümleri seviyelerine göre dolaşmak, alternatif dalları listelemek ve durum uzayını incelemek için gerçekten uygula.

DFS algoritmasını bir dalın geçmişini veya alt ağacını incelemek için kullan.

Yalnızca kütüphane adı kullanmakla kalma; algoritmaların proje içindeki işlevlerini göster ve test et.

Bir simülasyon dalında en fazla beş müdahale yapılabilsin.

Her adımda üç hazır karar ve bir serbest karar giriş alanı bulunsun.

Olası bütün dalları önceden LLM ile üretme. Yalnızca kullanıcının seçtiği dalı genişlet.

## 9. NEDEN-SONUÇ GRAFİĞİ

NetworkX kullanarak yönlü bir neden-sonuç grafiği oluştur.

Düğümler:

- Kullanıcı müdahalesi
- Tarihsel koşullar
- Doğrudan etkiler
- Dolaylı etkiler
- Sonraki alternatif gelişmeler

Bağlantılar:

- Kaynakla desteklenen tarihsel ilişkiler
- Varsayımsal neden-sonuç ilişkileri
- Bağımlılık ilişkileri
- Zamansal ilişkiler

Bağlantı türlerini açıkça ayır.

Grafikte gerçek tarihsel ilişkiler ile modelin ürettiği varsayımsal ilişkileri farklı renklerde göster.

Kullanıcı bir düğüm seçtiğinde ilgili açıklamayı görebilsin.

Nedensellik yalnızca kronolojik yakınlığa dayanarak kurulmasın.

Grafikte geçersiz bağlantı, eksik düğüm ve döngü kontrolleri yap. Nedensel döngüler için zamansal olarak ayrıştırılmış düğümler kullan veya sınırlılığı açıkça belirt.

## 10. KURAL TABANLI DENETİM

LLM denetiminin yanında Python ile bağımsız çalışan bir doğrulama modülü geliştir.

Aşağıdaki kontrolleri uygula:

1. Kronolojik sıra kontrolü.
2. Müdahale tarihinden önceki gerçek tarih kayıtlarının değiştirilmemesi.
3. Geçerli kaynak kimliği kontrolü.
4. Zorunlu veri alanlarının kontrolü.
5. Geçersiz ebeveyn düğüm kontrolü.
6. Önceki kullanıcı kararlarının korunması.
7. Nedensel bağlantıların hedef düğüm kontrolü.
8. Simülasyon derinliği kontrolü.
9. Tarih aralığı kontrolü.
10. Tekrar eden olayların kontrolü.
11. Tanımlı tarihsel teknoloji kısıtlarının kontrolü.
12. Varsayımsal olayların gerçek tarih olarak işaretlenmemesi.

Teknolojik veya anlamsal tutarlılığın tamamını basit Python kurallarıyla doğrulayabileceğini iddia etme. Otomatik kontrol ile LLM değerlendirmesini birbirinden ayır.

Pydantic kullanarak ajan çıktıları için yapılandırılmış veri şemaları oluştur.

Gemini'nin desteklediği structured output yöntemini kullan.

Geçersiz JSON durumunda kontrollü hata yönetimi gerçekleştir.

## 11. API KOTA YÖNETİMİ

Ücretsiz API kotasını korumak için merkezi bir API yöneticisi geliştir.

- İstek sayılarını kaydet.
- Mümkünse gerçek token kullanımını kaydet.
- Dakikalık ve günlük istek sınırlarını kullanıcı tarafından ayarlanabilir yap.
- Limitleri güncel resmi belgeler ve hesap kotası üzerinden belirle.
- Aynı tarihsel bağlam için yerel önbellekleme kullan.
- Streamlit yeniden çalıştırıldığında aynı API isteğini gereksiz şekilde tekrar gönderme.
- Aynı anda kontrolsüz API çağrısı yapma.
- API timeout kontrolü ekle.
- Sınırlı sayıda retry ve exponential backoff uygula.
- 429, 403, bağlantı ve model erişim hatalarını doğru yönet.
- Kota dolduğunda yeni simülasyon çağrılarını durdur.
- Ücretli modele veya servise otomatik geçiş yapma.

Düzeltme çağrıları dahil her simülasyon adımında en fazla 10 API isteği yapılabilsin. Ağ hataları nedeniyle yapılan tekrarları da bu bütçeye dahil et.

Kullanıcı arayüzünde kullanılan model, çalışma modu ve yerel istek sayısı gösterilsin.

API'nin gerçek kalan kotasını öğrenemiyorsan tahmini veya yerel sayaç olduğunu açıkça belirt.

## 12. VERİTABANI VE SİMÜLASYON HAFIZASI

SQLite kullan.

Veritabanında aşağıdaki tabloları oluştur:

- historical_events
- historical_sources
- simulations
- simulation_nodes
- user_decisions
- timeline_events
- causal_relations
- agent_executions
- validation_results
- api_usage
- evaluation_results

Bir simülasyon tamamlanmadan önce yapısal doğrulamadan geçirilsin.

Başarısız API isteği nedeniyle mevcut simülasyon verileri bozulmamalıdır.

Kullanıcı önceki simülasyonları görüntüleyebilmeli ve kaldığı yerden devam edebilmelidir.

Simülasyonları JSON ve okunabilir HTML raporu olarak dışa aktarma özelliği ekle.

## 13. PROFESYONEL UI/UX TASARIMI – ÇOK ÖNEMLİ

Arayüz bu projenin en önemli parçalarından biridir.

Varsayılan Streamlit görünümünü, basit bir formu veya klasik bir chatbot ekranını kesinlikle istemiyorum.

Uygulama profesyonel bir dijital tarih müzesi, sinematik zaman yolculuğu deneyimi ve geleceğe yönelik bir zaman kontrol merkezi birleşimi gibi görünmelidir.

### Tasarım konsepti

Marka: TIMESHIFT

Alt başlık: Tarihi Yeniden Yaz.

İngilizce slogan: Rewrite the Timeline.

Ana renkler:

- Arka plan: #0B1020
- İkincil arka plan: #151C30
- Antik altın: #D4AF37
- Zaman moru: #8B5CF6
- Turkuaz vurgu: #2DD4BF
- Parşömen beyazı: #F1E9D2

Tarihsel gerçekler için altın ve sıcak tonlar, alternatif tarih için mor ve turkuaz tonları kullan.

Görsel tasarımda:

- Sinematik koyu tema
- Hafif yıldız ve zaman parçacığı animasyonları
- Antik harita dokuları
- Modern cam efekti taşıyan kartlar
- İnce altın çizgiler
- Zaman halkaları
- Yumuşak geçiş animasyonları
- Hover efektleri
- Dengeli gölgeler
- Tarih temalı ikonlar
- Okunabilir modern tipografi
- Başlıklar için klasik serif yazı karakterleri

kullan.

Arayüz çocuk oyunu veya aşırı neon bilim kurgu uygulaması gibi görünmemelidir.

Tarihsel atmosfer ile modern yapay zekâ teknolojisini dengeli biçimde birleştir.

Gereksiz animasyonlarla performansı düşürme. Reduced-motion tercihini destekle.

Ücretli görsel üretim API'si kullanma. Kamu malı veya uygun açık lisanslı tarihsel görselleri tercih et. Görsel kaynaklarını ve lisanslarını kaydet. Görsel bulunmadığında özgün SVG dekoratif öğeleri oluştur.

### Sayfa 1 – Ana Sayfa

Etkileyici bir açılış ekranı oluştur.

Büyük TimeShift logosu, animasyonlu zaman halkası veya zaman portalı, karanlık tarihsel arka plan, büyük başlık ve güçlü bir başlangıç butonu bulunmalıdır.

Ana metin:

"Tarih yazıldı. Peki ya yeniden yazılabilseydi?"

Alt açıklama:

"Geçmişin kırılma noktalarını keşfet, kararlarını değiştir ve yapay zekâ ile alternatif zaman çizelgeleri oluştur."

Buton: Zaman Yolculuğuna Başla

Alt bölümde uygulamanın temel özelliklerini ve veri tabanındaki gerçek olay sayılarını göster.

Sahte kullanıcı sayıları, uydurma başarı yüzdeleri veya gerçek olmayan istatistikler ekleme.

### Sayfa 2 – Tarih Arşivi

Tarihsel olayları görsel kartlar şeklinde göster.

Her kartta:

- Tarihsel görsel
- Olayın tarihi
- Olay adı
- Kategori
- Kısa açıklama
- Keşfet butonu

bulunsun.

Kategori filtreleri:

- Bilim ve Teknoloji
- Savaş ve Siyaset
- Keşifler
- Toplumsal Dönüşümler
- Kültür ve Sanat

Arama özelliği ekle.

Olayları yalnızca küçük dropdown listesiyle seçtirme.

### Sayfa 3 – Zaman Yolculuğu Merkezi

Uygulamanın ana simülasyon ekranı.

Masaüstünde üç ana bölge oluştur.

Sol bölüm:

- Seçilen tarihsel olay
- Tarihsel arka plan
- Tarihsel aktörler
- Gerçek olaylar
- Kaynaklar

Orta bölüm:

- Gerçek zaman çizelgesi
- Tarihsel kırılma noktası
- Alternatif zaman çizelgesi
- Dallanan karar ağacı
- Seçilebilir zaman düğümleri

Sağ bölüm:

- Dört yapay zekâ ajanı
- Ajan çalışma durumu
- Ajanların kısa çıktı özetleri
- Tutarlılık denetimleri
- API kullanım bilgisi

Alt bölümde müdahale paneli bulunsun.

Üç adet dinamik karar kartı ve kullanıcının kendi kararını girebileceği alan ekle.

Ana buton:

"Zaman Çizelgesini Değiştir"

Gerçek API çalışırken ajanların durumunu gerçek iş akışına göre güncelle.

Sahte yükleme aşamaları, sahte analizler veya gerçekte çalışmayan ajan göstergeleri oluşturma.

### Sayfa 4 – Alternatif Dünya Analizi

Senaryonun sonuçlarını kategori bazlı kartlarla göster.

- Ekonomik etkiler
- Siyasi etkiler
- Toplumsal etkiler
- Kültürel etkiler
- Teknolojik etkiler
- Bilimsel etkiler
- Eğitim üzerindeki etkiler
- Uluslararası ilişkiler

Kullanıcı her kategorinin ayrıntısını açabilsin.

Gerçek tarih ve alternatif tarih için iki sütunlu karşılaştırma görünümü oluştur.

Kısa, orta ve uzun vadeli etkileri ayrı sekmelerde göster.

Varsayımsal sonuçlar açıkça etiketlensin.

### Sayfa 5 – Neden-Sonuç Haritası

Plotly ve NetworkX kullanarak etkileşimli bir bilgi grafiği oluştur.

Düğüm renkleri:

- Kullanıcı müdahalesi: Mor
- Gerçek tarih: Altın
- Doğrudan etkiler: Turkuaz
- Dolaylı etkiler: Mavi
- Belirsiz sonuçlar: Gri

Yakınlaştırma, uzaklaştırma, düğüm inceleme ve kategori filtreleme özellikleri ekle.

### Sayfa 6 – Zaman Çizelgesi Arşivim

Kullanıcının önceki simülasyonlarını göster.

- Oluşturulan alternatif evrenler
- Başlangıç tarihsel olayı
- Müdahale sayısı
- Oluşturulma tarihi
- Son durum
- Simülasyona devam etme
- Alternatif dal oluşturma
- Dışa aktarma

Her senaryo için küçük zaman çizelgesi önizlemesi oluştur.

### Sayfa 7 – Yapay Zekâ Laboratuvarı

Bu sayfa akademik sunumda kullanılacaktır.

Aşağıdakileri göster:

- Multi-Agent mimarisi
- RAG iş akışı
- Veri seti bilgileri
- Kullanılan LLM
- Ajanların görevleri
- Durum uzayı arama algoritmaları
- Gerçek deney sonuçları
- Model karşılaştırma grafikleri
- Kronolojik tutarlılık
- Kaynak doğrulama
- Yanıt süreleri
- API kullanımı

Deneyler henüz çalıştırılmadıysa "Henüz ölçülmedi" göster.

Başarı metriklerini uydurma.

### Sayfa 8 – Proje Hakkında

Projenin amacı, yöntemleri, kullanılan veri setleri, sınırlılıkları, kaynakları ve akademik açıklamaları bulunmalıdır.

Tarihsel gerçek ile karşıolgusal simülasyon arasındaki farkı açıkla.

### Arayüz kalite kriterleri

- Masaüstü ve mobil ekranlarda kullanılabilir.
- Türkçe karakter desteği.
- Tutarlı renk paleti.
- Profesyonel tipografi.
- Taşma ve hizalama hatası olmaması.
- Çalışan navigasyon.
- Çalışan butonlar.
- Boş durum tasarımları.
- Hata durum tasarımları.
- Yükleme durumları.
- Yeterli kontrast ve klavye erişilebilirliği.
- Etkileşimli grafikler.
- Varsayılan Streamlit tasarımından belirgin biçimde farklı görünüm.

CSS ve görsel bileşenleri modüler dosyalarda tut.

Gerektiğinde Streamlit Custom Components kullan. Streamlit'in işlevselliğini bozan kırılgan CSS veya JavaScript çözümlerinden kaçın.

Kullanıcının girdiği metinleri ve LLM çıktılarını HTML olarak işlerken XSS riskine karşı güvenli biçimde escape et.

## 14. AKADEMİK DENEYLER

Proje yalnızca çalışır bir web uygulamasıyla tamamlanmayacaktır.

Dört sistem yapılandırmasını karşılaştır.

Deney A – Baseline:

Tek LLM, RAG yok, çoklu ajan yok.

Deney B – RAG:

Tek LLM ve RAG.

Deney C – Multi-Agent:

RAG ve dört ajan.

Deney D – TimeShift:

RAG, dört ajan, kural tabanlı denetim ve düzeltme döngüsü.

Bütün deneylerde mümkün olduğunca aynı model ve karşılaştırılabilir ayarlar kullanılmalıdır.

İlk aşamada küçük bir pilot test hazırla.

Daha sonra ücretsiz API kotası elverdiği ölçüde 30 bağımsız test senaryosuna ulaşmayı hedefle.

Testler kaldığı yerden devam edebilmeli, tamamlanan API çağrıları yeniden yapılmamalıdır.

Benchmark sonuçlarını JSON ve CSV olarak sakla.

### Ölçülecek metrikler

- Gerçek tarihsel bilgi doğruluğu
- Kronolojik tutarlılık oranı
- Kaynak kimliği geçerliliği
- Kaynakların iddiayı destekleme oranı
- JSON şemasına uygunluk
- Önceki kararları koruma oranı
- Nedensel tutarlılık
- İnsan değerlendirmesi
- Ajan başına çalışma süresi
- Toplam yanıt süresi
- API çağrısı sayısı
- Token kullanımı
- Düzeltme öncesi ve sonrası hata sayısı
- RAG için uygun etiket varsa Recall@K ve Precision@K

Alternatif tarihin gerçekten yaşanıp yaşanmayacağını ölçtüğünü iddia etme.

Metriklerin formüllerini EVALUATION_PROTOCOL.md dosyasında açıkla.

LLM değerlendirmesi ile insan değerlendirmesini birbirinden ayır. Aynı modelin kendi çıktısını değerlendirmesinin sınırlılıklarını belirt.

Hedef değerleri deneysel sonuç gibi gösterme.

## 15. PROJE SINIRLILIKLARI

- İlk sürüm sınırlı sayıda tarihsel olay içerecektir.
- Dört yapay zekâ ajanı kullanılacaktır.
- Bir dalda en fazla beş müdahale bulunacaktır.
- Alternatif zaman çizelgesi ilk kırılma noktasından itibaren en fazla 50 yıllık bir dönemi kapsayacaktır.
- Her adımda üç hazır karar önerilecektir.
- En fazla iki düzeltme turu yapılacaktır.
- Ücretsiz API kotasıyla sınırlı kalınacaktır.
- Alternatif tarih senaryoları varsayımsaldır.
- Tarihsel bilgi tabanları eksik veya yanlı bilgiler içerebilir.
- LLM tarihsel hata üretebilir.
- Modelin tutarlılık denetiminden geçmesi kesin doğruluk sağlamaz.
- Fine-tuning yapılmayacaktır.
- Gerçek tarihsel olasılık tahmini yapılmayacaktır.

Kullanıcıya bu sınırlılıkları açık şekilde göster.

## 16. PROJE DOSYA MİMARİSİ

Aşağıdaki modüler mimariyi temel al. Gerektiğinde gerekçeli değişiklik yap.

    TimeShift/
    ├── app.py
    ├── config.py
    ├── agents/
    │   ├── historian.py
    │   ├── scenario_generator.py
    │   ├── impact_analyzer.py
    │   └── critic.py
    ├── core/
    │   ├── llm_client.py
    │   ├── mock_llm.py
    │   ├── orchestrator.py
    │   ├── schemas.py
    │   ├── state.py
    │   ├── retriever.py
    │   ├── knowledge_graph.py
    │   ├── decision_tree.py
    │   ├── search_algorithms.py
    │   ├── validator.py
    │   ├── quota_manager.py
    │   └── simulation_engine.py
    ├── prompts/
    ├── data/
    │   ├── raw/
    │   ├── processed/
    │   ├── demo/
    │   ├── evaluation/
    │   └── sources/
    ├── scripts/
    │   ├── download_datasets.py
    │   ├── analyze_datasets.py
    │   ├── prepare_datasets.py
    │   ├── build_retrieval_index.py
    │   └── test_api.py
    ├── database/
    │   ├── storage.py
    │   └── schema.sql
    ├── ui/
    │   ├── pages/
    │   ├── components/
    │   ├── styles/
    │   └── visualizations/
    ├── assets/
    │   ├── images/
    │   ├── icons/
    │   └── fonts/
    ├── evaluation/
    │   ├── baseline.py
    │   ├── metrics.py
    │   ├── benchmark.py
    │   └── results/
    ├── tests/
    ├── docs/
    ├── .streamlit/
    │   └── config.toml
    ├── .env.example
    ├── .gitignore
    ├── requirements.txt
    └── README.md

## 17. TEST GEREKLİLİKLERİ

Pytest ile otomatik testler oluştur.

Aşağıdaki durumları özellikle test et:

- API anahtarının olmaması
- Geçersiz API anahtarı
- API kota hatası
- API timeout
- Geçersiz model adı
- Bozuk JSON çıktısı
- Boş RAG sonucu
- Geçersiz kaynak kimliği
- Kronolojik tutarsızlık
- Müdahaleden önceki tarihin değiştirilmesi
- Önceki kararların kaybolması
- Beşinci müdahaleden sonra derinlik sınırı
- Önceki düğümden farklı dal oluşturulması
- Eski dalların korunması
- BFS ve DFS sonuçları
- Düzeltme döngüsünün maksimum sınırı
- SQLite kayıt ve yükleme
- API isteğinin tekrar gönderilmemesi
- Demo Mode ile Live Mode ayrımı

Kullanıcı müdahalelerinin sistem talimatı olarak yorumlanmasını engelle. Kullanıcı girdilerini ve veri setlerinden alınan metinleri güvenilmeyen veri olarak işle.

Ajanların harici komut çalıştırmasına, dosya silmesine, API anahtarını görmesine veya maliyetli araçları çağırmasına izin verme.

Otomatik testler ücretsiz çalışmalıdır ve gerçek Gemini API çağrısı yapmamalıdır.

Arayüz için de smoke test yap. Uygulamanın açıldığını ve temel kullanıcı akışlarının çalıştığını kontrol et. Tarayıcı inceleme imkânın varsa masaüstü ve mobil görünümü değerlendir.

## 18. DOKÜMANTASYON

Aşağıdaki dosyaları oluştur:

- README.md
- PROJECT_SPECIFICATION.md
- ARCHITECTURE.md
- DATASET_ANALYSIS.md
- EVALUATION_PROTOCOL.md
- LIMITATIONS.md
- DEVELOPMENT_LOG.md
- PROGRESS.md

README.md içinde kurulum, çalışma komutları, ücretsiz API yapılandırması, demo modu ve sorun giderme bilgileri yer alsın.

ARCHITECTURE.md içerisinde Mermaid ile ajan mimarisi, veri akışı, durum geçişleri ve veritabanı ilişkileri gösterilsin.

PROGRESS.md içerisinde tamamlanan işler, test sonuçları, açık sorunlar ve sonraki görevler yer alsın.

Dosyaları güncel tut. Böylece sonraki Codex oturumlarında bütün proje bağlamının yeniden anlatılması gerekmesin.

## 19. GELİŞTİRME SIRASI

Aşağıdaki aşamalara göre ilerle:

Aşama 1: Mevcut ortamın ve proje klasörünün analizi.

Aşama 2: Teknik dokümantasyon ve proje iskeleti.

Aşama 3: Veri setlerinin erişim, lisans ve boyut analizi.

Aşama 4: Uygun veri alt kümelerinin hazırlanması.

Aşama 5: RAG ve TF-IDF sistemi.

Aşama 6: Veri şemaları ve LLM istemcisi.

Aşama 7: Dört ayrı yapay zekâ ajanı.

Aşama 8: LangGraph orchestrator ve düzeltme döngüsü.

Aşama 9: Kural tabanlı doğrulama.

Aşama 10: Durum uzayı, BFS, DFS ve karar ağacı.

Aşama 11: Bilgi grafiği ve neden-sonuç haritası.

Aşama 12: SQLite ve simülasyon hafızası.

Aşama 13: Profesyonel kullanıcı arayüzü.

Aşama 14: Entegrasyon ve otomatik testler.

Aşama 15: Kullanıcının ücretsiz Gemini API yapılandırmasıyla canlı test.

Aşama 16: Karşılaştırmalı akademik deneyler.

Aşama 17: Son kalite kontrolü ve proje dokümantasyonu.

Her aşama sonunda PROGRESS.md dosyasını güncelle.

Basit ve geri alınabilir teknik kararları kendin ver. Her küçük dosya oluşturma işlemi için kullanıcıdan onay isteme.

Ancak ücret doğurabilecek işlemler, büyük veri indirmeleri, mevcut kullanıcı dosyalarının silinmesi, API anahtarı gerektiren işlemler ve temel proje kapsamının değiştirilmesi için kullanıcı onayı al.

API anahtarı bulunmuyorsa diğer geliştirme aşamalarını tamamlayabildiğin ölçüde sürdür.

Toplu benchmark çalıştırmadan önce gereken tahmini API çağrısı sayısını belirle ve kullanıcıya bildir.

## 20. PROJE TAMAMLANMA KRİTERLERİ

Aşağıdaki gereklilikler doğrulanmadan projeyi tamamlanmış olarak işaretleme:

- Uygulama yerel ortamda çalışıyor.
- Gerçek tarihsel veri seti entegrasyonu gerçekleştirildi.
- RAG sistemi gerçek veriler üzerinde çalışıyor.
- Dört yapay zekâ ajanı ayrı görevler gerçekleştiriyor.
- LangGraph üzerinden koşullu iş akışı çalışıyor.
- Kullanıcı kararları yeni tarihsel durumlar oluşturuyor.
- Önceki kararlara dönülebiliyor.
- Alternatif dallar saklanıyor.
- BFS ve DFS işlevleri çalışıyor.
- Neden-sonuç grafiği gösteriliyor.
- Kural tabanlı doğrulama çalışıyor.
- API kota yönetimi mevcut.
- Gerçek tarih ve alternatif tarih ayrılıyor.
- Simülasyonlar SQLite üzerinde saklanıyor.
- Profesyonel tarih ve zaman yolculuğu temalı arayüz çalışıyor.
- Testler gerçekleştirildi.
- Akademik deney altyapısı hazır.
- Gerçekleştirilen deneylerin sonuçları raporlandı.
- Kullanım kılavuzu hazır.

Demo modunda tamamlanan bir özelliği canlı API modunda doğrulanmış gibi gösterme.

Başarısız olan veya gerçekleştirilemeyen işlemleri gizleme.

## 21. ÇALIŞMA TALİMATI

Şimdi proje üzerinde çalışmaya başla.

Önce mevcut klasörü, Python ortamını ve kurulu kütüphaneleri incele.

Kısa bir teknik uygulama planı oluştur ve doğrudan proje dosyalarını oluşturmaya geç.

Yalnızca plan hazırlayıp durma.

Placeholder fonksiyonlar, göstermelik ajanlar, çalışmayan butonlar veya sahte test sonuçları içeren bir proje teslim etme.

Modüler, sürdürülebilir ve akademik olarak savunulabilir gerçek bir sistem geliştir.

Öncelikle uçtan uca çalışan temel bir sürüm oluştur. Daha sonra bütün teknik özellikleri ve görsel tasarımı geliştir.

Bir özellik planlanmış ancak tamamlanmamışsa bunu PROGRESS.md üzerinde açıkça belirt.

İşlem sonunda:

- Oluşturulan dosyaları
- Tamamlanan özellikleri
- Kullanılan gerçek veri setlerini
- Gerçek test sonuçlarını
- API erişim durumunu
- Kalan görevleri
- Uygulamayı başlatma komutunu

Türkçe olarak raporla.

Proje geliştirme sürecine başla.
