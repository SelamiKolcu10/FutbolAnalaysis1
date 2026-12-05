# Faz 5i — "Diğer liglerde benzer roller" (dal `faz5i-ligler-arasi-benzer`, `main`'den)

Kullanıcı onayı (2026-12-06): Faz 5h ek teşhisindeki açık karar ("ligler arası liste eklensin
mi?") onaylandı. Gerekçe: birleşik havuzda isabet düşüşü yalnız havuz büyüklüğünden (havuz Hit@30
0.782 ≈ lig içi Hit@10 0.794), kendi lig fazlası yalnız +3,5 puan. Faz 0–5h dalları `main`'e
birleştirildi ve gönderildi; bu dal `main`'den açıldı.

## Kararlar (önerilen varsayılanlar)

- **Liste:** üç ligin birleşik havuzunda faz başına tek SimRank matrisi (≥ 900 dk, kaleci hariç);
  sorgu oyuncusunun **kendi ligindeki adaylar çıkarılır**, kalanların ilk 10'u, sıra 1'den
  yeniden numaralanır. Motor değişmez (filtre pipeline'da). Ekranda ilk 5.
- **Satır şeması `similar` ile aynı** (`SimilarOut`); `competition_id` = görüntülenen (dışlanan)
  lig. Sezon içinde lig değiştiren oyuncu (Aubameyang, Coutinho) her ligi için ayrı satır alır;
  birleşik havuzda tek örnektir (tüm dakikaları), istemci seçili takımın ligini seçer.
- **Koleksiyon `similar_other_leagues`**, `build_profiles` her koşuda yazar (tek lig verilirse
  boş: eski satır kalmasın).
- **API:** `GET /v1/players/{id}/similar/other-leagues` → `list[SimilarOut]`, uygun değilse boş.
  API 0.7.0.
- **Ekran:** "Benzer roller" panelinde lig içi listenin altında "Diğer liglerde" alt listesi:
  sıra, ad, takım, lig (ülke). Güven düzeyi havuz büyüklüğüne göre ayarlı isabetten (birleşik
  havuz Hit@30; havuz lig içinin ≈ 3 katı): hücum 0.78 iyi, duran top 0.73 orta, savunma 0.51
  zayıf (eşikler Faz 5h ile aynı: 0.75 / 0.60).

## Önceden konan kural (veri görülmeden, 2026-12-06)

Ölçüt: ilk 5 komşuda sorguyla **aynı ince mevki** (DF-C, DF-W, MD-C, MD-W, FW-C, FW-W;
`PlayerSummary.fine_position`, birleşik maçlar) payı, sorgular üzerinden ortalama. Faz başına:

- `A_lig` = lig içi listeler (`similar`), `A_diğer` = diğer ligler listeleri
  (`similar_other_leagues`); rastgele tabanı = diğer liglerdeki uygun adaylar arasında aynı ince
  mevki payı (bilgi için).
- Faz **geçer** ⇔ `A_diğer ≥ A_lig − 0.05`. Hücum geçmezse liste ürüne girmez (koleksiyon kalır,
  sonuç raporlanır). Geçmeyen başka bir faz ekranda "bu fazda ligler arası karşılaştırma
  doğrulanmadı" der, liste gösterilmez.
- Kural veri görüldükten sonra değiştirilmez.

## Görevler

1. `build_profiles`: `other_league_rows` (birleşik havuz, kendi ligi dışı ilk 10) +
   `similar_other_leagues` yazımı (+ testler).
2. `nf_validation`: ince mevki uyumu (`position_agreement`) + `validate_cross_league` iş akışı
   (+ testler); kural koşusu.
3. `SimilarityService.player_similar_other_leagues` + API 0.7.0 + OpenAPI (+ testler).
4. `api-client` tip üretimi + `playerSimilarOtherLeagues`; `domain`: hook ve görünüm (+ testler).
5. `apps/web`: "Diğer liglerde" alt listesi (+ test).
6. Üret, Atlas'a yayınla, canlı API; doğrulama ve 390/1440 px ekran görüntüsü. Sonuçlar.
