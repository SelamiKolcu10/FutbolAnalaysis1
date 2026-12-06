# Futbol Ağ Zekâsı Platformu — Mimari

Dec 3, 2026 · @Selami

## Amaç ve kapsam

Platform, kulübün zaten satın aldığı veriyi ağ mantığıyla okuyup tek bir soruya cevap verir: **bir oyuncu takımda hangi rolü görüyor, giderse ne bozulur ve boşluğu kim doldurur?** Bu soru hücum, savunma ve geçiş fazlarında, hem kadro içi yedek hem de transfer pazarı için sorulur.

**Konum:** Veri toplamakla yarışmıyoruz. Wyscout, StatsBomb, Opta veya SkillCorner verisinin üstüne bir "ağ ve uyum zekâsı" katmanı koyuyoruz. Mevcut araçlar oyuncuyu kendi istatistik profiliyle karşılaştırıyor. Biz oyuncunun takım içindeki ilişkilerini ve yeni takıma uyumunu ölçüyoruz.

**Hedef müşteri:** Uluslararası pazarda, veri aboneliği olan ama büyük bir veri bilimi ekibi olmayan orta ölçekli kulüpler.

**İlk ana kullanım (MVP):** Transfer ve yedek uyumu. Kanıtlaması ve paraya bağlaması en kolay kullanım bu. Haftalık rakip analizi, savunma uyumu ve maç içi dinamik sonraki fazlarda aynı çekirdeğin üstüne eklenir.

**Kapsam dışı:** Kendi veri toplama altyapımız (video etiketleme, takip kamerası) ve bahis/tahmin ürünleri.

## Mimari ilkeler

Proje büyüdükçe çorbaya dönmemesi için sekiz kural var. Bunlar pazarlık konusu değil. Bir özellik bu kurallardan birini bozuyorsa özellik yeniden tasarlanır.

1. **Bağımlılık tek yönlü akar.** Üst katman alt katmanı kullanır, tersi asla olmaz. Analiz motorları hangi veri sağlayıcısından geldiğini bilmez. Graf katmanı API'yi bilmez.
2. **Çekirdek saftır.** İş mantığı (graf kurma, metrik, benzerlik, uyum) dosya, veritabanı veya ağ çağrısı yapmaz. Girdi alır, çıktı döner. Dış dünyayla konuşma işi kenardaki adaptörlerin işidir (portlar ve adaptörler mimarisi).
3. **Tek bir iç veri dili vardır.** Her sağlayıcının verisi sisteme girerken kanonik modele çevrilir. Sağlayıcıya özgü alan adı veya format adaptörün dışına çıkmaz.
4. **Modüller sözleşmeyle konuşur.** Her modülün girdi ve çıktısı tipli şemalarla (Pydantic) tanımlıdır. Bir modül başka bir modülün iç fonksiyonunu çağıramaz, sadece yayınlanan arayüzünü kullanabilir.
5. **Yeni özellik = yeni eklenti, eski kodu değiştirmek değil.** Graf kurucular, metrikler ve analiz motorları bir kayıt defterine (registry) eklenti olarak kaydolur. Yeni bir savunma ağı eklemek mevcut hücum kodunu değiştirmez.
6. **Veri yeteneği açıkça beyan edilir.** Her modül hangi veriye ihtiyaç duyduğunu söyler (olay verisi, anlık konum, tam takip). Sistem, kulübün verisinde olmayan yeteneği gerektiren modülü kapatır, hata vermez.
7. **Her sonuç tekrar üretilebilir.** Her çıktı; veri versiyonu, algoritma versiyonu ve parametrelerle etiketlenir. Aynı üçlü aynı sonucu verir. Bu hem önbellek hem de kulübe "bu öneriyi neden yaptık" açıklaması için gerekli.
8. **Kulüp verisi asla karışmaz.** Her kulübün verisi ve sonuçları ayrı kiracı (tenant) alanındadır. Açık referans verisi ayrı tutulur. Lisans sözleşmeleri bunu zorunlu kılar.

Mimari kararlar, gerekçeleriyle birlikte kısa karar kayıtlarına (ADR) yazılır. Bir kural esnetilecekse önce ADR yazılır.

## Katmanlı genel görünüm

