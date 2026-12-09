# Phase 0 — Bağımsız Denetim Raporu (revision v2)

Tarih: 2026-12-09 · Denetlenen sürüm: git `921dbb6` (makale `paper/main.tex`, kod `src/`, `scripts/`, ham sonuçlar `results/`)

Kurallar: Her bulgu kaynak kod veya ham veri üzerinden doğrulandı. "Doğrulandı" yazmayan hiçbir madde kesin hata olarak sunulmamıştır.
Mevcut deneyler, sonuç dosyaları ve protokoller **değiştirilmedi**.

Önem dereceleri: **H** = bir sonucu veya raporlanan sayıyı etkiler · **R** = raporlama/anlatım hatası, sonucu değiştirmez · **M** = metodolojik sınırlılık (hata değil).

---

## A. Doğrulanmış bulgular

### A1. Eğitim hedefi ile birincil değerlendirme metriği farklı — **M** (pratik etkisi ölçüldü: ihmal edilebilir)
- **Nerede:** `src/dispatch/env.py` `DispatchEnv.step` (ödül = −ΔW/C); `src/dispatch/metrics.py` (`mean_wait` = W/N, akış başına); `scripts/analyze.py` (akışlar üzerinden ortalama).
- **Açıklama:** İndirimsiz getiri E[W − W_pre] hedefler; birincil metrik ise akış başına W/N'nin akışlar üzerinden ortalamasıdır. N (iş sayısı) Poisson olduğu için E[W] ve E[W/N] genel olarak aynı politikayı ödüllendirmez: büyük N'li akışlar E[W]'de daha ağır basar.
- **Nasıl doğrulandı:** `results/raw/test_*.csv` üzerinden 40 öğrenilmiş-konfigürasyon × senaryo hücresinde SPT'ye göre göreli fark üç şekilde hesaplandı: (i) bölüm ortalamalı W/N, (ii) iş ağırlıklı ΣW/ΣN, (iii) toplam W. En büyük fark 0,007 yüzde puan; **hiçbir hücrede işaret değişmiyor**. Akış başına N'nin değişim katsayısı senaryolara göre 0,05–0,08.
- **Etkilenen deneyler:** Hiçbir sonuç değişmiyor; makalede bu ayrım yalnızca tek cümleyle geçiyor ("Within one job stream the number of jobs is fixed…"), akışlar arası ağırlıklandırma tartışılmıyor.
- **Önerilen düzeltme:** Makalede iki hedefin farkını açıkça yazmak; üç metriği de raporlamak (ek tablo). Kod düzeltmesi gerekmiyor. **Yeniden koşum gerekmez.**
- **Not (öneri değerlendirmesi):** "Bölüm başına N ile normalize edilmiş ödül" önerisi **ayrıcalıklı bilgi** kullanır: varış penceresi sürerken N bilinmez (`raw_features` yalnızca geçmiş varışları görür). Bu ödül ancak eğitimde kullanılan ve politikanın gözlemlemediği bir sabit olarak tanımlanabilir; bu durumda bile hedef E[W/N] olur ve bu fark, yukarıdaki ölçüme göre pratikte yok. Ayrı bir deney olarak **düşük öncelikli** öneriyorum.

### A2. Eğitim sayaçları "tamamlanan" değil "başlatılan" bölüm ve işleri sayıyor — **R**
- **Nerede:** `DispatchEnv.reset` (`total_episodes += 1`, `total_jobs += js.n` reset anında); `scripts/train.py` önce `env.reset(seed=…)` çağırıyor, ardından SB3 `learn()` ortamı yeniden sıfırlıyor.
- **Nasıl doğrulandı:** `main_dqn_normal_s0`: `run.json` episodes = 2188; `monitor.monitor.csv` içinde tamamlanmış bölüm satırı = 2186. Fark: eğitim öncesi el ile yapılan reset (oynanmayan bölüm) + eğitim bittiğinde yarıda kalan son bölüm.
- **Etkilenen:** Makale "≈2 200 episodes and 0.53M jobs" ve Tablo `tab:cost` (episodes/jobs). Sapma ≈ %0,1; karar adımı bütçeleri doğru.
- **Düzeltme:** Ayrı sayaçlar (`episodes_started/completed`, `jobs_generated/started/completed`, `agent_decisions`, `automatic_dispatches`, `environment_resets`, gradient güncellemeleri). Mevcut koşular için tamamlanmış değerler `monitor.monitor.csv`'den yeniden hesaplanabilir; **yeniden koşum gerekmez.** Regression test: sayaç tutarlılığı.

