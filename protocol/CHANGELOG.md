# Protokol Değişiklik Kaydı

Kayıtlar, protokol v1.0 olarak dondurulduktan sonraki değişiklikleri içerir. Dondurma öncesi pilot kararları PROTOCOL.md §13'tedir.

- 2026-12-07 (dondurma öncesi): γ ızgarasına 0.9 eklendi; PPO ent_coef ızgaraya alındı (pilot kanıtı §13).
- 2026-12-07 (altyapı): `scripts/queue.py` stdlib `queue` modülünü gölgelediği için ilk HP arama denemesinin 48 koşusu import hatasıyla başarısız oldu (`results/runs/hp*_s10?` durum=failed; loglar `logs/failed_attempt0/`). Dosya `run_queue.py` olarak yeniden adlandırıldı; koşular `_a1` ekiyle yeniden yapıldı. Bilimsel içerik değişmedi.
- 2026-12-07 (dondurma sonrası, yalnız değerlendirme/analiz kodu): `scripts/eval_test.py`'ye test akışlarına dokunmayan duman modu (`DISPATCH_SMOKE`, ns=4) ve çıktı yolu geçersiz kılmaları; `scripts/analyze.py`'ye yol geçersiz kılmaları, `fig_rel_vs_spt` grafiği ve lejant düzeltmesi eklendi. Simülatör, ortam, iş yükü, özellikler, ödül, eğitim betiği ve yapılandırmalar değişmedi (dosya değişim zamanları dondurma 12:43 öncesi). Bu yüzden kod özeti e88688b530eea7cf → 7480d1921f0bf8c6; 6 ana koşu (sonradan başlayanlar) ve tüm test değerlendirmeleri ikinci özeti taşır. Bilimsel içerik etkilenmedi.
- 2026-12-07 (analiz): Mixed−Normal grafiği göreli (%) ölçeğe çevrildi; `scripts/key_numbers.py` eklendi. Yalnız analiz/raporlama.

## Revizyon (2026-12-07 akşam, değerlendirme sonrası)
- **Düzeltme (kayıt doğruluğu):** Yukarıdaki "altyapı" maddesi yanlıştı. İlk HP denemesinin 48 koşusu, `train.py` içinde run dizini oluşturulmadan önce import aşamasında düştü. Bu yüzden `results/runs/` altında `failed` durumlu dizin YOK ve yeniden yapılan koşular `_a1` eki ALMADI; `hp*` dizinlerinin hepsi ikinci denemedir (48/48 `completed`). Başarısız denemenin tek kaydı `logs/failed_attempt0/` altındaki 49 log dosyasıdır (48 koşu + kuyruk logu).
- **Kod sürümü notu:** HP koşularının 14'ü (12:26:06–07'de başlayan) `e4ee61b3dbf7d563`, 34'ü `e88688b530eea7cf` taşıyor. Dosya değişim zamanlarına göre arada yalnız `scripts/eval_test.py` (12:28:29) değişti; `src/`, `train.py` ve `configs/` daha önce yazılmıştı. Bu yalnızca dosya zamanlarına dayanan bir çıkarımdır, içerik farkı geri getirilemez.
- **Eklenenler (sonradan tasarlanmış; `protocol/POSTHOC_v1.1.md`, koşmadan önce yazıldı):** `scripts/audit_reproduce.py` (Tablo 2–3 bağımsız yeniden hesap), `scripts/posthoc_common_val.py` (ortak doğrulama), `scripts/posthoc_diagnostics.py` (W_pre payı, EDD uyumu), `scripts/posthoc_analysis.py`, `run_queue.py ctrlg1` (γ=1 kontrolü, 10 koşu). 8 yeni getiri-özdeşliği testi (`tests/test_sim.py`). v1.0 ham sonuçları ve tabloları değişmedi.
- **Kaynakça:** `li2020online` cilt 21 ve yayıncı (PTI) düzeltildi; `literature/citation_audit_v2.md`.
- 2026-12-07 19:00 civarı: P1 (40 model × 202 doğrulama akışı) ve P2 (10 eğitim koşusu, hepsi `completed`; 20 test değerlendirmesi) tamamlandı. Başarısız koşu yok. Sonuçlar `analysis/posthoc/`.

## 2026-12-09 — revision v2, Phase 0–1 (P0 corrections; no re-training, no test re-evaluation)
- Audit: `revision_v2/AUDIT_REPORT.md`; corrections: `revision_v2/CORRECTIONS_REPORT.md`.
- `src/dispatch/env.py`: added v2 counters (started/completed episodes and jobs, agent decisions,
  automatic dispatches, resets). v1 counters unchanged. No effect on rewards, observations or RNG.
- `scripts/train.py`: writes `counters_v2` and `gradient_updates` to run.json (future runs only).
- `scripts/analyze.py`: single scenario order, larger fonts, no `ns=2` label, decision counts in the
  rule-share figure. Regenerated analysis tables are numerically identical to v1.
- New: `scripts/v2/{recount_training,objective_metrics,latency_benchmark}.py`, `tests/test_counters.py`.

## 2026-12-09 — revision v2, Phases 2–4 (protocol, pilot, main runs)
- Protocol v2 frozen (`revision_v2/EXPERIMENTAL_PROTOCOL_V2.md`, commit 4ffcf9a); Amendment 1 (exact DP
  headroom + SRPT bound) committed in 1d713b2 before any v2 test evaluation.
- Simulator: `clone()`, `step_job()`; processing-time estimates `p_obs` (rules/features) vs true `p`
  (service). Exact-information behaviour unchanged (bit-for-bit regression test against v1 results).
- Workload: optional `p_noise` (log-normal, mean-unbiased); due dates from the estimate (no leak).
- New: `src/dispatch/{baselines_v2,scenarios_v2}.py`, `configs/v2/*`, `scripts/v2/{fit_common_normalizer,
  tune_baselines,run_queue_v2,select_gamma_lr,eval_v2,headroom_v2,analyze_v2,make_manifest}.py`,
  `tests/test_v2_{uncertainty,baselines}.py`.
- `scripts/train.py`: `--v2`, `--normalizer`, `--val`, `--keep-ckpts`, regime `noisy` (v1 defaults unchanged).
- Presentation: four introductory RL slides.