&#91;embedded content: katmanlı mimari · 6 katman, yan modül olarak doğrulama\]

Veri aşağıdan yukarı akar: adaptörler ham veriyi kanonik modele çevirir, graf katmanı ağları kurar, motorlar futbol sorularını cevaplar, servisler bunları kulübün kararlarına dönüştürür. Doğrulama modülü motorları dışarıdan test eder, motorlar onu bilmez.

## Veri katmanı: kanonik model ve adaptörler

Sistemin geri kalanı yalnızca kanonik modeli görür. Yeni bir veri sağlayıcısı eklemek yalnızca yeni bir adaptör yazmak demektir, başka hiçbir kod değişmez.

**Kanonik model varlıkları:**

- **Competition, Season, Match, Team, Player:** kimlik ve üst veri. Her varlık sağlayıcı kimliklerini eşleyen bir `external_ids` alanı taşır. Aynı oyuncu Wyscout'ta ve Transfermarkt'ta farklı kimlikle görünür. Kimlik eşleme ayrı bir alt modüldür.
- **Lineup ve Appearance:** kim, hangi dakikalar arası, hangi pozisyonda oynadı. Gerçek yokluk maçlarını bulmak için şart.
- **Action:** tek bir saha olayı (pas, şut, pres, müdahale, top kazanma). Koordinatlar standart bir sahaya (105×68 m, soldan sağa hücum) çevrilir. Format olarak SPADL temel alınır.
- **Possession ve Phase:** her aksiyon bir topa sahip olma zincirine ve bir faza (kurulum, hücum, savunma, hücuma geçiş, savunmaya geçiş, duran top) etiketlenir. Faz etiketleme kanonik katmanda bir kez yapılır, tüm modüller aynı tanımı kullanır.
- **FreezeFrame:** aksiyon anında sahadaki oyuncuların konumu (StatsBomb 360 türü veri). İsteğe bağlı.
- **TrackingFrame:** saniyede 10–25 kare, tüm oyuncuların ve topun konumu. İsteğe bağlı.
- **Transfer ve MarketValue:** kulüpler arası transferler, tarih, bonservis, piyasa değeri.

**Zenginleştirme (enrichment):** Kanonik veriye eklenen türetilmiş alanlar ayrı bir adımda hesaplanır: aksiyon başına xT ve VAEP değeri, saha bölgesi (grid), pres yoğunluğu. Zenginleştiriciler de eklentidir ve versiyonlanır.

**Adaptörler:**

| Adaptör | Sağladığı yetenekler | Kullanım |
| --- | --- | --- |
| Wyscout (açık 2017/18 ve ticari API) | events, lineups | Prototip ve geriye dönük test, kulüp verisi |
| StatsBomb (açık ve ticari) | events, lineups, freeze\_frames (360) | Savunma ve örtme ağı, kulüp verisi |
| Opta / Stats Perform | events, lineups | Kulüp verisi |
| SkillCorner, Metrica, Second Spectrum | tracking | Savunma ve topsuz oyun modülleri |
| Transfermarkt veri seti | transfers, market\_values | Pazar katmanı |

Adaptörlerde mümkün olan yerde `kloppy` ve `socceraction` dönüştürücüleri kullanılır, sıfırdan yazılmaz.

**Yetenek (capability) sistemi:** Her veri setine bir yetenek kümesi atanır, örneğin `{events, lineups, freeze_frames}`. Her modül ihtiyaç duyduğu yetenekleri beyan eder. Örtme ağı `freeze_frames` veya `tracking` ister. Sistem çalışma anında bu ikisini karşılaştırır ve eksik yetenekli modülleri arayüzde "bu modül için takip verisi gerekli" notuyla kapatır. Böylece aynı ürün sadece olay verisi olan kulüpte de, tam takip verisi olan kulüpte de çalışır.

## Graf katmanı: kurucular ve metrik kütüphanesi

Graf katmanı kanonik veriden ağlar üretir ve bu ağlar üzerinde metrik hesaplar. Futbola dair "rol", "uyum" gibi yorumlar burada yapılmaz, onlar analiz motorlarının işidir. Bu ayrım sayesinde aynı PageRank kodu hücum ağında da, transfer ağında da çalışır.

