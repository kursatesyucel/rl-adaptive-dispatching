# Revizyon Değişiklik Özeti

Eski PDF: `paper/main_v1_before_revision.pdf`. Yeni PDF: `paper/main.pdf`. Pre-specified (v1.0) ham
sonuçların hiçbiri değişmedi. Yeni analizler "post hoc" olarak etiketlendi ve `protocol/POSTHOC_v1.1.md`
dosyasında, çalıştırılmadan önce tanımlandı.

| # | Değişiklik | Neden |
|---|---|---|
| 1 | **Oracle-BestFixed yorumu** Özet, Giriş (katkı iv), Yöntemler, Sonuçlar, Tartışma ve Sonuç'ta yeniden yazıldı: bu ölçüt yalnızca "akış başına tek sabit kural" seçiminin kazancını sınırlar; karar karar kural değiştiren politikalar için üst sınır ya da küresel optimum değildir. | Eski metin, "uyarlanabilir kural seçiminin iyileştirme payı çok küçük" diyordu. Bu çıkarım verilerle desteklenmiyor. |
| 2 | **Ödül ve getiri** için yeni denklem eklendi: G = Σr_k = −(W − W_pre)/C, yani W = W_pre − C·G. W_pre'nin eylemden bağımsız olduğu ve ortalama payının %1.1 olduğu yazıldı. Özet düzeltildi. | Eski Özet, getiriyi toplam beklemeye eşit gösteriyordu. Gerçekte getiri negatif ve ölçeklenmiş bir karşılık. |
| 3 | **Getiri testi:** eğitim ölçeği C=5, iki eğitim dağılımı, üç sabit kural ve rastgele eylemlerle 8 yeni test eklendi; 40/40 test geçiyor. | Eşitliğin kod üzerinde gerçekten sağlandığını göstermek için. |
| 4 | **İskonto bölümü** yeniden yazıldı: γ<1 hedefi değiştirir. Sabit karar-adımı iskontosu, yoğun dönemlerde gerçek zamanda daha hızlı iskonto anlamına gelir. "Kısa ufuk problemin yapısına uygun" ifadesi kaldırıldı. HP araması tablo olarak eklendi (Tablo 6). | Gerekçesiz nedensel iddia vardı. DQN'de γ etkisi %0.5'in altında. |
| 5 | **γ=1 kontrolü (P2)** sonradan tasarlanmış deney olarak eklendi; sonuçlar Bölüm 6.5 ve Tablo 8'de. Sonuç: γ=1 ile de hiçbir senaryoda SPT geçilmedi; PPO γ=1 %1.2–6.2 daha kötü. Hiperparametreler γ=1 için yeniden ayarlanmadı. | Hedefle uyumlu iskontosuz eğitimin RQ1 sonucunu değiştirip değiştirmediğini görmek için. |
| 6 | **Normal ve Mixed karşılaştırması:** model seçiminin de rejime göre değiştiği açıkça yazıldı. Ortak doğrulama kümesi ile kontrol noktası seçimi (P1) yapıldı; 20/20 koşuda aynı kontrol noktası seçildiği için sonuç değişmedi. Analizin zayıflığı (yalnız 2 kayıtlı kontrol noktası) sınırlama olarak eklendi. | İstenen karışma analizi, mevcut kontrol noktalarıyla yapılabildiği ölçüde yapıldı. |
| 7 | **Karma eğitim iddiaları:** "did not hurt and did not help" ve "no practically relevant difference" kaldırıldı; yerine "tutarlı bir avantaj gözlenmedi" ve "eşdeğerlik iddiası yok" yazıldı. PPO B-out tohum 2 tutuldu ve bu açıkça belirtildi. | Fark bulamamak eşdeğerlik kanıtı değildir. |
| 8 | **Ortalama ve kuyruk ucu** için yeni paragraf ve Tablo 5 eklendi. p95 tanımı açıkça yazıldı: akış içi hesaplanır, sonra akışlar üzerinden ortalanır; tüm işlerin birleşik p95'i değildir. Öğrenen modellerin p95 ve en büyük bekleme değerleri eklendi. Akış bazında sayım: 100/100 ve 98/100. Adalet veya açlık iddiası yapılmadı. | Değerler ham veriden doğrulandı; öğrenen modeller de aynı profili gösteriyor. |
| 9 | **EDD yorumu düzeltildi:** k_i değişkenken EDD, FIFO ile SPT arasında bir interpolasyon değildir ve SPT'ye yaklaşmaz. Ölçülen seçim uyumu eklendi (%42.9 SPT, %43.5 FIFO, %13.6 üçüncü iş). | Eski ifade matematiksel olarak yalnız sabit k için geçerli. |
| 10 | **Raporlama:** PPO adım sayıları (301,056 ve 151,552), "yaklaşık eşit bütçe", doğrulama akış sayıları (100 ve 102), HP seçim formülü, kontrol noktası kuralı, dondurma ve test zaman damgaları eklendi. Güven aralıklarının noktasal olduğu ve eşzamanlı olmadığı belirtildi. | Tekrarlanabilirlik ve doğru belirsizlik yorumu için. |
| 11 | **Depo bağlantısı** açık yer tutucu yapıldı (`[repository URL to be added]`). Yazar ve kurum alanları değiştirilmedi. | Gerçek bir depo yok; erişilebilirlik iddiası düzeltildi. |
| 12 | **Kaynak ve komut tablosu** (Tablo 9): her tablo ve grafik için kaynak veri ve üretim komutu eklendi. | İstenen tekrarlanabilirlik bilgisi. |
| 13 | **Atıf düzeltmeleri:** li2020online için cilt ve yayıncı düzeltildi. Wang & Usher, zaki2021, lenstra1977 ve Little cümleleri, kaynakların desteklediği düzeye indirildi. | `literature/citation_audit_v2.md`. |
| 14 | "Simülatör testleri eğitimden önce geçti" ifadesi kaldırıldı. | Bunu destekleyen bir log yok. |
| 15 | İlişkili çalışmalarda "SPT'ye göre muhtemelen küçük pay" ifadesi kaldırıldı. | Ölçülmemiş bir tahmindi. |
| 16 | **Kayıt düzeltmesi:** CHANGELOG ve README'deki başarısız HP denemesi açıklaması düzeltildi; HP koşularındaki iki kod özeti belgelendi. | Kayıtlar dosya sistemiyle uyuşmuyordu. |
| 17 | Sınırlamalar listesi genişletildi: γ kontrolü yalnız Normal rejimde yapıldı; yalnızca 2 kontrol noktası saklandı; aralıklar noktasal; rule-switching için üst sınır hesaplanmadı. | Yeni analizlerin kapsamını dürüstçe göstermek için. |
