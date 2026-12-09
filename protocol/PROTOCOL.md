# Araştırma Protokolü — RL ile Uyarlanabilir Kural Seçimi (v0.1, taslak)

Durum: **Aşama 1 taslağı (2026-12-07).** Pilot sonrası (Aşama 4) `v1.0` olarak dondurulacak.
Donmadan sonraki her değişiklik `protocol/CHANGELOG.md` dosyasına tarih ve gerekçeyle yazılır.
`[PİLOT]` ile işaretli değerler pilotta belirlenecek, ana deneylerden önce sabitlenecektir.

---

## 0. Araştırma soruları ve hipotezler

| Kod | Soru | Sınama |
|---|---|---|
| RQ1 | Öğrenilen kural seçimi, sabit FIFO/SPT/EDD'ye göre ortalama beklemeyi azaltır mı? | A-Normal testinde öğrenen − SPT farkı, eşleştirilmiş hiyerarşik bootstrap GA |
| RQ2 | Normal trafikte öğrenilen politika yük/işlem süresi değişince başarısını korur mu? | Her senaryoda (Yöntem − SPT) ve (Yöntem − en iyi sabit kural) farkının A'ya göre değişimi |
| RQ3 | Karma eğitim, görülmemiş koşullarda Normal eğitimden iyi mi? | Aynı algoritmada Mixed − Normal farkı; özellikle iki eğitim için de görülmemiş (OOD-both) senaryolarda |