**Ortak graf nesnesi:** Tüm kurucular aynı tipte bir nesne döner: düğümler, yönlü ve ağırlıklı kenarlar, düğüm ve kenar öznitelikleri ve bir üst veri kartı. Kart; graf türünü, kapsamını (tek maç, maç dilimi, sezon, zaman penceresi), fazını, ağırlık tanımını ve kurucu versiyonunu taşır.

**Graf kurucular (eklenti olarak):**

| Kurucu | Düğümler | Kenar ne demek | Gereken veri |
| --- | --- | --- | --- |
| PassNetwork | Oyuncular | Başarılı pas; ağırlık pas sayısı veya xT/VAEP değeri | events |
| PlayerZoneGraph | Oyuncular + saha bölgeleri | Oyuncu bu bölgeden pas atıyor / bu bölgede top alıyor / burada savunma aksiyonu yapıyor | events |
| ZoneFlowNetwork | Saha bölgeleri | Topun bir bölgeden diğerine taşınması | events |
| DefensiveChainNetwork | Oyuncular | A pres yaptı, birkaç saniye içinde B topu kazandı | events |
| TransitionNetwork | Oyuncular | Top kaybından sonraki ilk saniyelerde kim kime destek verdi | events |
| CoverNetwork | Oyuncular | A rakibe çıktığında B onun bıraktığı alanı kapattı | freeze\_frames veya tracking |
| MarkingBipartite | Bizim oyuncular + rakip oyuncular | Kim kimi tutuyor, el değiştirme nerede | tracking |
| ClubTransferNetwork | Kulüpler | Kulüpler arası transfer | transfers |
| ClubStyleNetwork | Kulüpler | Oyun stili benzerliği (takım ağı özelliklerinden) | events |

PlayerZoneGraph sistemin omurgasıdır. Saha bölgeleri her takımda ortak olduğu için farklı takımlardaki oyuncuları aynı grafta karşılaştırmayı mümkün kılar.

**Graf dönüşümleri:** Kurucudan bağımsız yardımcılar: zayıf kenarları eşikleme, dakika başına normalleştirme, düğüm çıkarma, zaman penceresine bölme, birden fazla grafi katmanlı ağa birleştirme ve null model üretme (rastgele ama aynı derece dağılımlı ağ).

**Metrik kütüphanesi:** Her metrik bir graf alıp düğüm, kenar veya graf düzeyinde bir sonuç dönen saf bir fonksiyondur. Hangi graf türleriyle çalıştığını beyan eder.

- **Düğüm düzeyi:** derece, PageRank (iki yönlü), Personalized PageRank, HITS (hub ve authority), betweenness, flow centrality, closeness, eigenvector, Katz.
- **Düğüm çifti:** SimRank, Jaccard, Adamic-Adar, ortak komşu.
- **Graf düzeyi:** yoğunluk, kümelenme, global verimlilik, cebirsel bağlantılılık, en büyük özdeğer, merkeziyet dağılımının Gini katsayısı, motif frekansları.
- **Topluluk:** Louvain ve Leiden.
- **Gömme (embedding):** Node2Vec ve GraphWave. Klasik yöntemleri karşılaştırmak için temel model olarak kullanılır.

Prototipte NetworkX kullanılır. Pahalı hesaplar (büyük graflarda SimRank, binlerce oyuncu için PageRank) seyrek matris tabanlı özel uygulamalara veya igraph'a taşınır. Metriğin arayüzü değişmediği için bu geçiş üst katmanları etkilemez.

## Analiz motorları

Motorlar futbol sorularını cevaplar. Hepsi graf katmanını ve metrik kütüphanesini kullanır, birbirlerini yalnızca sözleşmeleri üzerinden çağırır. Bağımlılık sırası sabittir: Rol → Vazgeçilmezlik ve Benzerlik → Uyum → Transfer önerisi.

**1. Rol Parmak İzi (RoleProfile)** — *"Bu oyuncu takımda ne iş görüyor?"* Her oyuncu için fazlara ayrılmış, sabit yapılı bir profil üretir. Hücumda bölge dağılımı, PageRank, hub/authority, köprülük (betweenness), en güçlü bağlantıları ve dahil olduğu üçgen motifleri yer alır. Savunmada pres zinciri ve örtme ağındaki yeri yer alır. Profil, diğer tüm motorların ortak dilidir.

