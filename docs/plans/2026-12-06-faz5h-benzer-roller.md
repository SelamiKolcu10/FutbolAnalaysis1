# Faz 5h — Oyuncu sayfasında "Benzer roller" (dal `faz5h-benzer-roller`, `faz5g-lig-secici`'nden)

Faz 5g'nin önerdiği sonraki dilim (kullanıcı kararı beklenmeden, önerilen varsayılan olarak
seçildi; diğer seçenek olan pilot sertleştirmesi Atlas konsolu ve kimlik doğrulama sağlayıcısı
kararı istiyor). Benzerlik motoru (Faz 2) üç ligde kendi kendini bulma testiyle doğrulandı ama
API'de yok. Transfer önerisi (Faz 4/5f, ≈ rastgele) bu dilime girmez: ekran "kimi almalı" değil,
"kim benzer rol oynuyor" der.

## Kararlar (önerilen varsayılanlar — açık karar olarak listelenir)

- **Yöntem:** SimRank (normalize, Faz 2 varsayılanı), ≥ 900 dk, kaleci hariç, oyuncu başına
  faz grubu başına ilk 10 kaydedilir; ekranda ilk 5. Skor yüzde olarak gösterilmez (Faz 2
  bulgusu 4: kalibre değil), yalnızca sıra.
- **Havuz — önceden konan karar kuralı:** `validate_similarity` üç ligin birleşik havuzunda
  koşulur. Hücum fazında SimRank Hit@10 ≥ 0.60 ve SimRank stats_vector'dan anlamlı kötü değilse
  havuz **üç lig**; değilse havuz **oyuncunun kendi ligi**. Faz başına: birleşik havuzda (ya da
  seçilen havuzda) Hit@10 < 0.40 olan faz ekranda listelenmez, "bu fazda benzerlik güvenilir
  değil" denir.
- **Sonuç koleksiyonu `similar`** (oyuncu × faz grubu; sıralama adlarla, takım kimliğiyle;
  kendi provenance'ı). `build_profiles` içinde, lig döngüsünden sonra.
- **API:** `GET /v1/players/{id}/similar` → faz grubu başına liste; uygun değilse (dakika az,
  kaleci) boş liste (404 değil). API 0.6.0.
- **Ekran:** oyuncu sayfasında seçili faz için "Benzer roller": sıra, ad, takım, lig (ülke),
  rol kartı bağlantısı; altında doğrulama cümlesi (faz başına Hit@10) ve "transfer önerisi
  değildir" notu.

## Görevler

1. `validate_similarity` çoklu lig (`--competition` tekrarlanabilir); birleşik havuz koşusu,
   karar kuralı.
2. `similarity_rows` + `build_profiles` yazımı (+ testler).
3. `SimilarityService` + API 0.6.0 + OpenAPI dışa aktarım (+ testler).
4. `api-client` tip üretimi + `playerSimilar`; `domain`: hook ve görünüm (+ testler).
5. `apps/web`: oyuncu sayfasında "Benzer roller" (+ test).
6. Üret, Atlas'a yayınla, canlı API; doğrulama ve 390/1440 px ekran görüntüsü. Sonuçlar.

## Sonuçlar (2026-12-06) — UYGULANDI, havuz `league`

**Karar kuralı (birleşik havuz, `data/out/validation/pooled/`):** üç lig tek havuzda (380 sorgu,
553 aday) hücum SimRank Hit@10 **0.563 < 0.60** ve SimRank stats_vector'dan anlamlı kötü (MRR
farkı −0.019 [−0.037, −0.002]) → **havuz oyuncunun kendi ligi** (`--similar-pool league`
varsayılan). Lig içi doğrulama yeniden koşuldu (`data/out/validation/faz5h/`), Faz 2 sayılarını
birebir üretti; sorgu ağırlıklı Hit@10 (383 sorgu): hücum 0.794, duran top 0.687, savunma 0.496.
Hiçbir faz 0.40'ın altında değil → üçü de gösteriliyor; güven düzeyi ≥ 0.75 iyi, ≥ 0.60 orta,
altı zayıf (savunma zayıf, notta "temkinli bakın").