### A3. Çıkarım gecikmesi karşılaştırması uçtan uca değil — **R**
- **Nerede:** `src/dispatch/evaluate.py` (`policy.act` süresi ölçülüyor), `src/dispatch/policies.py`.
- **Açıklama:** Sabit kural için ölçülen süre yalnızca bir tamsayı döndürmektir; öğrenilmiş politika için `raw_features` (içinde üç kez `select`, kuyruk uzunluğunda O(n)), normalizasyon ve SB3 `predict` ölçülüyor. **Gerçek iş seçimi (`select`) hiçbir yöntemde ölçülmüyor** (`sim.step` içinde). Ayrıca `table_inference_us.csv` akış başına ortalamaların ortalamasıdır, karar başına dağılım değildir.
- **Etkilenen:** Makale "300–470 µs per decision, against below 1 µs for a fixed rule" cümlesi.
- **Düzeltme:** Bileşenlere ayrılmış ölçüm (özellik çıkarımı, normalizasyon, ağ çıkarımı, kural seçimi, iş seçimi, uçtan uca), kuyruk uzunluğu sınıflarına göre, ısınma turu ile; ortalama, medyan, std, p95, p99. Yalnızca yeni bir ölçüm betiği; **eğitim yeniden koşumu gerekmez.**

### A4. RQ3 karşılaştırmasında normalizasyon da rejime göre değişiyor, makale bunu karıştırıcı olarak saymıyor — **R / M**
- **Nerede:** `scripts/train.py` `norm_path = configs/normalizer_{regime}.json`; makale RQ3 paragrafı "Two things change between the regimes: the training distribution and … model selection".
- **Açıklama:** Rejimler arasında **üç** şey değişir: eğitim dağılımı, doğrulama kümesi ve gözlem normalizasyonu. Makale normalizasyon bölümünde rejim başına ayrı istatistik kullanıldığını yazıyor, ama RQ3 yorumunda bunu saymıyor.
- **Düzeltme:** Metin düzeltmesi (hemen) + ortak normalizasyon ve ortak doğrulama kümesiyle kontrollü Normal/Mixed deneyi (P1, yeni koşum gerekir).

### A5. Şekil ve tablolarda senaryo sırası tutarsız — **R**
- Tablo 1 ve 2: A, **L-lo, L-hi**, …; Şekil 1, 2, 7 (`analyze.py`): A, **L-hi, L-lo**, …
- Düzeltme: tek bir sıra (A, L-lo, L-hi, B-in, B-out, C-in, C-tail, C-bimodal, D-in, D-out) bütün çıktılarda.

### A6. Şekil 5 (eğitim eğrileri) başlığında iç teknik etiket — **R**
- `scripts/analyze.py:295` başlık: `"trained on {reg}; validated on {reg} (ns=2)"`. `ns=2` kodun isim-uzayı numarasıdır, okuyucuya anlamsız. Düzeltme: "(validation streams)".

### A7. Şekil yazı boyutları küçük — **R**
- `analyze.py` taban font 8 pt, lejant/eksen etiketleri 6,5–7 pt; makalede tam genişlikte ölçeklendiğinde basılı boyut ≈ 5–6 pt. Düzeltme: taban 9–10 pt, şekiller vektör PDF olarak kalır.

### A8. PPO mimari ayrıntıları makalede eksik — **R**
- `build_model`: PPO için ayrı politika ve değer ağları (`pi=[64,64]`, `vf=[64,64]`) ve **Tanh** aktivasyonu; DQN için SB3 varsayılanı ReLU. Tablo 7 (`tab:algo`) bunları belirtmiyor. Düzeltme: tabloya eklemek.