**Önsel beklenti (açıkça kaydediliyor):** İşlem süreleri biliniyor ve hedef yalnız bekleme süresi
olduğunda, kesintisiz SPT tek sunuculu sistemlerde ortalama bekleme için çok güçlü bir kuraldır
(statik durumda optimal; M/G/1'de boyut-bilgili kesintisiz politikalar arasında güçlü).
Bu nedenle RQ1'in olumsuz çıkması (öğrenen ≈ SPT, en iyi ihtimalle küçük fark) makul bir sonuçtur.
Çalışma bu durumda "RL, SPT'yi yeniden keşfedebiliyor mu ve kayma altında bundan sapıyor mu?"
sorusunu ölçmüş olur. Bu sonuç gizlenmeyecektir.

## 1. Sistem ve simülatör

- Tek sunucu, tek FIFO-depolu bekleme kümesi (sıra kural tarafından belirlenir), kesintisiz işlem.
- Reddetme, düşürme, bekletme eylemi yok; teslim tarihi geçen iş de tamamlanır.
- Gelişler [0, T_arr) penceresinde; sonra durur; bölüm **tüm işler tamamlanınca** biter
  (`terminated=True`). `truncated=True` yalnız teknik karar sınırı (`max_decisions`, varsayılan 10^6)
  aşılırsa kullanılır; böyle bölümler tamamlanmış sayılmaz ve ayrı raporlanır.
- İş alanları: `job_id, arrival_time, processing_time, due_date, start_time, completion_time`.
  `job_id` geliş sırasına göre 0'dan verilir.

### 1.1 Eşzamanlı olay sırası (sabit, her çalıştırmada aynı)
Aynı t anında: (1) t'de biten iş tamamlanır ve sunucu boşalır; (2) `arrival_time == t` olan tüm
işler `job_id` sırasıyla kuyruğa eklenir; (3) ancak bunlardan **sonra** sunucu boş ve kuyruk dolu
ise karar verilir. Bir iş geliş anında başlatılabilir (start ≥ arrival), daha önce asla.

### 1.2 Karar anı ve önemsiz kararlar (protokol kararı D1)
Karar anı: sunucu boş ve kuyrukta ≥1 iş. **Kuyrukta tam 1 iş varsa** üç kural da zorunlu olarak
aynı işi seçer; eylemin yörüngeye hiçbir etkisi yoktur. Bu durumda iş otomatik başlatılır ve ajandan
karar istenmez (eğitim bütçesini etkisiz adımlara harcamamak için). Kuyrukta ≥2 iş varsa —kurallar
aynı işi seçse bile— ajana sorulur; kurallar yapay olarak farklılaştırılmaz.
Bu karar tüm yöntemler için aynıdır; sabit kuralların davranışını değiştirmez.

### 1.3 Step işleyişi
`step(a)`: (1) kural `a` kuyruktan işi seçer; (2) iş t'de başlar, t+p'de biter; (3) simülasyon
olay olay ilerler: tamamlanma, gelişler, boşta bekleme, otomatik (önemsiz) başlatmalar;
(4) bir sonraki önemsiz-olmayan karar anında veya bölüm sonunda durur.
Bir karar aralığı değişken uzunluktadır ve birden fazla iş içerebilir.

## 2. Eylem uzayı
`Discrete(3)`: 0=FIFO (min arrival_time), 1=SPT (min processing_time), 2=EDD (min due_date).
Eşitlik: birincil anahtar → `arrival_time` → `job_id`.

## 3. Gözlem uzayı (20 özellik, sabit boyut; DQN ve PPO için aynı)

t karar anı, Q kuyruktaki (başlamamış) işler. `w_i = t − a_i`, `s_i = d_i − t − p_i`.

| # | Ad | Tanım |
|---|---|---|
| 0 | q_len | \|Q\| |
| 1 | q_work | Σ p_i |
| 2 | wait_mean | ortalama w_i |
| 3 | wait_max | max w_i |
| 4 | p_mean | ortalama p_i |
| 5 | p_min | min p_i |
| 6 | p_max | max p_i |
| 7 | slack_mean | ortalama s_i |
| 8 | slack_min | min s_i |
| 9 | frac_overdue | \|{i: d_i < t}\| / \|Q\| |
| 10 | arr_rate | (t−W, t] aralığındaki geliş sayısı / max(min(t, W), 1); W=10 |
| 11–13 | fifo_p, fifo_w, fifo_s | FIFO adayının p, w, s değeri |
| 14–16 | spt_p, spt_w, spt_s | SPT adayının p, w, s değeri |
| 17–19 | edd_p, edd_w, edd_s | EDD adayının p, w, s değeri |

Gözlemde **yok**: gelecek gelişler, rejim/senaryo etiketi, bölüm ilerleme oranı/pencere sonu,
test bölümünün istatistikleri. Sabit boyutlu özet tam durumu (tüm kuyruk bileşimi, geliş sürecinin
gizli rejimi) temsil etmez; süreç bu gözlem altında genel olarak **kısmen gözlenebilir**dir, Markov
özelliği iddia edilmez.

**Normalizasyon:** önce işaretli log dönüşümü `g(x)=sign(x)·log1p(|x|)` (frac_overdue hariç),
sonra standartlaştırma `(g(x)−μ)/σ`. μ, σ her eğitim rejimi için **yalnız o rejimin eğitim
akışlarından** RandomRule ile toplanan 50 bölümden hesaplanır, JSON'a yazılır ve dondurulur
(σ<1e-6 ise σ=1). Değerlendirmede aynı dosya kullanılır; testten ölçek öğrenilmez. Eğitim aralığı
dışı değerler log dönüşümüyle sıkıştırılır ve [−10, 10]'a kırpılır; kırpılan özellik oranı her
test senaryosu için raporlanır.

## 4. Ödül, hedef ve iskonto

`r_k = −(1/C) ∫_{τ_k}^{τ_{k+1}} Q_wait(t) dt`, τ_k: k'nci karar anı, τ_{K+1}: bölüm sonu.
Q_wait: başlamamış iş sayısı (çalışan iş hariç). İntegral olaylar arası parçalı sabit fonksiyon
üzerinden tam hesaplanır. İlk karardan önce biriken integral (eylemden bağımsız) `info` içinde
`pre_decision_wait` olarak tutulur.
**Doğrulanacak özdeşlik:** `pre_decision_wait − C·Σ_k r_k = Σ_i (start_i − arrival_i)`.
C = 5 (pilot: normal rejimde ortalama karar başı ödül ≈ −0.7, bölüm getirisi ≈ −96), eğitimden önce sabitlenir ve tüm
rejimlerde aynıdır.

**Hedef:** bölüm başına toplam bekleme (iskontosuz). **İskonto:** öğrenicide karar başına sabit γ
kullanılır (SMDP'de zamana bağlı γ^Δt de iskontosuz hedeften saptığı için tercih edilmez).
γ<1, iskontosuz hedefin **varyans azaltıcı yaklaşığıdır**; araştırma hedefi değişmez çünkü
model/kontrol noktası/hiperparametre seçimi her zaman doğrulamada ölçülen iskontosuz ortalama
beklemeyle yapılır. γ ∈ {0.9, 0.99, 0.999} HP aramasında doğrulamayla seçilir (pilot, γ=0.99'un PPO'da zayıf öğrendiğini gösterdi; 0.9 eklendi); bu yaklaşıklık makalede
sınırlama olarak belirtilir.

**Rejim ağırlığı:** Karma eğitimde burst bölümleri daha çok iş/karar içerir, dolayısıyla karar adımı
bütçesinde daha büyük pay alır. Hem bölüm oranı hem gerçekleşen karar-adımı oranı raporlanır.

## 5. İş yükü üreticisi

Zaman birimi soyuttur; E[p]=1 normalleştirmesi. T_arr = 300 `[PİLOT: iş/karar sayısı kontrolü]`.

- **Gelişler:** parça-parça sabit oranlı Poisson; her segmentte üstel aralıklar (belleksizlik
  nedeniyle segment sınırında yeniden başlatma tam doğrudur).
- **Normal:** λ=0.8 → ρ=0.8; p ~ LogNormal(ortalama 1, CV 1).
  LogNormal(m, c): σ² = ln(1+c²), μ = ln m − σ²/2.
- **Teslim:** d = a + k·p, k ~ U[2, 6] `[PİLOT: FIFO kaçırma oranı ~%20–50 aralığında olmalı]`.
- **Burst:** [s, s+D) aralığında λ_b = m·λ (geçici ρ = 0.8·m > 1 olabilir; kararlı rejim değildir);
  s ~ U[0.2·T_arr, 0.6·T_arr].
- **ProcessingShift:** ortalama 1 ve λ sabit → ρ=0.8 korunur; yalnız şekil/değişkenlik değişir.
- **Bimodal:** olasılık 0.9 ile Gamma(şekil 4, ort. 0.5), 0.1 ile Gamma(şekil 4, ort. 5.5); ort. 1.

### 5.1 Eğitim rejimleri
- **Normal:** yalnız Normal.
- **Mixed:** her bölümde eşit olasılıkla {Normal; Burst m~U[1.5,2.5], D~U[15,30];
  LN CV~U[0.5,2.0]}.

### 5.2 Test ailesi (etiket: ID=dağılım içi, OOD=görülmemiş dağılım; Normal-eğitim / Mixed-eğitim)

| Kod | Tanım | Normal-eğ. | Mixed-eğ. |
|---|---|---|---|
| A | Normal, yeni tohumlar | ID | ID (bileşen) |
| L-hi | ρ=0.95 sabit (λ=0.95) | OOD | OOD |
| L-lo | ρ=0.65 | OOD | OOD |
| B-in | Burst m~U[1.5,2.5], D~U[15,30] | OOD | ID |
| B-out | Burst m=3.5, D=60 | OOD | OOD (aralık dışı) |
| C-in | LN CV~U[0.5,2.0] | OOD | ID |
| C-tail | LN CV=3.0 | OOD | OOD (aralık dışı) |
| C-bimodal | Bimodal (ort. 1) | OOD | OOD (yeni şekil) |
| D-in | B-in + C-in birlikte | OOD | OOD (yeni kombinasyon) |
| D-out | B-out + C-tail | OOD | OOD |

Şiddet taramaları (her nokta 50 akış): burst m ∈ {1, 1.5, 2, 2.5, 3, 3.5, 4} (D=40, s=120);
CV ∈ {0.25, 0.5, 1, 1.5, 2, 3, 4}; ρ ∈ {0.6, 0.7, 0.8, 0.9, 0.95}.
"Yeni tohum, aynı dağılım" (genelleme-örnekleme) ile "yeni dağılım" (genelleme-kayma) tabloda
ayrı etiketlenir ve ayrı yorumlanır.

## 6. Akış ayrımı ve tohumlar
Her akış `SeedSequence([20261207, ns, scen_id, idx])` ile üretilir: ns=1 eğitim (idx = koşu
tohumu·10^6 + bölüm sayacı), ns=2 doğrulama, ns=3 test. Eğitim/doğrulama/test akışları bu yolla
ayrıktır. Doğrulama: Normal (100 akış) ve Mixed-val (her aileden 34 akış, eğitim aralığı içi).
Test akışları (senaryo başına 100) tüm yöntemlerde **aynıdır**. RandomRule'un eylem RNG'si ayrı
(`SeedSequence([20261207, 9, tohum])`) olup iş yükü RNG'sinden bağımsızdır.
Test akışları model, hiperparametre, özellik, ödül veya C seçiminde **kullanılmaz**.

## 7. Yöntemler
- Sabit: FIFO, SPT, EDD, RandomRule (her kararda 1/3 olasılıkla kural).
- Öğrenen: DQN-Normal, DQN-Mixed, PPO-Normal, PPO-Mixed (Stable-Baselines3, MLP).
- Tanısal: **Oracle-BestFixed** = her test akışında sonradan en iyi çıkan FIFO/SPT/EDD.
  Geleceği bilen, uygulanamaz bir referanstır; küresel optimum değildir; eğitim/seçimde kullanılmaz.

## 8. Eğitim protokolü
- Bütçe: tüm öğrenen yapılandırmalarda aynı toplam karar adımı `[PİLOT]`. İşlenen iş sayısı,
  bölüm sayısı ve duvar-saati süresi de kaydedilir.
- Hiperparametre arama: algoritma başına önceden tanımlı küçük ızgara `[PİLOT, ≤8 yapılandırma]`,
  her iki rejimde kısa bütçeyle, yalnız doğrulama akışlarında (iskontosuz ortalama bekleme,
  rejimlerin doğrulama ortalaması). DQN ve PPO aynı sayıda aday ve aynı arama bütçesi alır.
- Kontrol noktası kuralı (önceden): her `eval_freq` adımda kendi rejiminin doğrulama setinde
  deterministik değerlendirme; en düşük ortalama beklemeli nokta seçilir. Son nokta duyarlılık
  analizi olarak ayrıca raporlanır.
- Test politikası: öğrenme kapalı; DQN ε=0 (argmax Q), PPO deterministik (argmax π).
- Tohumlar: yapılandırma başına 5 eğitim tohumu (0–4) → 20 ana koşu.

## 9. Ölçümler
Tüm işler üzerinden: `wait_i = start_i − a_i`, `flow_i = C_i − a_i`, `tard_i = max(0, C_i − d_i)`,
`miss_i = 1[C_i > d_i]`. Birincil: bölüm başına ortalama bekleme. İkincil: bölüm içi %95 bekleme
(akışlar üzerinden ortalanır), ortalama flow, kaçırma oranı, ortalama tardiness, karar başına
çıkarım süresi, eğitim süresi. Throughput/kullanım oranı tüm işler tamamlandığı için ayırt edici
değildir; yalnız tutarlılık kontrolü olarak raporlanır.

## 10. İstatistik
- Örnekleme birimleri: test akışı j (eşleştirilmiş, tüm yöntemlerde ortak) ve eğitim tohumu s.
- Öğrenen yöntem değeri: `θ = ort_s ort_j W_{s,j}`. GA: **iki aşamalı hiyerarşik bootstrap**
  (B=10 000): tohumları yerine koyarak, akışları yerine koyarak ayrı ayrı yeniden örnekle; aynı akış
  indeksleri karşılaştırılan tüm yöntemlere uygulanır (eşleştirme korunur).
- Farklar: `Δ = ort_s ort_j (W^{M}_{s,j} − W^{SPT}_{j})`; Mixed−Normal için iki yapılandırmanın
  tohumları bağımsız yeniden örneklenir, akışlar ortak.
- Sabit kurallar için yalnız akış düzeyinde bootstrap. Yüzde 95 percentile GA.
- Çoklu karşılaştırma: ana karşılaştırmalar önceden listelenir; GA'lar düzeltmesiz verilir ve
  Holm-düzeltmeli eşleştirilmiş permütasyon p-değerleri ek olarak sunulur.
- Performans kaybı: `kayıp(M, senaryo) = W_M / W_SPT − 1` ve A senaryosuna göre değişimi.

## 11. Doğrulama testleri (öğrenmeden önce, `tests/`)
Elle hesaplanmış küçük listelerde kural seçimi, start/completion, tek iş/sunucu, gelişten önce
başlatmama, çalışma sırasında geliş ekleme, eşzamanlı olaylar, ölçümler, her işin tam bir kez
tamamlanması, kuyruk integrali = toplam bekleme, tohum tekrarlanabilirliği, Gymnasium `check_env`.

## 12. Kayıt
Her koşu `results/runs/<run_id>/run.json`: run_id, kod sürümü (kaynak dosyaların SHA-256 özeti),
paket sürümleri, algoritma, hiperparametreler, rejim, tohum, iş yükü parametreleri, adım sayısı,
süre, model dosyası, durum (`running/completed/failed`). Ham değerlendirme sonuçları
`results/raw/` altında koşu başına ayrı dosya; üzerine yazılmaz (var ise hata).

## 13. Pilot sonrası sabitlenen değerler (Aşama 3–4, 2026-12-07)

| Öğe | Değer | Kanıt |
|---|---|---|
| T_arr | 300 → ≈241 iş, ≈146 ajan kararı / normal bölüm | `results/pilot/pilot_workload_N40.csv` |
| due k | U[2, 6] (FIFO kaçırma ≈ %51, SPT ≈ %26 normal rejimde) | aynı |
| C | 5 | `results/runs/pilot_*/monitor.monitor.csv` |
| Bütçe (ana) | 300 000 karar adımı / koşu, eval_freq 10 000 | pilot eğrileri 50–150k'da plato; 2× pay |
| HP arama | `configs/hp_grid.yaml`: algoritma başına 6 aday × 2 rejim × 2 tohum (100,101), 150k adım | |
| HP seçim ölçütü | ort(best_val / SPT_val) | `scripts/select_hp.py` |
| PPO ent_coef | ızgarada {0, 0.01} (pilot: 0.01 SPT oranını ~%30'a düşürdü) | `results/runs/pilot*_ppo_*` |
| Eşzamanlılık | ≤14 koşu, her biri torch 1 iş parçacığı | |

Pilotta gözlenen: öğrenen politikaların en iyi doğrulama değerleri SPT ile aynı düzeyde
(normal: SPT 1.817, DQN 1.817, PPO γ=0.9 1.820 — 60 doğrulama akışı). Kural oranları, kuralların
aynı işi seçtiği kararlar nedeniyle yanıltıcıdır; analizde **ayırt edici kararlar** (en az iki
kuralın farklı iş seçtiği) ayrıca raporlanır.

Edebiyat notu (literature_review.md): d = a + k·p olduğundan EDD, a + k·p sırasıdır; k→0 FIFO'ya,
k büyüdükçe SPT'ye yaklaşır. Eylem kümesi fiilen FIFO–SPT ekseni üzerindeki üç noktadır; k
aralığı raporlanır ve sınırlamalarda tartışılır.
