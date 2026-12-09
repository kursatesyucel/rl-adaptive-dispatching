# Revizyon Denetim Raporu (2026-12-07)

Kapsam: Makaledeki iddiaların kod, ham sonuçlar ve kayıtlarla karşılaştırılması. Kaynak kayıtlar
`analysis/audit/audit_records.json`, `analysis/audit/table2_recomputed_vs_paper.csv`,
`analysis/audit/table3_recomputed_vs_paper.csv` (üretim: `scripts/audit_reproduce.py`).

## 1. Doğrulanan iddialar
| İddia | Kanıt | Sonuç |
|---|---|---|
| 4 öğrenen yapılandırma, 20 ana koşu | `results/runs/main_*/run.json`: dqn/ppo × normal/mixed × tohum 0–4; 20/20 `completed` | Doğrulandı |
| HP araması: 6 aday/algoritma × 2 rejim × 2 tohum = 48 koşu | `results/runs/hp*/run.json` 48/48 `completed`, tohum 100–101; `results/hpsearch_*.csv`; `configs/selected_hp.json` | Doğrulandı |
| Seçim formülü | `scripts/select_hp.py`: ortalama(best_val / SPT_val) 2 rejim × 2 tohum; yeniden hesaplanan SPT doğrulama değeri (1.81545) kayıtla aynı | Doğrulandı |
| Akış ayrımı | Akış tohumu = SeedSequence(taban, ns, scen_id, idx); eğitim ns=1, doğrulama ns=2, test ns=3; 46 test dosyasının hepsi ns=3, smoke=false | Doğrulandı (kod ve meta veriden) |
| Doğrulama kümeleri | normal n=100, mixed n=102 (34/34/34 tabakalı); her run.json'da kayıtlı | Doğrulandı |
| Kontrol noktaları | Her koşuda `best.zip` (kendi rejim doğrulamasında 10k adımda bir, en düşük ortalama bekleme) ve `final.zip` | Doğrulandı; ara kontrol noktası YOK |
| Protokol dondurma → ana koşular → test | FROZEN 12:43:55; ilk ana koşu 12:44:01; son ana koşu bitişi 12:59:53; test değerlendirmeleri 13:00:19–13:08:51 | Doğrulandı (zaman damgalarıyla) |
| Test akışlarının tek kullanımı (v1.0) | 46 test dosyası, hepsi tek oturumda; `write_new` üzerine yazmayı reddediyor | Doğrulandı. Revizyonda γ=1 kontrolü için ikinci kez kullanıldı (açıkça etiketli) |
| Simülatör testleri | 29 simülatör + 3 istatistik testi geçiyor; revizyonda +8 getiri testi → 40/40 | Doğrulandı |
| Eğitim süreleri | run.json `wall_seconds` ortalamaları 437/455/586/499 s; maliyet tablosu ile aynı | Doğrulandı |
| Paket sürümleri | Tüm ana koşularda Python 3.12.4, gymnasium 1.0.0, SB3 2.4.1, torch 2.15.0+cpu | Doğrulandı |
| Donanım | i7-13700H, 31.7 GB kullanılabilir RAM (≈32 GB) | Doğrulandı (sistem sorgusu) |
| Tablo 2 (göreli fark, SPT'ye göre) | Ham veriden bağımsız uygulama ile yeniden hesap: 50 nokta değerinin 50'si aynı; güven aralığı sınırları en fazla 0.03 puan farklı (bootstrap Monte Carlo hatası) | Doğrulandı |
| Tablo 3 (sabit kurallar) | 80 hücrenin 80'i aynı | Doğrulandı |
| B-out kuyruk değerleri | SPT p95 143.3; EDD 107.6; FIFO 112.5; akış bazında SPT p95 > EDD 100/100, > FIFO 98/100 | Doğrulandı |
| Karma rejim karar payları 39.7/30.0/30.3 | run.json `decisions_by_component` | Doğrulandı |
| Normalizasyon gözlem sayıları 7108/7908, kırpma %1.1 (D-out) | normalizer json meta; test json clip_fraction | Doğrulandı |
| Çıkarım 300–470 µs | `analysis/table_inference_us.csv` (301–469) | Doğrulandı |

## 2. Bulunan uyuşmazlıklar
1. **Ödül/getiri ifadesi (Özet ve §3):** "iskontosuz getiri toplam beklemeye eşittir" ifadesi işaret ve ölçek açısından yanlıştı; doğru eşitlik G = −(W − W_pre)/C. §3'teki "getiri artı ön bekleme = −W/C" ifadesi de ölçek karışıktı (doğrusu G − W_pre/C = −W/C). Düzeltildi ve test eklendi.
2. **Oracle-BestFixed yorumu:** "kural seçiminin iyileştirme payı çok küçük" çıkarımı desteklenmiyordu. Düzeltildi.
3. **EDD yorumu:** "k büyüdükçe SPT'ye yaklaşır / FIFO–SPT ekseninde üç nokta" ifadesi k_i değişken olduğunda yanlış. Düzeltildi.
4. **γ yorumu:** "kısa etkin ufuk problemin yerel yapısına daha uygun" nedensel ifadesi desteklenmiyordu; DQN için γ farkları %0.5'in altındaydı. Kaldırıldı.
5. **"Eşit adım bütçesi":** PPO 301,056 (HP aramasında 151,552) adım koştu. "Yaklaşık eşit" olarak düzeltildi.
6. **Yuvarlama:** Metinde PPO L-hi "−0.08%" yazıyordu, tabloda −0.07 (değer −0.075). DQN aralığı metinde "−0.05", tabloda −0.04 (değer −0.045). Metin tabloya uyduruldu.
7. **CHANGELOG/README kaydı:** "Başarısız ilk HP denemesi `failed` durumlu dizinler olarak korundu, koşular `_a1` ekiyle yeniden yapıldı" yazıyordu. Gerçekte dizin oluşmadan import aşamasında düşmüşler; yalnız `logs/failed_attempt0/` logları var ve yeniden koşular ek almadı. Kayıt düzeltildi (eski satır silinmedi, düzeltme notu eklendi).
8. **Kod sürümü:** HP koşuları iki kod özeti taşıyor (14 koşu `e4ee61b3…`, 34 koşu `e88688b5…`); bu daha önce belgelenmemişti. Dosya zamanlarına göre aradaki değişiklik yalnız `scripts/eval_test.py`. Bu yalnızca bir çıkarım.
9. **Simülatör testlerinin eğitimden önce geçtiği:** Metin "Before any training, unit tests checked…" diyordu; bunu destekleyen bir test çalıştırma logu yok. İfade kaldırıldı.
10. **"Little's law … relates the time-integral …":** Little yasası uzun dönem ortalamalarına ilişkin; kullanılan özdeşlik örnek yol özdeşliği. Düzeltildi.
11. **Kaynaklar** (`literature/citation_audit_v2.md`): li2020online'da cilt (21) eksikti ve yayıncı alanı PTI olmalı. Wang & Usher için "tabular" ve "tardiness-oriented" doğrulanamadı. zaki2021 "queueing tasks" yerine tek bir kısıtlı kuyruk görevi içeriyor. lenstra1977 "strongly NP-hard" ifadesi okunabilen sürümle doğrulanamadı, "NP-hard" olarak düzeltildi. Uydurma veya çözülemeyen kaynak bulunmadı.
12. **Depo bağlantısı:** "in the project repository" ifadesi gerçek bir depo varmış izlenimi veriyordu; açık yer tutucu yapıldı.

## 3. Doğrulanamayan unsurlar
- Testlerin ilk ne zaman geçtiği (log yok).
- HP araması sırasında kod özetinin neden değiştiği. Yalnız dosya zamanları var; önceki içerik saklanmamış.
- Wang & Usher (2004, 2005), Aydin & Öztemel (2000), Shahrabi vd. (2017): tam metne erişilemedi, yalnız özetler okundu.
- lenstra1977'nin "strongly" NP-hard sonucu: 1977 dergi metni okunamadı.

## 4. Yeniden çalıştırılan analizler
- Tablo 2 ve 3'ün bağımsız yeniden hesabı (`scripts/audit_reproduce.py`).
- Tüm yöntemler için ortalama, p95 ve en büyük bekleme (`analysis/audit/tail_metrics_all_methods.csv`); B-out için akış bazında sıralama sayımı.
- Getiri özdeşliği testleri (8 yeni test; 40/40 geçti).
- W_pre payı ve EDD seçim uyumu (pilot isim alanı, 200 akış; `analysis/posthoc/diagnostics.json`).
- P1, ortak doğrulama ile kontrol noktası seçimi (40 model × 202 doğrulama akışı): 20/20 koşuda yine best.zip seçildi, sonuçlar değişmedi.
- P2, γ=1 kontrolü (10 yeni eğitim koşusu, Normal rejim): sonuçlar aşağıda.

**P2 sonuçları (γ=1, Normal rejim, 10/10 koşu tamamlandı; test akışlarının ikinci kullanımı, hiçbir seçim yapılmadı):**
- Hiçbir γ=1 yapılandırması hiçbir senaryoda SPT'yi geçmedi: 20 hücrenin 20'sinde SPT'den kötü (%0.08–6.72) ve aralık sıfırın üstünde.
- DQN γ=1 ile γ=0.9 arasında A'da fark yok (−%0.02 [−0.07, 0.04]). B-out (+%3.7), D-out (+%6.7) ve C-tail (+%1.1) senaryolarında daha kötü; B-out ve D-out farkı esas olarak tek bir tohumdan geliyor (tohum 2).
- PPO γ=1 her senaryoda γ=0.9'dan %1.1–6.0 kötü. En iyi doğrulama değerleri 1.852–1.895 (γ=0.9 ile 1.818–1.823; SPT 1.815).
- Diğer hiperparametreler γ=0.9 için seçildiğinden bu, γ=1'in özünde kötü olduğunu göstermez. Mixed rejim kapsanmadı.
- Dosyalar: `analysis/posthoc/ctrlg1_results.csv`, `table_ctrlg1.tex`, `posthoc_numbers.json`.

## 5. Yapılmayan ek deneyler
- Tüm ara kontrol noktaları saklanarak eğitimi yeniden koşup ortak doğrulama ile tam yeniden seçim (20 koşu, ~2–3 saat). Ortak doğrulama analizinin güçlü hali için bu gerekir.
- Mixed rejimde γ=1 (10 koşu). RQ3'teki γ karışıklığını incelemek için gerekir.
- Karar karar kural değiştiren politikalar için bir üst sınır (ör. dinamik programlama veya rollout tabanlı kâhin). Oracle-BestFixed'in yerini alabilecek analiz budur.
- Eşdeğerlik analizi (TOST vb.). Önceden tanımlı bir pratik önem eşiği olmadığı için yapılmadı.
- Akışlar arası birleştirilmiş (tüm işler) %95'lik. Ham csv'de iş düzeyinde bekleme yok; yeniden simülasyon gerekir.
- Bekleme+gecikme birleşik ödülü, gürültülü işlem süresi tahmini.
