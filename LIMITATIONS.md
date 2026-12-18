- **Alternatif tarih varsayımsaldır.** Üretilen senaryolar gerçek tarihsel olasılık tahmini değildir; sistem
  bir senaryonun "gerçekleşme ihtimalini" ölçmez.
- **Denetimden geçmek doğruluk garantisi değildir.** Kural tabanlı denetim yalnızca yapısal kuralları kontrol eder;
  LLM denetçisi aynı modeli kullandığı için öz-değerlendirme yanlılığı taşır.
- **LLM tarihsel hata üretebilir.** Tarih uzmanı ajanı kaynaklara bağlı tutulur ve kaynaksız iddialar
  "belirsiz" olarak işaretlenir, yine de yanlış yorum yapabilir.
- **Bilgi tabanı sınırlı ve yanlı olabilir.** İlk sürüm 11 olay ve 58 kaynak parçası içerir. Parçalar Wikipedia
  maddelerinden yazılmış özetlerdir; ansiklopedik kaynakların eksiklik ve yanlılıklarını taşır.
- **HistoryBank verisi kullanılamadı.** GitHub deposu yalnızca kod içeriyor; Hugging Face veri setleri ve EventKG
  geliştirme ortamından doğrulanamadı (bkz. DATASET_ANALYSIS.md).
- **Sınırlar:** dal başına en fazla 5 müdahale, ilk kırılma noktasından itibaren en fazla 50 yıl, her adımda 3 hazır
  öneri, en fazla 2 düzeltme turu, adım başına en fazla 10 API isteği.
- **Ücretsiz API kotası.** Ücretsiz katman limitleri değişebilir; uygulamadaki sayaçlar yereldir, gerçek kalan kotayı göstermez.
- **Teknoloji kontrolü sınırlıdır.** Döneme uymayan teknoloji kontrolü 15 terimlik bir listeye dayanır ve yalnızca uyarı üretir.
- **Çok dilli arama basittir.** Türkçe sorgular küçük bir sözlük ve olay anahtar kelimeleriyle İngilizceye genişletilir; anlamsal arama yapılmaz.
- **Fine-tuning yapılmamıştır.** Model hazır olarak kullanılır.
- **Demo/Test modları gerçek yapay zekâ çıkarımı değildir** ve akademik ölçümlere dahil edilmez.
