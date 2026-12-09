<!-- Slaytlar "---" satırıyla ayrılır. "Note:" ile başlayan kısım konuşmacı notudur (tarayıcıda S tuşu).
     Bu dosyayı düzenledikten sonra:  python presentation/build.py   ->  presentation/sunum.html -->

<!-- .slide: class="title-slide" -->

# Öğrenilmiş Kural Seçici, İş Yükü Değişiminde Yardımcı Olur mu?

### Tek sunuculu bir kuyrukta pekiştirmeli öğrenme ile dağıtım kuralı seçiminin değerlendirilmesi

**Kürşat E.S. YÜCEL**

Lisansüstü ders projesi · Makine Öğrenmesi · Aralık 2026

Note:
Merhaba. Bu projede şu soruyu soruyorum: bir pekiştirmeli öğrenme ajanı, her karar anında hazır bir dağıtım kuralı seçerek, en iyi sabit kuraldan daha iyi bir bekleme süresi elde edebilir mi? Ve farklı iş yükleriyle eğitmek, görülmemiş koşullarda işe yarar mı? Önce kısaca pekiştirmeli öğrenmenin ne olduğunu anlatacağım.

---

## Pekiştirmeli öğrenme (RL) nedir?

<svg viewBox="0 0 760 260" width="760" height="260" style="font-family:inherit">
  <defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#333"/></marker></defs>
  <rect x="40" y="80" width="200" height="90" rx="14" fill="#e8f0fc" stroke="#1f6fd1" stroke-width="3"/>
  <text x="140" y="120" text-anchor="middle" font-size="26" font-weight="bold" fill="#1f6fd1">Ajan</text>
  <text x="140" y="150" text-anchor="middle" font-size="18" fill="#333">politika π(a | s)</text>
  <rect x="520" y="80" width="200" height="90" rx="14" fill="#fdeee6" stroke="#e3622b" stroke-width="3"/>
  <text x="620" y="120" text-anchor="middle" font-size="26" font-weight="bold" fill="#e3622b">Ortam</text>
  <text x="620" y="150" text-anchor="middle" font-size="18" fill="#333">(simülatör)</text>
  <path d="M240,105 C360,40 400,40 518,105" fill="none" stroke="#333" stroke-width="2.5" marker-end="url(#ah)"/>
  <text x="380" y="45" text-anchor="middle" font-size="20">eylem a<tspan font-size="14" dy="5">t</tspan></text>
  <path d="M520,150 C400,215 360,215 242,150" fill="none" stroke="#333" stroke-width="2.5" marker-end="url(#ah)"/>
  <text x="380" y="235" text-anchor="middle" font-size="20">yeni durum s<tspan font-size="14" dy="5">t+1</tspan><tspan dy="-5">, ödül r</tspan><tspan font-size="14" dy="5">t</tspan></text>
</svg>

- Ajan **deneme-yanılma** ile öğrenir: doğru cevap verilmez, yalnızca **ödül** sinyali gelir
- Amaç: tek adımlık değil, **uzun vadeli toplam ödülü** en büyük yapmak
- Gözetimli öğrenmeden farkı: veri, ajanın kendi kararlarıyla üretilir

Note:
Pekiştirmeli öğrenmede bir ajan bir ortamla etkileşir. Her adımda ortamın durumunu görür, bir eylem seçer; ortam yeni bir duruma geçer ve bir ödül verir. Ajana "doğru eylem buydu" denmez; yalnızca ne kadar iyi gittiğini gösteren bir sayı alır. Hedef anlık ödül değil, gelecekteki toplam ödüldür; bu yüzden bugünkü bir karar ileride bedel ödetebilir. Gözetimli öğrenmeden temel farkı, verinin ajanın kendi davranışıyla üretilmesidir.

---

## Temel kavramlar

| Kavram | Anlamı | Bu projede |
|---|---|---|
| **Durum** s | Ajanın gördüğü bilgi | Kuyruğun 20 sayılık özeti |
| **Eylem** a | Ajanın seçebileceği şey | FIFO, SPT veya EDD |
| **Ödül** r | Kararın anlık bedeli/getirisi | − (bekleyen iş sayısı × geçen süre) |
| **Politika** π | Durumdan eyleme kural | Sinir ağı |
| **Getiri** G | Toplam (indirimli) ödül: Σ γ<sup>k</sup> r<sub>k</sub> | − toplam bekleme |
| **İndirim** γ | Gelecek ödülün ağırlığı (0–1) | 0,9 (ek kontrol: 1) |