**2. Vazgeçilmezlik (Irreplaceability)** — *"Giderse ne bozulur?"* Oyuncuyu her fazın ağından çıkarır ve takım metriklerindeki düşüşü ölçer (simüle edilmiş etki). Oyuncunun gerçekten sakat veya cezalı olduğu maçlarda ağın nasıl değiştiğini de ölçer (gözlenen etki). Rakip gücü ve iç saha etkisi kontrol edilir. İkisini yan yana sunar. Simülasyonun gerçeği ne kadar tahmin ettiği de ürünün güven göstergesidir.

**3. Benzerlik (Similarity)** — *"Ona en çok kim benziyor?"* PlayerZoneGraph üzerinde SimRank ve Personalized PageRank ile, oyuncunun rolüne en yakın oyuncuları kadro içinden ve tüm ligden sıralar. Node2Vec ve klasik istatistik vektörü karşılaştırma için temel modeldir. Benzerlik faz faz hesaplanır: bir aday hücum rolünde %90, savunma rolünde %40 benzer olabilir.

**4. Uyum (Fit)** — *"Bu aday bizim boşluğumuza oturur mu?"* Ürünün ayırt edici motoru. Hedef takımın ağından giden oyuncu çıkarılır. Adayın eski takımındaki bölge ve bağlantı alışkanlıkları, hedef kadroda o bölgelerde oynayan oyunculara eşlenerek boşluğa yerleştirilir. Sonuç: ağın ne kadar toparlandığı (toparlanma oranı), hangi bağlantıların kurulduğu ve hangilerinin kopuk kaldığı. Aynı motor kadro içi yedek için de çalışır.

**5. İkili ve Üçlü Uyum (Synergy)** — *"Hangi oyuncular birlikte iyi çalışıyor?"* Hücumda kenar ağırlıkları ve motifler, savunmada pres zinciri ve örtme kenarları üzerinden oyuncu çiftlerine ve üçlülerine skor verir. Diziliş ve kadro seçimi için kullanılır. Uyum motoru da adayın kimlerle sinerji kuracağını tahmin ederken bunu kullanır (link prediction).

**6. Rakip Analizi (OpponentVulnerability)** — *"Rakibin ağını nasıl dağıtırız?"* Aynı motorları rakibe uygular: rakip ağının hub'ı kim, hangi düğüm presle kesilirse top akışı en çok düşer, savunmalarında örtme boşluğu nerede.

**7. Maç İçi Dinamik (Temporal)** — *"Gol ve oyuncu değişikliğinden sonra ne değişti?"* Kayan zaman pencereleriyle ağ dizisi üretir, değişim noktalarını bulur ve oyuncu değişikliklerinin önce/sonra etkisini ölçer.

**8. Pazar Katmanı (Market)** — *"Adayın geldiği ortam bizimkine ne kadar yakın?"* ClubTransferNetwork ve ClubStyleNetwork'ü birleştiren iki katmanlı kulüp ağı. Adayın kulübü stil olarak hedef kulübe ne kadar yakınsa uyum riski o kadar düşük sayılır. Piyasa değeri ve yaş filtreleri de burada uygulanır.

**Transfer önerisi (Recommendation)** motor değil, bir **orkestrasyon**dur. Benzerlik, Uyum ve Pazar sonuçlarını alır, kulübün ağırlıklarıyla birleştirir ve her aday için açıklamalı bir sıralama üretir. Örnek: "Sol kanat üçgenini %85 onarıyor, savunma örtmesi zayıf, benzer stildeki bir kulüpten geliyor." Kendi içinde hesap yapmaz, bu yüzden motorlar değişse de bozulmaz.

## Doğrulama ve deney altyapısı

Bir kulübün bu ürüne güvenmesinin tek yolu, önerilerin geçmişte doğru çıktığını göstermektir. Bu yüzden doğrulama bir yan iş değil, motorlarla eşit düzeyde ayrı bir modüldür. Her motor sürümü bu testlerden geçmeden yayına alınmaz.

**Geriye dönük test düzeneği (backtest harness):** Belirli bir tarihi "bugün" sayar, sistemi yalnızca o tarihe kadarki veriyle çalıştırır ve sonraki gerçeklerle karşılaştırır. Gelecekten veri sızıntısını engellemek için tarih kesmesi kanonik veri katmanında uygulanır.

