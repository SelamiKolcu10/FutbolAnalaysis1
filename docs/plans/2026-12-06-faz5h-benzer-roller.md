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
