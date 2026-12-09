# Phase 1 (P0) — Düzeltme Raporu (revision v2)

Tarih: 2026-12-09 · Temel: `AUDIT_REPORT.md` · Hiçbir eğitim veya test değerlendirmesi yeniden koşulmadı.
Mevcut ham sonuçlar (`results/`) ve v1 analiz dosyaları değiştirilmedi; yeni çıktılar `analysis/v2/`, `figures/v2/`, `scripts/v2/` altında.

| # | Denetim maddesi | Düzeltme | Dosyalar | Doğrulama / regression | Yeniden koşum |
|---|---|---|---|---|---|
| A1 | Eğitim hedefi E[W] ↔ metrik E[W/N] | Fark makalede türetildi ve ölçüldü: 40 hücrede en büyük fark 0,0066 yp, işaret değişimi 0. Yeni ek tablo `tab:obj`. N ile normalize ödül, ayrıcalıklı bilgi gerektirdiği için uygulanmadı (gerekçe makalede). | `scripts/v2/objective_metrics.py` → `analysis/v2/table_objective_metrics.{csv,tex}`, `objective_metrics_summary.json`; `paper/main.tex` (Reward bölümü) | Betik ham test CSV'lerinden üretir; değerler elle yazılmadı | Hayır |
| A2 | Sayaçlar başlatılan bölümleri sayıyor | (a) Ortama ayrı v2 sayaçları eklendi (`environment_resets`, `episodes_started/completed`, `jobs_generated/started/completed`, `agent_decisions`, `automatic_dispatches`); v1 sayaçları geriye uyumluluk için aynı anlamıyla korundu. `train.py` bunları ve `gradient_updates` değerini `run.json`'a yazar. (b) Mevcut 30 koşu için tamamlanmış değerler Monitor kayıtları ve deterministik eğitim akışlarından yeniden hesaplandı. Tablo `tab:cost` artık betikten üretiliyor. | `src/dispatch/env.py`, `scripts/train.py`, `scripts/v2/recount_training.py` → `analysis/v2/table_training_counters.csv`, `table_training_cost_v2.{csv,tex}` | `tests/test_counters.py` (2 test). Özdeşlik *sayılan = tamamlanan + 1 + [yarım bölüm]* 30 koşunun hepsinde sağlanıyor. Akış sırası küçük bir DQN/PPO denemesiyle doğrulandı (0. akış iki kez çekiliyor). | Hayır |
| A3 | Gecikme ölçümü uçtan uca değil | Bileşen bazlı ölçüm betiği: özellik çıkarımı, normalizasyon, çıplak ağ ileri geçişi, SB3 `predict`, kural seçimi, iş seçimi, uçtan uca; 6 kuyruk sınıfı × 200 durum × 30 çağrı; ısınma; tek iş parçacığı; ortam bilgisi `latency_meta.json`'da. Makaledeki "300–470 µs vs < 1 µs" cümlesi kaldırıldı, yerine ölçülen değerler ve Şekil `fig:lat`. | `scripts/v2/latency_benchmark.py` → `analysis/v2/latency_summary.csv`, `latency_meta.json`, `figures/v2/fig_latency_vs_queue.{pdf,png}` | Ayrı isim uzayında (8) akışlar; simülatör ilerlemesi ölçüme dahil değil | Hayır |
| A4 | RQ3'te normalizasyon karıştırıcısı yazılmamış | RQ3 paragrafı "üç şey değişir" olarak düzeltildi; P1 kontrolünün yalnızca seçim bileşenini test ettiği belirtildi. Kontrollü deney (ortak normalizasyon + ortak doğrulama) P1 kapsamında. | `paper/main.tex` | — | P1'de yeni koşular |
| A5 | Senaryo sırası tutarsız | `analyze.py` içinde tek `MAIN_ORDER`; bütün şekiller tablolarla aynı sırada. | `scripts/analyze.py`, `figures/*` | Yeniden üretilen bütün analiz CSV'leri eski dosyalarla sayısal olarak birebir aynı (yalnızca `table_per_seed_mean_wait.csv` sütun sırası değişti) | Hayır |
| A6 | Şekil 5'te `ns=2` | Başlık "trained and validated on {regime} workload" | `scripts/analyze.py` | Görsel kontrol | Hayır |
| A7 | Küçük yazılar | Taban yazı 8 → 9,5 pt; lejant/eksen 6,5–7 → 8–8,5 pt. Kural payı şekline çubuk başına karar sayıları eklendi, eksen etiketleri döndürüldü. | `scripts/analyze.py`, `figures/*` | Görsel kontrol | Hayır |
| A8 | PPO/DQN mimari ayrıntısı eksik | Tablo `tab:algo`: DQN ReLU (SB3 varsayılanı); PPO ayrı politika/değer ağları, Tanh | `paper/main.tex` | `scripts/train.py::build_model` ile karşılaştırıldı | Hayır |
| A9 | Karar içermeyen akışlar | Makalede bir cümle: eğitimde atlanırdı, ana koşularda hiç oluşmadı (`skipped_streams = 0`) | `paper/main.tex` | 20 `run.json` | Hayır |

**Testler:** `env/venv/Scripts/python.exe -m pytest tests -q` → 42 passed (40 mevcut + 2 yeni).
**Makale:** derlendi (Tectonic), 21 sayfa; tanımsız referans/atıf yok, taşan satır yok.
**Sunum:** güncellenen şekillerle `presentation/sunum.html` yeniden üretildi.

## Açık kalan (P1 kapsamı, protokol onayı bekliyor)
- Ortak normalizasyon + ortak doğrulama ile kontrollü Normal/Mixed; tüm ara checkpoint'lerin saklanması
- 10 tohum; γ ∈ {0.9, 0.99, 0.999, 1} (γ = 1 için ayrı hiperparametre ayarı)
- Ek baseline'lar (aynı eylem uzayında basit adaptif heuristik, contextual bandit; genişletilmiş kurallar ayrı)
- Oracle-Switching (küçük örneklerde kesin, büyüklerde rollout tabanlı yaklaşık; ayrı raporlanacak)
- İşlem süresi belirsizliği (teslim tarihi sızıntısı riski: denetim C1)