| Test | Neyi doğrular | Ölçüt |
| --- | --- | --- |
| Simülasyon ve gerçek | Vazgeçilmezlik simülasyonu, gerçek yokluk maçlarındaki ağ değişimini tahmin ediyor mu? | Spearman korelasyonu |
| Teknik direktör yedeği | Oyuncu yokken hocanın gerçekte oynattığı isim bizim kadro içi sıralamamızda kaçıncı? | Hit@k, MRR |
| Kendi kendini bulma | Sezonun ilk yarısındaki oyuncu, ikinci yarıdaki kendisini ilk k içinde buluyor mu? | Hit@k |
| Transfer geriye dönük testi | Ayrılan oyuncunun yerine gelen isim önerilerimizde kaçıncı? Gelen oyuncunun sonraki performansı uyum skoruyla ilişkili mi? | Sıra, korelasyon |
| Null model | Bulunan yapı rastgele ağdan farklı mı? | Z-skoru |

**Deney kaydı:** Her çalışma; veri versiyonu, motor versiyonu, parametreler ve sonuçlarla birlikte kaydedilir (MLflow veya benzeri). Böylece "SimRank'in bu parametresi Hit@10'u artırdı mı?" sorusu tahminle değil kayıtla cevaplanır.

**Vaka çalışması üretici:** Geriye dönük testler aynı zamanda pazarlama içeriğidir. Bu modül, gerçek bir transfer için "sistem o gün ne derdi" raporunu otomatik üretir.

## Altyapı: depolama, hesaplama, API ve arayüz

Altyapı başta basit tutulur ve yalnızca ölçek gerçekten gerektirdiğinde büyütülür. Çekirdek saf olduğu için altyapı değişimi iş mantığına dokunmaz.

**Depolama katmanları:**

| Katman | İçerik | Başlangıç | Büyüyünce |
| --- | --- | --- | --- |
| Ham (raw) | Sağlayıcıdan gelen dosyalar, değiştirilmeden | Yerel disk / S3 uyumlu nesne deposu | Aynı |
| Kanonik | Kanonik model tabloları | Parquet + DuckDB | Aynı (analitik sorgular için DuckDB kalır) |
| Graf | Kurulmuş graflar ve üst veri kartları | Parquet kenar listeleri | Aynı; graf veritabanı yalnızca gerçek ihtiyaçta |
| Sonuç | Metrik, profil, benzerlik ve uyum çıktıları | MongoDB | MongoDB |
| Uygulama | Kullanıcılar, kulüpler, kayıtlı aramalar, raporlar | MongoDB | MongoDB |

Veritabanı seçiminin gerekçesi: `docs/adr/0001-veritabani-secimi.md`. Her katman bir öncekinden yeniden üretilebilir. Ham veri tek gerçek kaynaktır. Sonuçlar (veri versiyonu, motor versiyonu, parametre) anahtarıyla önbelleğe alınır.

**Hesaplama:** İki çalışma biçimi var.

- **Toplu (batch):** Yeni maç verisi geldiğinde kanonikleştirme, zenginleştirme, graf kurma ve temel metrikler otomatik çalışır. Bir iş akışı düzenleyicisiyle (Dagster veya Prefect) yönetilir. Her adım bağımsız ve tekrar çalıştırılabilirdir.
- **İsteğe bağlı (on-demand):** Analistin "bu oyuncu giderse ne olur" veya "bu adayı yerleştir" gibi senaryo sorguları. Önceden hesaplanmış graflar üzerinde hızlı çalışır. Uzun sürenler bir iş kuyruğuna atılır.

**API:** FastAPI ile sürümlenmiş bir REST API (`/v1/...`). API yalnızca bir kapıdır, içinde iş mantığı yoktur, servis katmanını çağırır. Arayüz, dış entegrasyonlar ve gelecekteki müşteri sistemleri aynı API'yi kullanır.