<br>

> γ küçükse ajan "miyop" olur; γ = 1 ise uzun vadeyi tam ağırlıkla görür.

Note:
Bu tabloda soyut kavramları doğrudan problemimize bağladım. Durum, kuyruğun sabit boyutlu bir özeti; eylem, üç kuraldan biri; ödül, iki karar arasında biriken bekleme. Politika, durumu alıp kural öneren bir sinir ağı. İndirim faktörü gamma, gelecekteki ödülün bugünkü değeridir.

---

## İki algoritma: DQN ve PPO

<div style="display:flex;gap:40px;text-align:left">
<div style="flex:1">

### DQN (değer tabanlı)
- Her eylemin **değerini** öğrenir: Q(s, a) ≈ "bu eylemi seçip devam edersem toplam ödül"
- Karar: en yüksek Q'ya sahip eylem
- Geçmiş deneyimleri **tekrar oynatma belleğinde** saklar, tekrar tekrar kullanır
- Keşif: başta rastgele, sonra giderek açgözlü (ε-greedy)

</div>
<div style="flex:1">

### PPO (politika gradyanı)
- Doğrudan **politikayı** öğrenir: π(a | s) olasılıkları
- İyi sonuç veren eylemlerin olasılığını artırır
- Güncellemeleri **kırpar**: politika tek adımda çok değişmez → kararlı eğitim
- Keşif: olasılıklı eylem seçimi + entropi bonusu

</div>
</div>

<br>

İki farklı aileden algoritma kullandık; sonuç tek bir algoritmaya özgü olmasın diye.

Note:
DQN, her eylemin uzun vadeli değerini tahmin eden bir sinir ağı öğrenir ve en değerli eylemi seçer. PPO ise eylem olasılıklarını doğrudan öğrenir ve politikayı küçük, kontrollü adımlarla günceller. İkisi de Stable-Baselines3 kütüphanesinin standart uygulamaları. İki farklı ailenin benzer sonuç vermesi, bulgunun algoritmaya özgü olmadığını gösterir.

---

## Bu projede RL döngüsü

1. Sunucu boşaldı, kuyrukta **≥ 2 iş** var → **karar anı**
2. Ajan kuyruğun özetini görür (**durum**)
3. Bir **kural** seçer → kural bir iş seçer, iş başlar (**eylem**)
4. Simülatör bir sonraki karar anına kadar ilerler; bu sürede biriken bekleme **ceza** olur (**ödül**)
5. 300 000 karar boyunca tekrar → ağ güncellenir

<br>

> Ajanın öğrenmesi gereken: **hangi kuyruk durumunda hangi kural** daha az bekleme üretir?

Note:
Somut döngü şu: sunucu boşaldığında ve en az iki iş beklediğinde ajan devreye girer. Kuyruğun özetine bakıp bir kural seçer, kural işi seçer. Bir sonraki karar anına kadar geçen sürede bekleyen işlerin toplam beklemesi ceza olarak geri döner. Bunu yüz binlerce kez tekrarlayarak, hangi durumda hangi kuralın daha iyi olduğunu öğrenmesi bekleniyor.

---

## Motivasyon

- Üretim, bulut ve çağrı sistemleri işleri **dağıtım kurallarıyla** sıralar
  - **FIFO**: ilk gelen ilk hizmet alır
  - **SPT**: en kısa işlem süreli iş önce
  - **EDD**: teslim tarihi en yakın iş önce
- Hiçbir kural her iş yükü ve her hedef için en iyi değildir
- Fikir: RL ajanı **işi değil kuralı** seçsin <!-- .element: class="fragment" -->
  - Kurallar yorumlanabilir kalır, eylem uzayı küçüktür <!-- .element: class="fragment" -->
  - Literatürde uzun geçmişi var (Aydin 2000, Wang & Usher 2004, Luo 2020…) <!-- .element: class="fragment" -->

