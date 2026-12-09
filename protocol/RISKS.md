# Metodolojik Riskler ve Yönetimi

| # | Risk | Etki | Yönetim |
|---|---|---|---|
| R1 | **SPT'nin önsel üstünlüğü.** Bilinen işlem süreleri + yalnız bekleme hedefi → SPT çok güçlü; kurallar arası seçimin bekleme açısından kazanç alanı dar. | RQ1 büyük olasılıkla olumsuz/eşit | Önceden kaydedildi; "RL SPT'yi yeniden keşfediyor mu, kaymada sapıyor mu" olarak yorumlanır. Oracle-BestFixed ile tavanın ne kadar dar olduğu gösterilir. Genişletme (karma ödül, gürültülü p) ayrı tutulur. |
| R2 | γ<1 iskontosuz hedefi değiştirir | Öğrenilen politika hedefe göre yanlı | Tüm seçimler iskontosuz doğrulama beklemesiyle; γ doğrulamada seçilir; sınırlamada belirtilir. |
| R3 | Kısmi gözlenebilirlik (sabit özet) | Markov varsayımı ihlali | Markov iddiası yok; burst rejimi gözlemde yalnız geçmiş geliş hızıyla dolaylı. |
| R4 | Karma eğitimde burst bölümleri daha çok karar adımı içerir | Örtük yeniden ağırlıklandırma | Bileşen başına gerçekleşen karar adımları kaydedilir ve raporlanır. |
| R5 | Normalizasyon ölçek kayması (B-out'ta kuyruk ~100) | Kırpma, OOD girdi | İşaretli log + [−10,10] kırpma; kırpılan oran senaryo bazında raporlanır. |
| R6 | Test sızıntısı | İyimser sonuçlar | Ayrı isim alanları; test yalnız protokol dondurulduktan sonra bir kez koşulur; kod sürüm özeti kayıtlı. |
| R7 | Tohum/akış belirsizliklerinin karıştırılması | Dar GA | İki aşamalı hiyerarşik, eşleştirilmiş bootstrap. |
| R8 | Kural seçme oranlarının nedensel yorumu | Yanıltıcı açıklama | Oranlar betimsel; "kurallar aynı işi seçti" kararları ayrıca işaretlenir (ayırt edici olmayan kararlar). |
| R9 | Burst'ün geçici ρ>1 olması | Kararlı rejim gibi sunma | Geçici aşırı yük olarak etiketlenir; bölüm sonlu ve tümü tamamlanır. |
| R10 | Bölüm sonu (gelişlerin durması) etkisi | Sonlu ufuk yanlılığı | Pencere sonu gözlemde yok; tüm işler ölçülür; sınırlamada tartışılır. |
| R11 | HP arama bütçesi eşitsizliği | Algoritma karşılaştırması yanlı | Eşit aday sayısı ve adım bütçesi; aday listesi önceden yazılır. |
| R12 | Önemsiz kararların atlanması (D1) | Spesifikasyondan sapma | Eylemin etkisiz olduğu durumlarla sınırlı; tüm yöntemlere aynı uygulanır; ödül özdeşliği korunur. |