**Arayüz:** Web paneli (React + TypeScript), baştan mobil uyumlu (mobile-first). İleride React Native mobil uygulama eklenecek; bu yüzden API istemcisi, tipler, veri hook'ları ve iş mantığı DOM'a bağlı olmayan ortak paketlerde (`frontend/packages/`) durur, uygulamalar yalnızca ekran ve stil içerir. Ana ekranlar: takım ağı (hücum, savunma, geçiş sekmeleri, saha üzerinde), oyuncu rol kartı, "giderse ne olur" senaryo ekranı, aday listesi ve yan yana karşılaştırma, rakip raporu. Raporlar PDF olarak dışa aktarılabilir, çünkü teknik ekipler sunumla çalışır.

**Çok kiracılık ve lisans izolasyonu:**

- Her kulüp ayrı bir kiracıdır. Ham, kanonik ve sonuç verisi kiracı kimliğiyle ayrılır. Başlangıçta MongoDB'de her belgede `tenant_id` alanı ve dosya deposunda kiracı başına ayrı klasör, büyük müşteriler için ayrı kurulum seçeneği vardır.
- Her veri setinin lisans etiketi vardır (kaynak, kullanım hakkı, atıf zorunluluğu). Bir sonuç, girdi verilerinin lisans kısıtlarını miras alır. Bir kulübün lisanslı verisinden üretilen sonuç başka bir kiracıya asla görünmez.
- Ortak referans verisi (açık veri setleri, kulüp ve oyuncu kimlikleri) ayrı bir paylaşılan alanda tutulur.
- Yetkilendirme rol tabanlıdır: analist, scout, teknik ekip, yönetici.

## Kod organizasyonu

Tek bir depo (monorepo) içinde, her katman ayrı bir Python paketidir. Paketler arası izinli importlar bir araçla (`import-linter`) denetlenir. Kural ihlal edilirse CI kırmızı yanar. Çorbayı önleyen asıl mekanizma budur: kural sadece yazılı değil, otomatik olarak uygulanır.

```text
netfootball/
├── backend/
│   ├── packages/             # Python katmanları (her biri ayrı paket)
│   │   ├── nf_core/          # kanonik model, sözleşmeler, registry, ortak tipler (hiçbir pakete bağımlı değil)
│   │   ├── nf_adapters/      # wyscout/, statsbomb/, opta/, skillcorner/, transfermarkt/  → nf_core
│   │   ├── nf_enrich/        # fazlar, bölgeler, xT, VAEP  → nf_core
│   │   ├── nf_graph/         # builders/, transforms/, metrics/  → nf_core
│   │   ├── nf_engines/       # role/, irreplaceability/, similarity/, fit/, synergy/,
│   │   │                     # opponent/, temporal/, market/  → nf_graph, nf_core
│   │   ├── nf_services/      # recommendation, senaryo sorguları, raporlar  → nf_engines
│   │   ├── nf_validation/    # backtest, deney kaydı, vaka çalışması  → nf_engines
│   │   ├── nf_storage/       # depo uygulamaları (DuckDB, MongoDB, S3)  → nf_core
│   │   └── nf_pipelines/     # iş akışları  → hepsini birleştirir
│   └── api/                  # FastAPI, yalnızca nf_services'i çağırır
├── frontend/
│   ├── web/                  # React paneli (yalnızca ekran + stil), frontend/packages üzerinden API'yi çağırır
│   └── packages/             # web ve mobilin ortak TypeScript kodu (DOM'a bağımlı değil)
│       ├── api-client/       # API çağrıları, tipli istemci
│       ├── domain/           # tipler, veri hook'ları, iş mantığı
│       └── design-tokens/    # renk, boşluk, tipografi değerleri (web ve RN ortak)
├── mobile/                   # ileride React Native; aynı frontend/packages'ı kullanır
├── docs/adr/                 # mimari karar kayıtları
├── docs/plans/               # uygulama planları
└── tests/                    # paket dışı entegrasyon testleri
```

**Eklenti kaydı:** Yeni bir graf kurucu, metrik veya motor, ilgili klasöre bir dosya eklenip bir dekoratörle kaydedilir (örneğin `@register_builder("cover_network", requires={"freeze_frames"})`). Başka hiçbir dosyaya dokunulmaz.

**Test stratejisi:**