| Havuz | Hücum Hit@10 / MRR | Savunma | Duran top |
| --- | --- | --- | --- |
| Lig içi (PL / BL / LL) | 0.812 / 0.780 / 0.787 | 0.489 / 0.523 / 0.482 | 0.647 / 0.716 / 0.702 |
| Üç lig birleşik | 0.563 / 0.306 | 0.255 / 0.124 | 0.476 / 0.236 |

Uygulanan: `validate_similarity` çoklu lig; `similarity_rows`, `similar_results`,
`build_profiles --similar-pool` (`similar` koleksiyonu: 2736 satır = 912 uygun oyuncu × 3 faz,
her biri ilk 10); `SimilarityService`, `GET /v1/players/{id}/similar` (uygun değilse boş liste),
API 0.6.0; `api-client.playerSimilar`, `domain.similarView` / `SIMILARITY_CHECK` /
`usePlayerSimilar`; web `SimilarPanel` (oyuncu sayfası, seçili faz, ilk 5, takım adı, güven
etiketi, doğrulama notu, "transfer önerisi değildir"). Atlas'a yayınlandı, canlı API doğrulandı.

**Hata bulundu ve düzeltildi (koşu sırasında):** lig havuzunda sezon içinde lig değiştiren ve iki
ligde de ≥ 900 dk oynayan oyuncular (Aubameyang: Dortmund → Arsenal; Coutinho: Liverpool →
Barcelona) aynı faz için iki satır alıyordu; istemci rastgele birini gösterecekti. Satıra havuzun
ligi (`competition_id`) eklendi; oyuncu sayfası seçili takımın ligindeki sıralamayı gösteriyor
(Arsenal sayfasında J. King, Welbeck, Gabriel Jesus…; Dortmund sayfasında Terodde, Lewandowski…).
Kontrol: tekrar eden satır 0, 27360 adayın tamamı sorgunun liginde.

Örnek (hücum, ilk 5): Kanté → Xhaka, Can, Wanyama, Fernandinho, S. Davis; De Bruyne → Iwobi,
Mkhitaryan, Mata, Groß, Ince; Kimmich → Kadeřábek, Beck, Caligiuri, Risse, da Costa (sağ bek
rolü). Benzerlik rol tanımıdır, kalite değil.

Doğrulama: Python testleri + `-m real_data`, ruff, mypy, lint-imports (10/10), JS testleri
(api-client 6, domain 30, web 16), tip, derleme; 390 px koyu + 1440 px açık ekran görüntüsü
(Aubameyang Arsenal / Dortmund, Kimmich savunma): yatay taşma yok.

Açık kararlar:
- Havuz kural gereği lig içi; ligler arası karşılaştırma ("Bundesliga'da Kimmich'e en çok
  benzeyen PL oyuncusu") doğrulanmadığı için ürüne girmedi. Ligler arası hizalama (lig başına
  özellik normalizasyonu) ayrı bir deney olabilir; önceden konan kuralla.
- Ekranda ilk 5, depoda ilk 10; "daha fazla" düğmesi yok.
- Güven eşikleri (0.75 / 0.60) bu fazda konuldu, doğrulama sayılarına bakılarak; değiştirmek
  serbest, ekranda sayının kendisi de yazıyor.

Sonraki dilim önerisi: pilot öncesi sertleştirme (kimlik doğrulama, CORS kökleri, Atlas ağ
kısıtı) — kullanıcı kararı ve Atlas konsolu gerekiyor; ya da ligler arası benzerlik için
normalizasyon deneyi (önceden konan kural: birleşik havuzda hücum Hit@10 ≥ 0.70).