Note:
Kural seçimi fikri yeni değil; benim katkım yöntem değil, kontrollü bir değerlendirme. Asıl soru: durum-bağımlı kural seçimi en iyi tek kuralı geçebiliyor mu?

---

## Araştırma soruları

| | Soru |
|---|---|
| **RQ1** | Öğrenilmiş kural seçici, ortalama bekleme süresini sabit FIFO, SPT ve EDD'ye göre azaltır mı? |
| **RQ2** | Normal trafikle eğitilen politika, yük veya işlem süresi dağılımı değişince performansını korur mu? |
| **RQ3** | Karışık iş yükleriyle eğitim, görülmemiş koşullarda yalnızca normal trafikle eğitime göre daha iyi mi? |

<br>

> RL'nin yardımcı olacağını **varsaymadık**: RQ1 için sıfır sonuç, eğitimden önce protokolde risk olarak yazıldı.

Note:
Teori SPT'yi bu hedef için güçlü bir referans yapıyor. O yüzden "RL kazanamayabilir" ihtimalini baştan kayda geçirdik.

---

## Sistem

- **Tek sunucu, tek kuyruk**, kesintisiz (non-preemptive) hizmet
- İşler varışta bilinen işlem süresi p<sub>i</sub> ve teslim tarihi d<sub>i</sub> ile gelir
- Hiçbir iş reddedilmez; tüm işler tamamlanana kadar bölüm sürer
- **Karar anı**: sunucu boş ve kuyrukta **≥ 2 iş** var
  - Tek iş bekliyorsa tüm kurallar aynı işi seçer → otomatik başlatılır
- **Eylem**: {FIFO, SPT, EDD} — ajan asla doğrudan iş seçmez
- **Gözlem**: 20 boyutlu özet (kuyruk uzunluğu, toplam iş, bekleme ve slack istatistikleri, son 10 birimdeki varış hızı, her kuralın seçeceği iş…)
  - Gelecek varışlar ve senaryo etiketi **gözlenmez**

Note:
Gözlem sabit boyutlu bir özet olduğu için Markov özelliği iddia etmiyoruz. Ortam Gymnasium arayüzlü, olay-güdümlü bir simülatör.

---

## Ödül: bekleme süresinin tam integrali

İki karar anı arasında, bekleyen iş sayısının zaman integrali:

<div class="formula">r<sub>k</sub> = − (1/C) ∫ Q(t) dt ,   C = 5</div>

Tüm işler sonunda başladığı için ∫Q(t)dt = toplam bekleme W. Böylece:

<div class="formula">G = Σ r<sub>k</sub> = − (W − W<sub>pre</sub>) / C</div>

- İndirimsiz getiriyi maksimize etmek = **toplam beklemeyi minimize etmek**
- W<sub>pre</sub>: ilk karardan önceki bekleme, eylemlerden bağımsız (ortalama W'nin %1,1'i)
- Bu özdeşlik birim testlerle **10⁻⁹ hassasiyetle** doğrulandı

Note:
Ödül tasarımı önemli: yaklaşık değil, olaylar arasında parça parça sabit Q üzerinden tam hesaplanıyor. Eğitimde indirim gamma kullanılıyor; bunun etkisini sonda gamma=1 kontrolüyle inceledik.

---

## İş yükleri ve eğitim rejimleri

- Zaman birimi = ortalama işlem süresi; varış penceresi T = 300
- **Normal**: Poisson varış, ρ = 0,8; log-normal işlem süresi (CV = 1)
- **Burst**: belirli bir aralıkta varış hızı × m (ρ > 1, geçici aşırı yük)
- **İşlem süresi kayması**: CV değişir veya iki tepeli dağılım; ortalama ve yük sabit

| Rejim | Eğitim dağılımı |
|---|---|
| **Normal** | Yalnızca normal trafik |
| **Mixed** | Eşit olasılıkla: normal · burst (m ∈ [1,5; 2,5]) · CV ∈ [0,5; 2] |

DQN ve PPO × 2 rejim × **5 tohum** = 20 ana koşu, her biri ~300 bin karar adımı

