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

## Sonuçlar (2026-12-06) — UYGULANDI, kural üç fazda geçti

**Önceden konan kural** (`validate_cross_league`, `data/out/validation/faz5i/`; ilk 5 komşuda
sorguyla aynı ince mevki payı, birleşik maçlardan; 914 uygun aday):

| Faz | Lig içi | Diğer ligler | Fark | Rastgele tabanı | Karar |
| --- | ---: | ---: | ---: | ---: | --- |
| Hücum | 0.789 | 0.796 | +0.006 | 0.19 | geçti |
| Savunma | 0.694 | 0.711 | +0.018 | 0.19 | geçti |
| Duran top | 0.739 | 0.743 | +0.004 | 0.19 | geçti |

Kaba mevkide (bilgi) de aynı tablo: 0.837/0.838, 0.774/0.783, 0.828/0.834 (taban 0.36). Diğer
ligler listesi rol tutarlılığında lig içi listeden ayırt edilemiyor; Faz 5h ek teşhisiyle
(havuza göre ayarlı isabet aynı, lig yanlılığı +3,5 puan) birlikte ürüne girdi. Hiçbir faz
gizlenmediği için plandaki "doğrulanmadı" dalı uygulanmadı (ölü kod olurdu).

Uygulanan: `build_profiles` → `similar_other_leagues` (2775 satır = 914 oyuncu + 11 lig
değiştiren ek satır, × 3 faz; hepsinde tam 10 aday, motor değişmedi, filtre pipeline'da);
`nf_validation.cross_league` + `validate_cross_league`; `SimilarityService.
player_similar_other_leagues`, `GET /v1/players/{id}/similar/other-leagues`, API 0.7.0;
`api-client.playerSimilarOtherLeagues`, `domain.otherLeaguesView` / `OTHER_LEAGUES_CHECK` /
`usePlayerSimilarOtherLeagues`; web: "Benzer roller" paneli iki grup ("Kendi liginde",
"Diğer liglerde"; her birinin güven rozeti, satırda "takım · ülke"). Atlas'a yayınlandı
(2775 belge), canlı API (Atlas) doğrulandı.

Örnekler (hücum, ilk 4): Kimmich → Janmaat, A. Valencia, Cédric, Carvajal (sağ bek rolü);
Kanté → Radoja, Rudy, Boateng, Casemiro; Aubameyang Arsenal'den → Calleri, Ben Yedder, Muriel,
Volland; Dortmund'dan → Calleri, Gabriel Jesus, Ben Yedder, Firmino.

Doğrulama: Python testleri + `-m real_data`, ruff, mypy, lint-imports (10/10), JS testleri
(design-tokens 10, api-client 6, domain 33, web 17), tip, derleme; 390 px koyu + 1440 px açık
ekran görüntüsü (Aubameyang Arsenal / Dortmund, Kimmich savunma): yatay taşma yok.

Açık kararlar:
- Güven eşikleri lig içiyle aynı (0.75 / 0.60), isabet ölçütü havuza göre ayarlı (Hit@30);
  savunma iki listede de "zayıf".
- Birleşik havuzda lig değiştiren oyuncu tek örnek (tüm dakikaları); aday tarafında ligi en çok
  dakika aldığı takımın ligi.
- Sonraki dilim önerisi: pilot öncesi sertleştirme (kimlik doğrulama yöntemi, CORS kökleri,
  Atlas ağ kısıtı 0.0.0.0/0) — kullanıcı kararı ve Atlas konsolu gerekiyor.
