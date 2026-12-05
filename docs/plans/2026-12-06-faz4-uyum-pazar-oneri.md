# Faz 4 — Uyum, Pazar ve Öneri (MVP) (UYGULANDI — 2026-12-06, dal `faz4-uyum-oneri`, `faz3-vazgecilmezlik`'ten)

> Kullanıcı: "Faz 3 ve Faz 4'ü de aynı şekilde başla ve yap" (2026-12-06). Kurallar aynı: görev
> başına commit, push yok, takılırsam makul varsayılan + not.
> Mimari: `docs/mimari.md` → 4. Fit, 5. Synergy, 8. Market, Recommendation, vaka çalışması.

**Çıkış koşulu (mimari):** Transfer geriye dönük testi tamamlandı; 3–5 gerçek transfer için
yayınlanabilir vaka çalışması hazır.

## Veri durumu ve kararlar (önerilen varsayılanlar uygulandı)

1. **Transfermarkt verisi indirilemedi.** Açık veri seti (dcaribou/transfermarkt-datasets, CC0)
   `pub-…r2.dev` üzerinde; bu ağdan TLS bağlantısı kurulamıyor (curl hata 35), Kaggle kopyası
   oturum istiyor. Varsayılan: adaptör, veri setinin belgelenmiş CSV şemasına (players,
   transfers, player_valuations, clubs) göre yazılır ve fikstürlerle test edilir. Dosyalar
   `data/raw/transfermarkt/` altına konunca kanonik katmana yüklenir. O zamana kadar:
   - transferler, Wyscout'ta sezon içinde takım değiştiren oyunculardan türetilir;
   - yaş, Wyscout doğum tarihinden; piyasa değeri filtresi veri yoksa uygulanmaz.
2. **Transfer backtest kapsamı.** Tek sezon (2017/18) var → yalnızca devre arası transferleri
   test edilebilir. Gelen oyuncu: takımına ilk maçından önce başka takımda ≥ 450 dk oynamış.
   Kesme = yeni takımdaki ilk maçın başlama saati. Yüklü ligler: İngiltere, Almanya, İspanya.
3. **Gerçek "boşluk" — iki çerçeve** (uygulama sırasında revize edildi, bkz. Sonuçlar).
   Ayrılan = kesmeden önce takımda ≥ 450 dk oynamış, sonra hiç oynamamış oyuncu.
   - *Ayrılanın yerine* (mimarideki soru): sorgu = (takım, ayrılan); gerçek = o takıma gelenler.
   - *Mevki ihtiyacı*: kulüp aradığı mevkiyi bilir; boşluk = o mevkiden ayrılan, yoksa o mevkide
     en çok dakika alan oyuncu. Gelen oyuncunun kimliği kullanılmaz (sızıntı yok).
4. **Uyum skoru.** Takımın faz grubu pas ağı maç başı orana çevrilir. Ayrılan çıkarılır, aday
   eski takımındaki 90 dk başı pas bağlantılarıyla eklenir: eski takım arkadaşı x, hedef kadroda
   bölge rolü en yakın oyuncuya eşlenir (aynı oyuncu hedefte de varsa kendisine). Toparlanma
   oranı = (M(T − d + c) − M(T − d)) / (M(T) − M(T − d)), Faz 3'ün 4 takım metriğiyle; yalnızca
   giden çıkınca ≥ %2 düşen metriklerde; skor = [0, 1]'e kırpılmış oranların ortalaması. Ağ
   çekirdek kadroyla (≥ 270 dk) kurulur; aday gidenin dakika payıyla oynar. Kopuk bağlantı = d'nin en güçlü bağlantılarından c'nin
   ağırlığın yarısına ulaşamadıkları.
5. **Öneri ağırlıkları** (kulüp değiştirebilir): benzerlik 0.4, uyum 0.4, pazar 0.2. Bileşenler
   aday havuzu içinde yüzdelik dilime çevrilip toplanır (skorlar kalibre değil, Faz 2 bulgu 4).

## Görevler