Note:
Mixed rejim, alan randomizasyonu fikrinin küçük ve açık bir örneği.

---

## Test senaryoları

| Senaryo | Tanım | Etiket (Normal / Mixed) |
|---|---|---|
| A | Normal, yeni tohumlar | ID / ID |
| L-lo, L-hi | ρ = 0,65 / 0,95 | OOD / OOD |
| B-in | Burst, eğitimdeki aralık | OOD / ID |
| B-out | Burst m = 3,5, D = 60 | OOD / OOD |
| C-in | CV ∈ [0,5; 2] | OOD / ID |
| C-tail, C-bimodal | CV = 3 / iki tepeli | OOD / OOD |
| D-in, D-out | Burst + CV birlikte | OOD / OOD |

Her senaryo **100 akış**; ayrıca 3 şiddet taraması (burst çarpanı, CV, yük)

Note:
Mixed eğitimin genelleme avantajını yalnızca her iki rejim için de OOD olan senaryolar gösterebilir. B-in ve C-in'de avantaj, o koşulları eğitimde görmüş olmaktan gelir.

---

## Protokol ve istatistik

- **Hiperparametre araması** yalnızca doğrulama kümesinde: algoritma başına 6 aday
  - Seçilen: DQN lr = 5·10⁻⁴, PPO entropi = 0,01; ikisinde de γ = 0,9
- Protokol **dondurulduktan sonra** ana koşular başladı
- Model seçimi: her 10 bin adımda doğrulama → en iyi checkpoint
- Test akışları **tek seferde** değerlendirildi
- Belirsizlik: **iki seviyeli bootstrap** (tohum × test akışı), B = 10 000
  - Eğitim tohumu ve iş yükü değişkenliği ayrı tutulur
- Ek olarak Holm düzeltmeli permütasyon testleri

Note:
Eğitim, doğrulama ve test akışları SeedSequence ile ayrı isim uzaylarından üretiliyor; kesişmeleri imkânsız.

---

## RQ1: Öğrenilmiş seçiciler SPT'yi geçemedi

<img src="img/fig_rel_vs_spt.png" class="fig">

- Sabit kurallar arasında **SPT her senaryoda en iyi**: EDD %13–255, FIFO %61–514 daha kötü
- **40 hücrenin hiçbirinde** öğrenilmiş politika SPT'den iyi değil: **%0,03–0,91 daha kötü**
- 40 aralığın 38'i sıfırı dışlıyor

Note:
Fark istatistiksel olarak tespit edilebilir ama mutlak olarak çok küçük. Ajanlar SPT'yi neredeyse birebir öğrenmiş.

---

## "Geriye dönük en iyi sabit kural" teşhisi

- Her test akışı için, **sonradan bakarak** en iyi sabit kuralı seç (Oracle-BestFixed)
- SPT'ye göre kazanç: en fazla **%0,16** (C-bimodal), sekiz senaryoda **0**

<br>

> Bu, akış başına **tek kural** seçmenin buradaki değerinin sınırlı olduğunu gösterir.
>
> Karar karar kural **değiştiren** bir politikanın neler kazanabileceğine dair bir **üst sınır değildir**.

Note:
Bu ayrım önemli. Öğrenilmiş seçiciler zaten kural değiştiren politikalar; onların SPT'yi geçememesi, bu gözlem ve bütçeyle bir kazanç bulamadıklarını gösteriyor, böyle bir kazancın olmadığını değil.

---

## RQ2: İş yükü değişince ne oluyor?

<img src="img/fig_severity_sweeps.png" class="fig">

- Tüm kaymalarda politikalar **SPT'ye yakın kaldı**, FIFO/EDD'ye kaymadı
- Şiddet taramalarında SPT'ye göre fazlalık her noktada **< %1**
- En büyük fark (PPO-Mixed, B-out, %0,91) **tek bir eğitim tohumundan** geliyor

---

## Ortalama ≠ kuyruk (B-out)

| | SPT | EDD | FIFO | Öğrenilmiş |
|---|---|---|---|---|
| Ortalama bekleme | **21,4** | 50,1 | 56,0 | 21,4–21,6 |
| 95. yüzdelik | 143,3 | **107,6** | 112,5 | 142,4–143,6 |
| Maksimum | 246,0 | 129,2 | **117,6** | 242,9–245,5 |

