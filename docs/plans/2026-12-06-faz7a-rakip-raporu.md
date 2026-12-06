# Faz 7a — Rakip raporu (dal `faz7a-rakip-raporu`, `main`'den)

Kullanıcı yönergesi (2026-12-06): `/goal devam`. Mimari Faz 7 "Haftalık kullanım": rakip analizi,
maç içi dinamik, sinerji, otomatik maç sonrası raporu; çıkış "kulüp her hafta rakip raporunu
panelden alıyor". İlk dilim: yeni model yok — mevcut, doğrulanmış sonuçlardan (rol profilleri,
hücum/savunma vazgeçilmezliği, olası yedek) derlenen tek sayfalık rakip raporu.

## Kararlar (önerilen varsayılanlar)

- **Servis `ReportService.team_report(team_id)`** (`nf_services`, G/Ç yok; `ProfileService` ve
  `ImpactService` çıktılarını birleştirir). Bölümler, her biri en çok 3 oyuncu (≥ 900 dk, kaleci
  hariç; sıralama ölçüte göre):
  1. **Oyunu kuranlar** — hücum fazı PageRank (pas ağında merkezilik).
  2. **Tehlike yaratanlar** — hücum fazı xT / 90.
  3. **Baskıyı başlatanlar** — savunma fazı pres çıkışı / 90 (`press_out_per90`).
  4. **Hücum bağımlılığı** — simüle etki, topun dolaşımı (`global_efficiency`), gözlenen etki
     ve olası ilk yedekle.
  5. **Savunma bağımlılığı** — pres zinciri simüle etkisi (Faz 6g), gözlenen etkiyle.
  6. **En güçlü bağlantı** — hücum pas ağında en ağır oyuncu çifti (`top_links`).
  Her bölümde ölçütün kısa açıklaması ve doğrulama notu (ör. vazgeçilmezlik Spearman ≈ +0,16 /
  +0,15) — rapor yeni iddia üretmez, var olanları özetler.
- **API 0.11.0:** `GET /v1/teams/{id}/report` (profil yoksa 404). OpenAPI + `gen:api`.
- **Web:** `/teams/:id/report` "Rakip raporu" sayfası (mevcut panel/liste bileşenleri, yazdırılabilir
  düzen); takım sayfasından bağlantı.
- Rapor kimlikleri sonuç koleksiyonlarından; yeni yayın gerekmez (Atlas'ta veri zaten var).

## Görevler

1. `nf_services.report` (+ testler).
2. API uç noktası + sürüm + şema + istemci (+ testler).
3. `@nf/domain` (bölüm etiketleri/biçim) + web sayfası + bağlantı (+ vitest); görsel doğrulama.
4. Doğrulama (Python + web), `main`'e ff-merge + push.

## İlerleme

- [x] 1: `nf_services.report` (`ReportService`, `TeamReportOut`); 3 test.
- [x] 2: API 0.11.0 `GET /v1/teams/{id}/report` (+ test, kiracı yalıtımı); OpenAPI + `gen:api`.
- [x] 3: `@nf/api-client` `teamReport`, `@nf/domain` `report.ts` (bölüm etiketleri, biçim,
  bağımlılık notu) + `useTeamReport`; `ReportPage` (`/teams/:id/report`), takım sayfasında
  "Rakip raporu" bağlantısı; 2 domain + 2 web testi. Edge 1280 px açık / 390 px koyu: taşma 0.
- [x] 4: pytest, ruff, mypy, lint-imports, pnpm test/typecheck/build; `main`'e ff-merge + push.

## Sonuçlar ve bulgular

- Liverpool örneği: oyunu kuranlar Henderson (%8), Milner, Lovren; tehlike Milner (0,30 xT/90),
  Coutinho, Alexander-Arnold; en güçlü bağlantı Matip ↔ Gomez (394 pas); hücum bağımlılığı Lovren /
  Henderson (−%9); pres bağımlılığı Milner (−%30, gözlenen −%58 / 5 maç).
- Rapor yeni iddia üretmez; her bölümde ölçütün anlamı ve doğrulama notu (Spearman ≈ 0,16 / 0,15)
  gösterilir. Pres değerleri küçük (olay verisinde zincir seyrek, 6h bulgusu).
- Yeni yayın gerekmedi: rapor mevcut `role_profiles`, `impacts`, `replacements` koleksiyonlarından
  okunur (Atlas'ta zaten var).
- Görsel doğrulamada 8000 portunda önceki oturumdan kalmış eski API süreci bulundu (yeni uç noktayı
  bilmiyordu) → durduruldu; doğrulama sonrası sunucular kapatıldı, yerel anahtar iptal edildi.

Açık kararlar / sonraki dilim:
- Yazdırma / PDF dışa aktarımı, rapora "son 5 maç" penceresi (şimdi sezon), rakibe göre karşılaştırma
  (bizim takım vs rakip) → kullanıcı ürün kararı.
- Faz 7'nin diğer maddeleri (maç içi dinamik, otomatik maç sonrası raporu) maç bazlı akış ister;
  pilot kulübün haftalık veri akışına bağlı.
