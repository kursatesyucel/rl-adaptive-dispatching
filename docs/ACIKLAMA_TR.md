# Proje Açıklaması (Türkçe)

Tüm sayılar `analysis/` altındaki dosyalardan alınmıştır. Veriler **sentetik simülasyondur**;
gerçek bir sunucuda veya üretim sisteminde doğrulama yapılmamıştır.

## Problem ne?
Bir sunucuya zaman içinde işler geliyor. Her işin geliş zamanı, işlem süresi ve teslim tarihi var.
Sunucu aynı anda tek iş çalıştırıyor ve başlayan işi yarıda kesmiyor. Birden fazla iş beklerken
hangisinin önce çalışacağına karar verilmesi gerekiyor. Amaç **ortalama bekleme süresini**
(başlama − geliş) azaltmak.

Üç klasik kural var:
- **FIFO:** ilk geleni seç.
- **SPT:** en kısa işi seç.
- **EDD:** teslim tarihi en yakın olanı seç.

Sorumuz şuydu: kuyruğun durumuna göre bu üç kuraldan birini seçmeyi öğrenen bir ajan, sabit
kurallardan daha iyi olabilir mi? İş yükü değiştiğinde bu başarı korunur mu?

## Ajan ne görüyor?
Karar anında 20 sayı görüyor:
- kuyruk uzunluğu ve kuyruktaki toplam iş miktarı,
- bekleme sürelerinin ortalaması ve en büyüğü,
- işlem sürelerinin ortalaması, en küçüğü ve en büyüğü,
- "slack" değerlerinin ortalaması ve en küçüğü (teslim tarihine kalan zaman eksi işlem süresi),
- teslim tarihi geçmiş bekleyen işlerin oranı,
- son 10 zaman birimindeki geliş hızı,
- her kuralın seçeceği işin işlem süresi, bekleme süresi ve slack'i.

Görmedikleri: gelecekte gelecek işler, hangi trafik senaryosunda olduğu, bölümün ne kadarının geçtiği.
Değerler yalnızca eğitim verisinden hesaplanan sabit bir ölçekle normalize ediliyor.

## Neyi seçiyor?
Doğrudan bir iş seçmiyor, **kural seçiyor**: FIFO, SPT veya EDD. İşi o kural belirliyor. Kuyrukta tek
iş varsa üç kural da aynı işi seçeceği için ajana sorulmuyor; iş otomatik başlatılıyor.

## Nasıl öğreniyor?
Her karardan sonraki karara kadar kuyrukta bekleyen iş sayısının zamana göre integrali, eksi işaretle
ve C=5'e bölünerek ödül olarak veriliyor. Bu ödüllerin iskontosuz toplamı (getiri) G = −(W − W_pre)/C:
W bölümün toplam beklemesi, W_pre ise ilk ajan kararından önce biriken, eylemlerden bağımsız bekleme
(normal trafikte ortalama W'nin %1.1'i). Yani getiri toplam beklemenin kendisi değil, ilk karardan
sonraki beklemenin negatif ve ölçeklenmiş karşılığı. Bu eşitliği testlerle doğruladık. Eğitimde
γ=0.9 iskontosu kullanıldı; bu, optimize edilen hedefi de değiştirir (yalnızca varyansı azaltmaz).

İki algoritma kullandık: DQN ve PPO (Stable-Baselines3). Her biri iki şekilde eğitildi:
- yalnız normal trafikle (**Normal**),
- normal, ani yoğunluk (burst) ve işlem süresi dağılımı değişimi karışımıyla (**Mixed**).

Her yapılandırma için 5 tohum çalıştırıldı, yani toplam 20 eğitim koşusu. Her koşu 300 bin karar
adımı sürdü.

Hiperparametreler yalnızca doğrulama verisiyle, küçük ve eşit büyüklükte bir ızgaradan seçildi. Test
verisi yalnızca protokol dondurulduktan sonra, bir kez kullanıldı.

## Hangi yöntemlerle karşılaştırılıyor?
- **Sabit kurallar:** FIFO, SPT, EDD.
- **RandomRule:** her kararda üç kuraldan birini rastgele seçiyor.
- **Tanısal karşılaştırma (Oracle-BestFixed):** her test akışında, sonuçlar bilindikten sonra en iyi
  çıkan sabit kural. Gerçekte uygulanamaz; yalnızca ne kadar iyileştirme payı olduğunu göstermek için var.

Test, 10 senaryo üzerinde yapıldı: normal, düşük ve yüksek yük, iki farklı burst, üç farklı işlem süresi
dağılımı ve iki birleşik senaryo. Ayrıca şiddeti adım adım artıran 3 tarama var.

## Sonuçlar ne söylüyor?
1. **SPT her senaryoda en iyi sabit kural.** EDD %13–255, FIFO %61–514 daha kötü.
2. **Öğrenen ajanların hiçbiri hiçbir senaryoda SPT'yi geçemedi.** 40 karşılaştırmanın hepsinde
   SPT'den %0.03–0.91 daha kötüler. 38'inde güven aralığı sıfırı içermiyor; yani fark gerçek ama çok küçük.