- SPT ortalamayı kısa işleri sürekli öne alarak düşürür
- Ağır geçici aşırı yükte bu, bazı **uzun işlerin** çok beklemesine yol açar
- Öğrenilmiş seçiciler SPT'nin bu profilini de aynen devraldı

Note:
Bu yüzden yalnızca ortalamaya bakmak yanıltıcı olabilir. Kuyruk beklemesini de içeren hedefler gelecek çalışma.

---

## RQ3: Karışık eğitim fark yarattı mı?

<img src="img/fig_mixed_minus_normal.png" class="fig small">

- **DQN**: tüm aralıklar sıfırı içeriyor (−%0,04 … +%0,02)
- **PPO**: A ve L-hi'de küçük bir avantaj; diğerlerinde aralık sıfırı içeriyor
- Son checkpoint ile **hiçbir aralık sıfırı dışlamıyor**, bazı işaretler değişiyor
- → **Tutarlı bir avantaj gözlenmedi** (ama denklik de iddia edilmiyor)

Note:
İki rejim de SPT benzeri politikalara yakınsadığı için bu deney, iş yükü çeşitliliğinin en iyi kuralın iş yüküne göre değiştiği bir ortamda yardımcı olup olmayacağını gösteremez.

---

## Politikalar ne seçiyor?

<img src="img/fig_rule_shares.png" class="fig">

- Kuralların farklı iş seçtiği kararlarda SPT payı: **DQN %94–95**, **PPO %85–88**
- SPT dışı seçimler çoğunlukla **kısa kuyruklarda** (EDD), maliyeti düşük

---

## Eğitim dinamiği

<img src="img/fig_training_curves.png" class="fig small">

- Tohum ortalaması 20–30 bin adımda SPT'nin %1 yakınına iniyor
- Tek tek DQN tohumları zaman zaman %1'i aşıyor → **checkpoint seçimi önemli**
  - Son checkpoint: %0,07–1,03 · En iyi doğrulama: %0,03–0,91
- Çıkarım: ~300–470 µs/karar (sabit kural < 1 µs)

---

## Post-hoc kontroller

**P1 — Ortak doğrulama kümesinde checkpoint seçimi**
- 20 koşunun hepsinde aynı checkpoint seçildi → RQ3 sonuçları değişmedi

**P2 — İndirimsiz eğitim (γ = 1, Normal rejim)**
- Eğitim hedefi doğrudan toplam beklemeye orantılı
- Hiçbir senaryoda SPT'yi geçmedi: 20 aralığın tamamı sıfırın üstünde
- PPO γ = 1, SPT'den **%1,2–6,2 daha kötü**

> Bu kontrolde RQ1 sonucu değişmedi. (γ = 1 için hiperparametreler yeniden ayarlanmadı; yalnızca Normal rejim.)

Note:
Bu analizler test sonuçları bilindikten sonra tasarlandı ve ayrı bir protokol ekinde kayda geçirildi; önceden belirlenmiş hiçbir sonucun yerini almıyorlar.

---

## Revizyon v2: ön kayıtlı tekrar

- Protokol **koşmadan önce donduruldu**; hipotezler H1–H5 önceden yazıldı
- **10 yeni tohum**, senaryo başına **200 yeni test akışı**
- Ortak normalizasyon + ortak doğrulama kümesi → Normal ve Mixed **yalnızca eğitim verisinde** farklı
- 120 eğitim koşusu, 240 test değerlendirmesi, **hiç başarısız/dışlanan koşu yok**

| Hipotez | Sonuç |
|---|---|
| H1: Seçiciler SPT'yi geçemez | **Doğrulandı**: 40/40 hücre %0,02–0,53 daha kötü |
| H3: Mixed ≈ Normal (±%0,5) | **18/20 eşdeğer**, 2 sonuçsuz (PPO B-out, D-out) |
| H4: Daha büyük γ | Yardımcı olmadı (PPO %0,9–1,7 daha kötü) |
| H5: Gürültülü işlem süreleri | SPT yine en iyi sabit kural; seçiciler onu geçemedi |