- [x] 1. `nf_core`: `Transfer`, `MarketValue` modelleri; `nf_storage` tabloları
- [x] 2. `nf_adapters/transfermarkt`: CSV okuyucu + Wyscout kimlik eşleme (ad + doğum tarihi)
- [x] 3. `nf_engines/market`: gözlenen transferler (MatchData'dan), kulüp stil vektörü, iki katmanlı kulüp ağı (`club_style`, `club_transfer` kurucuları), Market motoru
- [x] 4. `nf_engines/fit`: Uyum motoru (yerleştirme, toparlanma, kurulan/kopuk bağlantılar); kadro içi yedek de
- [x] 5. `nf_engines/synergy`: temel ikili uyum (ortak dakika başı paslaşma + üçgen)
- [x] 6. `nf_engines/recommendation`: orkestrasyon (benzerlik → uyum → pazar, ağırlıklar, açıklama)
- [x] 7. `nf_validation/transfer_backtest.py`: sıra (Hit@k, MRR, yüzdelik) + uyum ↔ sonraki performans Spearman
- [x] 8. `nf_pipelines`: `validate_transfers` (+ deney kaydı), `case_study` (Markdown + saha çizimi)
- [x] 9. Gerçek veride çalıştır; 3–5 vaka çalışması; sonuçları buraya yaz

## Riskler

- Devre arası transfer sayısı az (~20–30) → backtest istatistikleri geniş aralıklı olacak.
- Transfer kararı yalnızca rol değil; fiyat, yaş, sakatlık, menajer gibi gözlenmeyen etkenler
  var. Sıralamanın orta düzeyde çıkması beklenen bir sonuç.
- Benzerlik skorları kalibre değil; vaka çalışmalarında yüzde yerine sıra/yüzdelik kullanılır.

## Sonuçlar (2026-12-06)

### Uygulanan

| Görev | Nerede |
| --- | --- |
| Modeller, depo | `nf_core/models/market.py` (`Transfer`, `MarketValue`), `nf_storage` tabloları `transfers`, `market_values` |
| Transfermarkt adaptörü | `nf_adapters/transfermarkt/` (CSV okuyucu, kimlik eşleme), `nf_pipelines.load_transfermarkt` |
| Kulüp ağı, Market | `nf_graph/builders/club_style.py`, `club_transfer.py`; `nf_engines/market/` |
| Fit | `nf_engines/fit/` (`fit`, `placement`) |
| Synergy (temel) | `nf_engines/synergy/` |
| Öneri | `nf_engines/recommendation/`; toplu benzerlik `similar_players_many` |
| Transfer backtest | `nf_validation/transfer_backtest.py`; `uv run python -m nf_pipelines.validate_transfers` |
| Vaka çalışması | `uv run python -m nf_pipelines.case_study --player "<ad>"` → `data/out/case_studies/<oyuncu>/` |

### Transfer geriye dönük testi (kesme 2018-01-01; İngiltere, Almanya, İspanya)

26 devre arası transferi (gelen oyuncu, öncesinde başka takımda ≥ 450 dk). Havuz: aynı mevki,
hedef takım dışı (~170 forvet, ~330 orta saha/defans). Kısa liste 40.

| Çerçeve | Ölçüt | Hit@10 | Hit@40 | MRR | Medyan yüzdelik |
| --- | --- | ---: | ---: | ---: | ---: |
| Ayrılanın yerine (17 sorgu) | Öneri | 0.059 | 0.118 | 0.008 | — |
| | Benzerlik | 0.000 | 0.118 | 0.010 | 0.605 |
| | Rastgele | 0.040 | 0.161 | — | 0.500 |
| Mevki ihtiyacı (26 sorgu) | Öneri | 0.038 | 0.231 | 0.013 | — |
| | Benzerlik | 0.077 | 0.231 | 0.024 | **0.363** |
| | Rastgele | 0.042 | 0.168 | — | 0.500 |

Uyum skoru ↔ sonraki performans (26 gelen): Spearman dakika payıyla −0.06, göreli PageRank'le
+0.14 (ikisi de anlamsız). Boşluğa benzerlik ↔ performans: −0.19 / −0.32.

**Çıkış koşulu 1 (transfer backtest tamamlandı): sağlandı — sonuç olumsuz.** Sistem gerçek
transferleri rastgeleden belirgin biçimde iyi sıralamıyor; yalnızca mevki ihtiyacı biliniyorken
benzerlik, gerçek transferi havuzun üst %36'sına koyuyor (medyan). Uyum skoru, gelen oyuncunun
sonra ne kadar oynayacağını öngörmüyor.

### Vaka çalışmaları (5)

`data/out/case_studies/<oyuncu>/vaka.md` + `once.png` + `sonra.png` (git'e girmez; komutla yeniden üretilir).

| Transfer | Boşluk | Öneri sırası | Benzerlik sırası / havuz | Uyum | Sonra: dakika payı / PageRank |
| --- | --- | --- | --- | ---: | --- |
| Laporte (Athletic → Man City) | Mangala (ayrıldı) | **9** | 13 / 329 | 0.74 | %67 / 1.56 |
| Aubameyang (Dortmund → Arsenal) | Lacazette | **14** | 8 / 171 | 0.36 | %96 / 1.08 |
| Van Dijk (Southampton → Liverpool) | Matip | yok | 95 / 328 | 0.93 | %99 / 2.00 |
| Coutinho (Liverpool → Barcelona) | Messi | yok | 104 / 171 | 0.88 | %82 / 1.69 |
| Sánchez (Arsenal → Man United) | Lukaku | yok | 157 / 171 | 1.00 | %88 / 1.81 |

**Çıkış koşulu 2 (3–5 vaka): üretildi.** "Yayınlanabilir" hükmü senin: Laporte ve Aubameyang
"sistem o gün ilk 15'te gösterirdi" hikâyesi taşıyor. Van Dijk/Coutinho/Sánchez ise sistemin
neyi kaçırdığını (yıldız profili, rol değişimi) gösteren dürüst karşı örnekler.

### Önemli bulgular

1. **Öneri sırası rastgele düzeyinde; neden?** (a) Transfer kararını fiyat, bonservis,
   menajer, oyuncunun isteği belirliyor; piyasa değeri verisi yok, bu yüzden Griezmann, Hazard gibi
   gerçekçi olmayan adaylar listenin başında. (b) Yalnızca 3 lig var; gelenlerin bir kısmı
   havuzda yok (ör. Mkhitaryan'ın Arsenal'deki "boşluğu" Xhaka olarak belirlendi). (c) Kaba
   mevki (DF/MD/FW) bek ile stoperi, kanat ile santrforu ayırmıyor. (d) Tek sezon: 26 olay,
   istatistik gücü düşük. **Transfermarkt değer filtresi ve ince mevki, en olası iyileştirmeler.**
2. **Ölçüm hataları bulundu ve düzeltildi** (vaka çıktılarını okurken):
   - Fit'te aday 90 dk başı, giden ise takım maçı başı ölçekliydi (gidenin oynamadığı maçlar
     onu sulandırıyordu) → pas hacmi toparlanması %250+ çıkıyordu. Artık aday gidenin dakika
     payıyla oynuyor (regresyon testi var).
   - Toparlanma oranı, giden çıkınca neredeyse değişmeyen metriklerde patlıyordu (%604, %−359) →
     yalnızca ≥ %2 düşen metrikler sayılıyor, skor [0, 1].
   - Birkaç dakikalık yedekler ağı koparıp cebirsel bağlantılılığı sıfırlıyordu → ağ çekirdek
     kadroyla kuruluyor.
   - İlk boşluk seçimi mevkiyi yok sayıyordu (Van Dijk için Coutinho) → mevki önce.
3. **Uyum skoru hâlâ kalibre değil.** Birçok aday 1.00'a dayanıyor (yıldızlar gideni fazlasıyla
   telafi ediyor), bazıları 0.50'de kalıyor (cebirsel bağlantılılık çoğu zaman düşmüyor/onarılamıyor).
   Ürün dilinde sıralama ve onarılan/kopuk bağlantı listesi kullanılmalı, mutlak skor değil.
4. **Transfermarkt verisi bu ağdan indirilemedi** (r2.dev TLS hatası). Adaptör ve yükleme hazır:
   dosyaları `data/raw/transfermarkt/` altına koyup `uv run python -m nf_pipelines.load_transfermarkt`.
   Market motoru değer ve transfer ağını o zaman gerçek veriyle kullanır; şimdilik transfer ağı
   maç verisinden türetiliyor.
5. **Synergy temel düzeyde** (paslaşma + üçgen); öneri açıklamalarında henüz kullanılmıyor.
   Savunma kenarları Faz 6–7'de.
