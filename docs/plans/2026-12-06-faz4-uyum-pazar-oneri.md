# Faz 4 — Uyum, Pazar ve Öneri (MVP) (dal `faz4-uyum-oneri`, `faz3-vazgecilmezlik`'ten)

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
3. **Gerçek "boşluk".** Ayrılan oyuncu = kesmeden önce takımda ≥ 450 dk oynamış ve kesmeden sonra
   takımda hiç oynamamış oyuncu. Sorgu = (takım, ayrılan oyuncu); gerçek = o takıma o pencerede
   gelen oyuncular; ölçüt = gelenlerin öneri listesindeki en iyi sırası. Ayrılanı olmayan
   gelenler için boşluk = gelenin kesme öncesi rolüne en yakın düzenli oyuncu (yalnızca kesme
   öncesi veri).
4. **Uyum skoru.** Takımın faz grubu pas ağı maç başı orana çevrilir. Ayrılan çıkarılır, aday
   eski takımındaki 90 dk başı pas bağlantılarıyla eklenir: eski takım arkadaşı x, hedef kadroda
   bölge rolü en yakın oyuncuya eşlenir (aynı oyuncu hedefte de varsa kendisine). Toparlanma
   oranı = (M(T − d + c) − M(T − d)) / (M(T) − M(T − d)), Faz 3'ün 4 takım metriğiyle; skor =
   [0, 1.5]'e kırpılmış oranların ortalaması. Kopuk bağlantı = d'nin en güçlü bağlantılarından c'nin
   ağırlığın yarısına ulaşamadıkları.
5. **Öneri ağırlıkları** (kulüp değiştirebilir): benzerlik 0.4, uyum 0.4, pazar 0.2. Bileşenler
   aday havuzu içinde yüzdelik dilime çevrilip toplanır (skorlar kalibre değil, Faz 2 bulgu 4).

## Görevler

- [ ] 1. `nf_core`: `Transfer`, `MarketValue` modelleri; `nf_storage` tabloları
- [ ] 2. `nf_adapters/transfermarkt`: CSV okuyucu + Wyscout kimlik eşleme (ad + doğum tarihi)
- [ ] 3. `nf_engines/market`: gözlenen transferler (MatchData'dan), kulüp stil vektörü, iki katmanlı kulüp ağı (`club_style`, `club_transfer` kurucuları), Market motoru
- [ ] 4. `nf_engines/fit`: Uyum motoru (yerleştirme, toparlanma, kurulan/kopuk bağlantılar); kadro içi yedek de
- [ ] 5. `nf_engines/synergy`: temel ikili uyum (ortak dakika başı paslaşma + üçgen)
- [ ] 6. `nf_engines/recommendation`: orkestrasyon (benzerlik → uyum → pazar, ağırlıklar, açıklama)
- [ ] 7. `nf_validation/transfer_backtest.py`: sıra (Hit@k, MRR, yüzdelik) + uyum ↔ sonraki performans Spearman
- [ ] 8. `nf_pipelines`: `validate_transfers` (+ deney kaydı), `case_study` (Markdown + saha çizimi)
- [ ] 9. Gerçek veride çalıştır; 3–5 vaka çalışması; sonuçları buraya yaz

## Riskler

- Devre arası transfer sayısı az (~20–30) → backtest istatistikleri geniş aralıklı olacak.
- Transfer kararı yalnızca rol değil; fiyat, yaş, sakatlık, menajer gibi gözlenmeyen etkenler
  var. Sıralamanın orta düzeyde çıkması beklenen bir sonuç.
- Benzerlik skorları kalibre değil; vaka çalışmalarında yüzde yerine sıra/yüzdelik kullanılır.