Note:
v1'deki küçük PPO-Mixed avantajı (A ve L-hi) tekrarlanmadı. γ karşılaştırmasında öğrenme oranı küçük bir ızgarada yeniden ayarlandı; bu yüzden "uzun ufuk işe yaramaz" değil, "bu bütçeyle fayda bulunamadı" diyoruz.

---

## Kural değiştirmenin gerçek payı (H2)

<img src="img/fig_v2_excess_headroom.png" class="fig">

- **Kâhin** (geleceği bilen) kural dizisi, dinamik programlamayla tam çözüldü
- SPT'ye göre kazanç **%0,55–2,22**; 6 senaryoda %1'in üstünde → **H2 reddedildi**
- Öğrenilmiş seçiciler bu payın **hiçbirini** yakalayamadı
- Kâhin SPT'den yalnızca **%1,5** kararda sapıyor; ajanlar 4–10 kat daha sık, kazançsız sapıyor

Note:
Bu, v1 yorumunu düzeltiyor: Kural değiştirmenin kazanabileceği bir pay var, ama bizim ajanlarımız onu bulamadı. Kâhin geleceği ve gerçek süreleri bildiği için bu pay çevrimiçi ulaşılabilir kazancın üst referansı; ne kadarının ulaşılabilir olduğu açık soru.

---

<!-- .slide: class="demo-slide" -->

## Canlı demo

```bash
env/venv/Scripts/python.exe scripts/demo.py
env/venv/Scripts/python.exe scripts/demo.py --trace 10
env/venv/Scripts/python.exe scripts/demo.py --scenario B-out --plot
```

- Daha önce hiç kullanılmamış yeni iş akışları (ayrı demo isim uzayı)
- Eğitilmiş 4 model, FIFO / SPT / EDD / Random ile yarışıyor (~10 sn)

Note:
Önce özet tabloyu, sonra adım adım kararları, en son B-out grafiğini göster. Demo aksarsa bir sonraki slayttaki hazır grafiğe geç.

---

## Demo: B-out senaryosunda kuyruk uzunluğu

<img src="img/demo_queue.png" class="fig">

- Burst sırasında FIFO/EDD kuyruğu **~120 işe** çıkıyor, SPT **~65**'te kalıyor
- Öğrenilmiş politikaların eğrisi SPT ile **neredeyse birebir örtüşüyor**

---

## Sınırlılıklar

- Tüm veri **sentetik**; gerçek bir sistemde doğrulanmadı
- v1'de işlem süreleri varışta **tam biliniyor**; v2 yalnızca yansız log-normal gürültüyü inceledi
- Tek sunucu, tek kuyruk, kesintisiz hizmet
- Gözlem sabit boyutlu bir özet; Markov iddiası yok
- Küçük hiperparametre araması, sabit ağ mimarisi; γ ≠ 0,9 için yalnız öğrenme oranı ayarlandı
- Kâhin payı yalnız **çözülebilen** akışlarda biliniyor (B-out, D-out'ta hiç çözülmedi); kâhin geleceği biliyor

---

## Sonuç

- Olay-güdümlü, **tam bekleme ödüllü** ve testlerle doğrulanmış bir simülatör
- Sabit kurallar arasında **SPT baskın**; DQN/PPO seçiciler onu **hiçbir senaryoda geçemedi** (%0,03–0,91 daha kötü)
- Burst, yük ve dağılım kaymalarında **SPT benzeri davranışı korudular**
- Karışık eğitimin **tutarlı bir avantajı gözlenmedi**; kontrollü v2'de 18/20 hücrede **eşdeğer**
- Kural değiştirmenin **%0,55–2,22**'lik payı var; ajanlar onu **bulamıyor**

**Gelecek çalışma**: tek bir kuralın baskın olmadığı ortamlar
- bekleme + gecikme birleşik hedefi (EDD ↔ SPT ödünleşimi)
- kâhinin sapma anlarını öğrenebilen, ileriye bakan gözlem/özellikler

---

<!-- .slide: class="title-slide" -->

# Teşekkürler

### Sorular?

Kod, veriler, eğitilmiş modeller ve makale:

**github.com/kursatesyucel/rl-adaptive-dispatching**
