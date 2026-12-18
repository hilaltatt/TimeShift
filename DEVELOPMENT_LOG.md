# Geliştirme Günlüğü

## 2026-12-17 – Oturum 1 (ilk uçtan uca sürüm)
**Ortam incelemesi.** Proje klasörü boştu. Geliştirme ve testler Linux sanal ortamlarında (Python 3.11 ve 3.13)
yapıldı; Windows 11 üzerinde henüz çalıştırılmadı.

**Veri erişimi bulguları.**
* HistoryBank deposu klonlandı (2,2 MB): veri dosyası yok, yalnızca ön işleme kodu var; LICENSE yok.
* `huggingface.co` geliştirme ortamının ağ politikasınca engellendi → counterfactual_history_reasoning ve
  WhatIfBench doğrulanamadı. İndirme/analiz scriptleri yazıldı, kullanıcı makinesinde çalıştırılacak.
* EventKG boyutu nedeniyle indirilmedi.
* Karar: 11 olay için Wikipedia maddelerinden yazılmış, kaynak bağlantılı 58 parçalık seed bilgi tabanı.

**Teknik kararlar.**
* Model adı koda gömülmedi; `GEMINI_MODEL` + `scripts/test_api.py` ile seçiliyor.
* LLM şemaları varsayılan değer içermiyor (Gemini structured output uyumluluğu için).
* Adım bütçesi 10: akış en kötü durumda 1 (historian) + 3 tur × 3 ajan = 10 çağrı.
* Kural doğrulayıcıda hata yoksa düğüm kaydedilir; denetçi hatası kalırsa düğüm "critic_warnings" durumuyla
  kaydedilir ve bulgular gösterilir. Kural hatası kalırsa düğüm kaydedilmez.
* Teknoloji kuralı (R11) yalnızca uyarıdır; alternatif tarih teknolojiyi hızlandırabilir ama açıklanmalıdır.
* Terim eşleştirme kelime başında önek ile (Türkçe ekler) – "uydurma" kelimesinin "uydu" sayılmaması test edildi.
* `requirements.txt`: numpy 2.5 Python ≥3.12 istediği için Python 3.11 ile çözümlenen sürümler sabitlendi.

**RAG ölçümü.** 26 etiketli Türkçe sorgu: sözlük genişletmesi öncesi K=1 kaynak recall 0,231, sonrası 0,346.
Sözlük bu sorgular görülerek genişletildi → ayrı bir test kümesi gerekiyor (PROGRESS.md açık iş).

**Testler.** 48 pytest testi geçti (Python 3.11 ve 3.13). Arayüz Chrome ile 1440 px genişlikte ekran görüntüsü
alınarak kontrol edildi (Demo Mode).

## 2026-12-18 – Oturum 2 (ilk canlı testler)
* Kurulum: kullanıcının Python 3.15'i ile; requirements alt sınırlara çevrildi, pytest.ini eklendi (scripts/test_api.py test sanılıyordu).
* gemini-3.5-flash-lite 503 (aşırı yoğun) verdi; 2.5 serisi hesapta 404. `test_api.py --probe` eklendi, gemini-3.1-flash-lite seçildi.
* Ücretsiz kota (bu proje): 5 RPM, 20 RPD → .env ve varsayılanlar güncellendi.
* Düzeltme turunda bütçe biterse son tam tur korunuyor; tur bulguları kaydediliyor; 503 için ayrı hata sınıfı; .env her çalıştırmada yeniden okunuyor.
* İlk canlı adım başarılı (10 istek, API hatası yok). Bulgu: Denetçi karşıolgusal sapmayı hata sayıyordu → critic.md düzeltildi.
* baslat.bat: eski Streamlit oturumlarını kapatıp uygulamayı başlatır.
