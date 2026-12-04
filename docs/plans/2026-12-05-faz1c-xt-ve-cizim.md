# Faz 1c — xT Zenginleştirme ve Saha Üzerinde Ağ Çizimi

> Gece yol haritası Blok 6. Üst plan: `docs/plans/2026-12-05-gece-yol-haritasi.md`.

**Amaç:**
- Aksiyon başına Expected Threat (xT) değeri: versiyonlu, parametreli ve tekrar üretilebilir.
- Pas ağının xT ağırlıklı türü.
- 20 takımın hücum (pas) ve pres ağlarının sahada çizimi. Bu, Faz 1 çıkış koşulu.

## Tasarım

- **`nf_core.Action.xt: float | None`** (yeni, isteğe bağlı). Parquet şeması modelden türediği için depo değişmez.
- **`PitchGrid.cell(x, y) -> (col, row)`**: `zone_of` bunu kullanır.
- **`nf_enrich/xt.py`** (saf, numpy):
  - `fit_xt(actions, grid=PitchGrid(16, 12), max_iter=50, tol=1e-5) -> XTModel` (Singh 2019).
    - Hücre başına şut olasılığı `s = şut / (şut + hareket)`, hareket olasılığı `m`, gol olasılığı `g = gol / şut`.
    - Geçiş matrisi `T[x→z]` = x'ten başlayıp z'de biten başarılı hareketler / x'ten başlayan tüm hareketler.
    - Çözüm yinelemeli: `xT = s·g + m·Σ T·xT`.
    - Hareket = `pass, cross, dribble` ile duran top pasları. Şut = `shot, shot_freekick, shot_penalty`; gol = başarılı şut.
  - `XTModel` (Pydantic): grid boyutu, değer matrisi, sürüm ve `fitted_on` (veri sürümü). Diske JSON olarak yazılır. `value_at(x, y)` ve `rate(action)` metodları var:
    - başarılı hareket → `xT(bitiş) − xT(başlangıç)`;
    - başarısız hareket → `−xT(başlangıç)`;
    - diğer aksiyonlar → 0.
  - Kayıt: `enrichers` içinde `xt`, sürüm 1.0.0. `apply_xt(md, model) -> MatchData`.
- **İçe aktarma:** sezonun tüm maçları dönüştürülür, xT sezonda fit edilip uygulanır. Model `data/models/xt/<parça>.json` dosyasına yazılır.
  - Not: aynı sezonda fit ve uygulama, geriye dönük testlerde gelecekten sızıntıdır. Faz 3'te tarih kesmeli fit yapılacak.
- **`pass_network(weight="xt")`:** kenar ağırlığı, pasın ürettiği **pozitif** xT toplamıdır (Edge ağırlığı ≥ 0).
- **Çizim:** `nf_pipelines.draw_team_networks` (`mplsoccer` + `matplotlib`). Takım başına iki PNG: pas ağı (düğüm = ortalama konum, boyut = pas, kalınlık = kenar) ve pres ağı. Çıktı `data/out/networks/` altında (git'e girmez).

## Testler

- **İki hücreli oyuncak saha:** elle çözülen xT değerleri (B = 0,5; A = 0,25), başarılı pasın değeri 0,25, başarısız pasın değeri −0,25.
- **Model:** JSON gidiş-dönüş; `apply_xt` yalnızca `xt` alanını değiştirir.
- **Pas ağı:** xT ağırlığı = pozitif xT toplamı.
- **Gerçek veri:** xT matrisi rakip kaleye doğru artar (son sütun ort. > ilk sütun ort.); 20 takım × 2 PNG üretilir.

## Sonuç (uygulama sonunda doldurulur)

**Durum: tamamlandı (2026-12-05 gece). Faz 1 çıkış koşulu sağlandı:** 20 takımın hücum ve pres ağları sahada çizilebiliyor. 40 PNG `data/out/networks/` altında, ~15 sn'de üretiliyor.

- **xT (Premier Lig 17/18):**
  - 30 yinelemede yakınsadı. Sütun ortalaması kendi kalesinden rakip kaleye 0,007 → 0,098 düzenli artıyor. En yüksek hücre ceza sahası önü.
  - En yüksek toplam xT: Sigurðsson, Holebas, Groß (duran top kullanıcıları ve ortacılar, makul).
  - Kaleci Pope da üst sıralarda: uzun degajlar hareket sayılıyor. Kaleci aksiyonlarını hariç tutmak ayrı bir karar konusu.
- **Önemli hata bulundu ve düzeltildi:** deplasman aksiyonları kanonik yöne çevrilmemişti (socceraction `play_left_to_right` eksikti). Faz etiketleri ve tüm graflar etkilenmişti; lig yeniden yüklendi.
- **Çizim:** düğüm = ortalama konum, boyut = pas sayısı (pres ağında zincire katılım), kenar = iki yön toplam. Okunabilirlik için en hacimli 14 oyuncu ve en güçlü kenarın ≥ %15'i gösteriliyor.
  - Bilinen sınır: ortalama konumu çok yakın iki oyuncunun etiketleri üst üste binebiliyor (ör. Fernandinho / Danilo). Çözüm: etiket çakışma önleme (`adjustText`).
- VAEP yapılmadı (model eğitimi gerektiriyor), sonraki işe bırakıldı.
