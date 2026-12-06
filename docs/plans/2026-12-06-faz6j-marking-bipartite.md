# Faz 6j — MarkingBipartite: kim kimi tutuyor (dal `faz6j-marking`, `main`'den)

Kullanıcı yönergesi (2026-12-06): `/goal devam`. Faz 6i SkillCorner açık takip verisini (20 maç,
1 fps, oyuncu kimlikli) kanonik katmana aldı. Mimari tablosundaki MarkingBipartite ("bizim oyuncular +
rakip oyuncular; kim kimi tutuyor, el değiştirme nerede"; gerekir: tracking) ilk kez kurulabilir.

## Kararlar (önerilen varsayılanlar, ölçümden önce sabit)

- **Kurucu `marking`** (`nf_graph`, gerekir: lineups + tracking), savunan takım T için: rakibin
  topa sahip olduğu her karede (`possession_team_id` = rakip) T'nin alan oyuncuları ↔ rakibin alan
  oyuncuları (kaleciler hariç, kadro mevkii GK) Macar ataması, maliyet = uzaklık. Atanan çift
  ≤ **10 m** ise "tutuyor". Kenar savunan → hücumcu, ağırlık = kare sayısı (1 fps'te saniye).
- **El değiştirme:** aynı dönemde ardışık iki örnek karede (kare farkı ≤ en küçük örnek aralığı)
  bir hücumcuyu tutan savunan değişirse d₁ → d₂ el değiştirme. Savunan düğüm öznitelikleri:
  `marking_frames`, `marked_players`, `handovers_out`.
- **Duyarlılık:** `detected_only=True` ile yalnız görüntüde algılanan konumlar (sağlayıcı tahmini
  %43).
- **Önceden konan akla yatkınlık kuralı** (gerçek doğruluk etiketi yok; yüz geçerliliği):
  tüm maçlar ve iki takım birleşik, kaba mevki çiftlerine göre tutma süresi payları:
  1. Savunan DF'lerin en çok tuttuğu rakip mevki FW'dir ve pay(DF→FW) ≥ 2 × pay(DF→DF).
  2. Savunan FW'lerin en çok tuttuğu rakip mevki DF'dir (önde baskı rakip savunmaya).
  İkisi de tutarsa "akla yatkın" → oyuncu başına ağ sonraki dilimde ürüne aday. Tutmazsa
  raporlanır, ürüne girmez. Bilgi: eşleşme kalıcılığı P(aynı çift t+1 | çift t) ve rastgele taban.
- **Kapsam:** yalnız `skillcorner_open`; sonuç `data/out/validation/faz6j/`, deney kaydı. API/panel
  yok (A-League, pilot dışı).

## Görevler

1. `nf_graph.builders.marking` (+ sentetik testler: atama, yarıçap, sahiplik filtresi, kaleci
   hariç, el değiştirme, detected_only).
2. `nf_validation.marking`: mevki çifti payları, kural, kalıcılık (+ testler).
3. `nf_pipelines.validate_marking` (maç maç okur; + test), gerçek veri koşusu, gerçek veri testi.
4. Doğrulama, CLAUDE.md, `main`'e ff-merge + push.

## İlerleme

- [x] 1: `nf_graph.builders.marking` (`marking_assignments`, `handovers`, kurucu); 3 test.
- [x] 2: `nf_validation.marking` (mevki payları, kural, kalıcılık); 3 test.
- [x] 3: `nf_pipelines.validate_marking` (maç maç, 24 sn / 20 maç) + 2 test; gerçek veri testi.
- [x] 4: pytest, real_data, ruff, mypy, lint-imports; CLAUDE.md; `main`'e ff-merge + push.

## Sonuçlar ve bulgular

Gerçek veri (SkillCorner A-League, 20 maç × 2 takım, 1 fps). Tutma süresi payları (satır = savunan):

| konumlar | DF→DF | DF→MD | DF→FW | MD→MD | FW→DF | kalıcılık (taban) |
|---|---|---|---|---|---|---|
| tümü (393 805 kare) | 0,12 | 0,14 | **0,73** | 0,56 | **0,71** | 0,91 (0,16) |
| yalnız algılanan (291 257) | 0,15 | 0,16 | **0,68** | 0,53 | **0,54** | 0,84 (0,20) |

- **Kural geçti (iki durumda da):** DF en çok → FW (oran DF→FW / DF→DF 5,9; algılananla 4,4),
  FW en çok → DF. Yapı "ters köşegen": DF↔FW, MD↔MD.
- En çok tutma çiftleri stoper → santrfor (Kaltak → Memeti 1806 sn; Sainsbury ve Boli → Caputo).
  En çok el veren: Verstraete, Hall, Paull (~440).
- **Sınırlama:** yüz geçerliliği testi; sonucun bir kısmı mekanik (savunmacılar rakip forvetlerin
  derinliğinde durur). Bölge savunması ile adam adama ayrımını kanıtlamaz; tahmini konumlar (%43)
  FW→DF payını şişiriyor (0,71 → 0,54 yalnız algılananla) → ürün sürümünde varsayılan
  `detected_only` düşünülmeli.

Açık kararlar / sonraki dilim:
- MarkingBipartite ürüne (API/panel) A-League verisiyle anlamsız; pilot kulübün takip verisi gelince
  aynı kurucu çalışır. Faz 6 çıkış koşulu "açık takip verisinde pilot analiz" bu fazla karşılandı.
- "Uyum skoru savunmayı içeriyor" koşulu açık: pres zinciri seyrek ve transfer olayları az (Faz 6g/h).