3. **Akış başına tek sabit kural seçmenin kazancı çok küçük.** Sonradan bakıldığında her akışta en iyi
   sabit kural, SPT'den en fazla %0.16 iyi. Bu, karar karar kural değiştiren bir politikanın
   kazanabileceği miktar için üst sınır DEĞİLDİR; o miktarı ölçmedik.
4. **Ajanlar pratikte SPT'yi öğrendi.** Kuralların farklı iş seçtiği kararların %85–95'inde SPT'yi
   seçiyorlar.
5. **İş yükü değişince de SPT'ye yakın kaldılar**, büyük bir bozulma görülmedi. En büyük sapma
   PPO-Mixed'in aşırı burst senaryosundaki %0.91'lik farkı; bu da tek bir eğitim tohumundan kaynaklanıyor.
6. **Karma eğitimin tutarlı bir avantajı gözlenmedi.** Farklar ±%0.13 içinde (tek tohumdan gelen
   PPO B-out sapması hariç) ve kontrol noktası seçim kuralı değişince işaret değiştirebiliyor. Bu,
   iki eğitimin eşdeğer olduğunu kanıtlamaz; eşdeğerlik iddiası yapmıyoruz. Ayrıca iki rejim farklı
   doğrulama kümeleriyle model seçtiği için karşılaştırma eğitim ve seçim etkisini birlikte ölçer.
7. **Ortalama ile kuyruk ucu aynı sıralamayı vermiyor:** aşırı burst senaryosunda (B-out) SPT ve
   SPT'ye benzeyen ajanlar ortalamada en iyi, ama akış içi %95'lik beklemede FIFO ve EDD'den kötü
   (143'e karşı 108–112; 100 akışın 100'ünde EDD'den, 98'inde FIFO'dan yüksek). Akış içi en uzun
   bekleme ise on senaryonun hepsinde SPT'de daha yüksek. Bu ölçüt "her akışın %95'liği, sonra
   akışlar üzerinden ortalama"dır. Adalet veya açlık (starvation) kanıtı olarak sunulmamıştır.

## Sonradan eklenen kontroller (revizyon, post hoc)
- **Ortak doğrulama kümesiyle kontrol noktası seçimi:** 20 koşunun hepsinde yine aynı (en iyi doğrulama)
  kontrol noktası seçildi, sonuçlar değişmedi. Yalnız iki kontrol noktası saklandığı için bu zayıf bir kontrol.
- **γ=1 ile eğitim (Normal rejim):** hiçbir senaryoda SPT geçilmedi. PPO %1.2–6.2 daha kötü; DQN
  normal senaryoda γ=0.9 ile aynı, aşırı yoğunluk senaryolarında (tek tohum etkisiyle) daha kötü.
  Hiperparametreler γ=1 için yeniden ayarlanmadı.

## Hangi sonuçlar çıkarılamaz?
- "RL zamanlamada işe yaramaz" sonucu çıkarılamaz. Yalnızca bu ayarda (işlem süreleri tam biliniyor,
  hedef yalnızca bekleme, tek sunucu) kural seçimine yer kalmadığı gösterildi.
- "Karma eğitim işe yaramaz" sonucu da çıkarılamaz. İki eğitim türü de aynı SPT benzeri politikaya
  vardığı için bu deney farkı ortaya çıkaramazdı. Bunu sınamak için en iyi kuralın iş yüküne göre
  değiştiği bir ortam gerekir (örneğin bekleme ve gecikme birlikte hedeflendiğinde ya da işlem
  süreleri gürültülü tahmin edildiğinde).
- Sonuçlar gerçek bir sistem için geçerli değildir; simülasyon gerçek veriyle kalibre edilmedi.
- Kural seçim oranları, başarının nedenini açıklamaz; yalnızca ne olduğunu betimler.
- Permütasyon testlerindeki küçük p-değerleri tek başına kanıt değildir. Bu testler eğitilmiş beş
  modeli sabit kabul ediyor; tohumlar arası belirsizliği yansıtan asıl ölçüt hiyerarşik güven
  aralıklarıdır.

## EDD hakkında düzeltme
Teslim tarihi d = a + k·p ve k her iş için ayrı çekildiği (U[2,6]) için EDD, FIFO ile SPT arasında basit
bir ara nokta değildir; k'lar büyütülse bile SPT'ye yaklaşmaz (k·p'ye göre sıralar). Ölçümde, FIFO ile
SPT'nin ayrıştığı kararlarda EDD %43 SPT'nin, %43 FIFO'nun, %14 üçüncü bir işin seçimini yaptı.

## Sınırlamalar
Sentetik veri; işlem sürelerinin tam bilindiği varsayımı; tek sunucu ve kesintisiz işlem; kısmi
gözlenebilirlik; iskonto (γ=0.9) yalnızca hedefin bir yaklaşığı; küçük hiperparametre araması ve
5 tohum; teslim tarihi katsayısı (k ~ U[2,6]) değiştirilmedi; çıkarım süreleri optimize edilmedi.
