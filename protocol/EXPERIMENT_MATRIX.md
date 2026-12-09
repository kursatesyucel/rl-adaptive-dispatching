# Deney Matrisi ve Akış Ayrımı

## Akış isim alanları (SeedSequence([20261207, ns, scen_id, idx]))

| ns | Kullanım | Kim kullanır | Seçimde kullanılır mı? |
|---|---|---|---|
| 1 | Eğitim akışları (idx = tohum·10^6 + bölüm) | Öğrenen modeller | — |
| 2 | Doğrulama (Normal: 100, Mixed: 102 = 3×34 tabakalı) | HP arama, kontrol noktası seçimi | **Evet** |
| 3 | Nihai test (ana senaryolar 100, taramalar 50/nokta) | Tüm yöntemler, ortak | **Hayır** |
| 4 | Pilot (iş yükü kalibrasyonu, sabit kurallar) | Aşama 3 | Yalnız iş yükü parametreleri |
| 5 | Normalizasyon (eğitim dağılımı, 50 bölüm) | Normalizer | — |
| 9 | RandomRule eylem RNG | RandomRule | — |

## Yapılandırma × test matrisi (ID = dağılım içi; OOD = görülmemiş)

| Test | Ne ölçer | DQN/PPO-Normal | DQN/PPO-Mixed | Sabit kurallar |
|---|---|---|---|---|
| A Normal | yeni tohum, aynı dağılım | ID | ID (bileşen) | ✓ |
| L-lo / L-hi | sürekli yük kayması | OOD | OOD | ✓ |
| B-in | burst, eğitim aralığı içi | OOD | ID | ✓ |
| B-out | burst, aralık dışı (m=3.5, D=60) | OOD | OOD | ✓ |
| C-in | CV kayması, aralık içi | OOD | ID | ✓ |
| C-tail | CV=3 (aralık dışı) | OOD | OOD | ✓ |
| C-bimodal | yeni dağılım şekli | OOD | OOD | ✓ |
| D-in | B-in + C-in birlikte | OOD | OOD (yeni kombinasyon) | ✓ |
| D-out | B-out + C-tail | OOD | OOD | ✓ |
| Taramalar | şiddet–performans eğrisi | ✓ | ✓ | ✓ |

RQ3'ün asıl kanıtı, **her iki eğitim için de OOD** olan satırlardır (L-*, B-out, C-tail,
C-bimodal, D-*). B-in/C-in'deki Mixed avantajı "eğitimde görülen dağılım" etkisidir;
genelleme olarak sunulmaz.

## Koşu sayısı
- Ana: 2 algoritma × 2 rejim × 5 tohum = 20 koşu, eşit karar-adımı bütçesi.
- HP arama: algoritma başına aynı sayıda aday (≤8) × 2 rejim × 1 tohum, kısa bütçe, doğrulamada.
- Sabit yöntemler: 4 (RandomRule tek eylem tohumu; ek tohumlar duyarlılık).
- Tanısal: Oracle-BestFixed (test sonrası hesap, uygulanamaz referans).