- **Metrik testleri:** Her metrik, sonucu elle bilinen küçük oyuncak graflar üzerinde test edilir (örneğin yıldız grafta merkezin PageRank'i en yüksek olmalı).
- **Adaptör sözleşme testleri:** Her adaptör, aynı örnek maçı kanonik modele çevirdiğinde ortak beklentileri sağlamalı (aksiyon sayısı, koordinat aralığı, kadro tutarlılığı).
- **Altın veri seti (golden dataset):** Birkaç sabit maç için uçtan uca çıktılar saklıdır. Bir değişiklik bu çıktıları beklenmedik şekilde değiştirirse test uyarır.
- **Doğrulama testleri:** Bölüm 7'deki geriye dönük test ölçütleri belirlenen eşiğin altına düşerse motor sürümü yayınlanmaz.

**Araçlar:** Python 3.12, `uv` ile paket yönetimi, `ruff` ve `mypy` (sıkı mod), `pytest`, GitHub Actions, Docker. Frontend: TypeScript, `pnpm` workspaces, Vite.

## Adım adım yol haritası

Sekiz faz var. Her faz çalışan ve test edilmiş bir parça bırakır, bir sonraki faz onun üstüne kurulur. Bir fazın çıkış koşulu sağlanmadan sonrakine geçilmez. MVP Faz 4'ün sonunda hazır olur. Faz 5'ten sonrası ürünleştirme ve genişletmedir.

1. **Faz 0 — Temel:** Monorepo iskeleti, `nf_core` (kanonik model, sözleşmeler, registry), CI ve import kuralları, Wyscout açık veri adaptörü, faz etiketleme.
   - *Çıkış:* Bir ligin 2017/18 sezonu kanonik modele yüklü, adaptör sözleşme testleri geçiyor.
2. **Faz 1 — Graf çekirdeği:** PassNetwork, PlayerZoneGraph, DefensiveChainNetwork, graf dönüşümleri, metrik kütüphanesi, xT/VAEP zenginleştirme.
   - *Çıkış:* Tüm metrikler oyuncak graf testlerinden geçiyor; 20 takımın hücum ve pres ağları sahada çizilebiliyor.
3. **Faz 2 — Rol ve benzerlik:** Rol Parmak İzi ve Benzerlik motorları (SimRank, Personalized PageRank; temel model olarak Node2Vec ve istatistik vektörü).
   - *Çıkış:* "Kendi kendini bulma" testinde SimRank, temel modellerden iyi veya eşit sonuç veriyor.
4. **Faz 3 — Vazgeçilmezlik ve doğrulama altyapısı:** Vazgeçilmezlik motoru, geriye dönük test düzeneği, deney kaydı.
   - *Çıkış:* Simüle ve gerçek yokluk etkisi korelasyonu raporlanıyor; teknik direktör yedeği Hit@k ölçülüyor.
5. **Faz 4 — Uyum, pazar ve öneri (MVP):** Uyum motoru (yerleştirme), temel ikili uyum, Transfermarkt adaptörü, iki katmanlı kulüp ağı, öneri orkestrasyonu, vaka çalışması üretici.
   - *Çıkış:* Transfer geriye dönük testi tamamlandı; 3–5 gerçek transfer için yayınlanabilir vaka çalışması hazır.
6. **Faz 5 — Ürünleştirme:** Depolama katmanları, iş akışları, API, web paneli, çok kiracılık, lisans etiketleri, ticari veri sağlayıcı adaptörleri.
   - *Çıkış:* Bir pilot kulüp kendi lisanslı verisini yükleyip paneli kullanabiliyor.
7. **Faz 6 — Savunma derinliği:** 360 ve takip verisi adaptörleri, CoverNetwork, MarkingBipartite, savunma uyumu ve savunma vazgeçilmezliği.
   - *Çıkış:* Uyum skoru savunma fazını da içeriyor; açık takip verisinde pilot analiz yapıldı.
8. **Faz 7 — Haftalık kullanım:** Rakip analizi, maç içi dinamik, tam sinerji motoru, otomatik maç sonrası raporu.
   - *Çıkış:* Kulüp her hafta rakip raporunu panelden alıyor.

**Açık sorular:** Veri lisanslarının ticari kullanım koşulları bir hukukçuyla netleştirilmeli. Pilot kulübün hangi veri sağlayıcısını kullandığı, Faz 5'teki ilk ticari adaptörü belirler.