### A9. Eğitimde karar içermeyen akışlar atlanıyor, değerlendirmede atlanmıyor — **M (etki yok)**
- `DispatchEnv.reset`: hiç karar anı olmayan akış atlanıp `skipped_streams` sayılıyor. Bütün 20 ana koşuda `skipped_streams = 0`; değerlendirmede bu akışlar normal şekilde ölçülürdü. Sonuçları etkilemiyor; protokolde ve makalede bir cümleyle belirtilmeli.

---

## B. Doğrulanan ve **hata olmadığı** görülen noktalar
- **Ödül özdeşliği** G = −(W − W_pre)/C: 37 simülatör testi + 3 istatistik testi geçiyor (`pytest tests -q`, 40 passed, 2026-12-09).
- **Terminal geçişler:** `step` tüm işler bitince `terminated=True` döndürüyor; `truncated` yalnızca 10⁶ karar sınırında (hiç tetiklenmedi). γ = 1 ile SB3 DQN (hedefte `(1 − done)`) ve PPO (GAE, `dones`) terminal durumu doğru işler; sonsuz-ufuk sorunu yok çünkü her bölüm sonludur.
- **B-out kuyruk bulgusu:** SPT'nin akış-içi 95. yüzdeliği 100 akışın 100'ünde EDD'den, 98'inde FIFO'dan yüksek (`results/raw/test_*.csv`). Makaledeki ifade doğru.
- **Akış ayrımı:** Eğitim/doğrulama/test/pilot/normalizasyon akışları `SeedSequence([BASE, ns, scen_id, idx])` ile üretiliyor; isim uzayları farklı olduğundan kesişmez.
- **Gözlemde gelecek bilgisi yok:** `raw_features` yalnızca `next_arr` öncesi (gelmiş) işleri ve kuyruğu kullanıyor.

## C. Gelecek deneyler için tespit edilen riskler (henüz hata değil)
- **C1 — Teslim tarihi sızıntısı:** d_i = a_i + k_i·p_i **gerçek** p_i ile üretiliyor. İşlem süresi belirsizliği deneyinde gözlemdeki slack ve EDD kuralı, gerçek p_i'yi dolaylı olarak sızdırır. Belirsizlik deneyinde teslim tarihleri tahmin edilen süreden üretilmeli veya k_i·p_i yerine p'den bağımsız bir tolerans kullanılmalı.
- **C2 — Eşdeğerlik marjı:** Eski test sonuçları görüldükten sonra seçilen bir marj eski veriye uygulanamaz. Eşdeğerlik testleri yalnızca **yeni** test isim uzayında, marj protokolde önceden dondurularak yapılmalı.

## D. Revizyon listesindeki bazı önerilerin değerlendirmesi
| Öneri | Değerlendirme |
|---|---|
| N ile normalize ödül | Ayrıcalıklı bilgi (A1). Pratik fark ölçülemeyecek kadar küçük → düşük öncelik. |
| Exact Oracle-Switching | 130+ karar içeren akışlarda 3^130 dal; kesin çözüm yalnızca küçük örneklerde (≈ ≤ 12 karar) mümkün. Büyük örneklerde rollout/beam yaklaşık oracle. Oracle gelecek varışları gördüğü için **online politikalarla adil karşılaştırma değildir**; "potansiyel" ölçüsüdür. |
| WSPT | İş ağırlığı tanımlı değil; ağırlıklar eşitken WSPT ≡ SPT. Ancak ağırlıklı hedef tanımlanırsa anlamlı. |
| γ_k = exp(−β·Δt_k) | SB3 sabit γ kullanır; zamana bağlı indirim için algoritma değişikliği gerekir. Bu da indirimsiz hedefe eşit değildir. P2'de isteğe bağlı. |
| ≥ 10 tohum | Mevcut tohum varyansından (pilot) güç analizi yapılıp sayı buna göre seçilmeli. |
| Başlık değişikliği | Yeni deney sonuçları görülmeden seçilmemeli. |
