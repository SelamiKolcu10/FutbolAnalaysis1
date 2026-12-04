# Gece Yol Haritası — Faz 0a → Faz 1 (uzun soluklu çalışma)

## Bağlam

Repoda şu an yalnızca belgeler var: `docs/mimari.md`, ADR 0001 ve ayrıntılı Faz 0a planı (`docs/plans/2026-12-05-faz0a-iskelet-ve-nf-core.md`). Kullanıcı uyurken, onay beklemeden, mimarideki yol haritasından olabildiğince çok işi bitirmemi istiyor. Hedef: sabah çalışan, test edilmiş bir **Faz 0 (tamamı) + Faz 1 (graf çekirdeği)**. Zaman kalırsa Faz 2'nin planı.

Kullanıcı kararları (2026-12-05):
- Git: `gece-calismasi` dalında görev başına commit. **Push yok, main'e dokunulmaz.**
- Veri: Wyscout açık veri seti (2017/18) indirilebilir. İndirilen veri `data/raw/` altına gider (gitignore'da).
- İzinler: proje `.claude/settings.json` dosyasına güvenli bir allow/deny listesi eklenir.

## Değişmez kurallar (bütün gece geçerli)

1. **Veritabanı yok.** MongoDB'ye bağlanılmaz, `.env` okunmaz. `drop`/`delete`/`remove` çalıştırılmaz. MongoDB ancak Faz 5'te gelir.
2. **Silme yok.** Mevcut dosyalar silinmez. `rm -rf`, `git reset --hard`, `git push`, force işlemleri ve main'e yazma yasaktır.
3. **Her blok aynı döngüyle ilerler:** ayrıntılı plan `docs/plans/` altına yazılır → TDD → `ruff` + `mypy --strict` + `pytest` yeşil → commit → bu yol haritasındaki kutu işaretlenir.
4. **Takılırsam beklemem.** Makul bir varsayılanı seçerim ve "Sabah kontrol et" bölümüne yazarım. Engel sürerse, ona bağımlı olmayan bir sonraki bloğa geçerim.
5. **Mimari ilkeler korunur:** çekirdek saf kalır, bağımlılık tek yönlüdür (`import-linter`), eklentiler registry'ye kaydolur, kod tanımlayıcıları İngilizce, yorumlar Türkçe.
6. **Model:** kullanıcı isteğiyle bütün gece Opus. Bağlam uzarsa otomatik özetlenir. Durum her zaman plan dosyalarında tutulur.

## Bloklar (sırayla)

**İlerleme:** [x] Blok 0 (settings.json hariç) · [x] Blok 1 Faz 0a · [x] Blok 2 Faz 0b · [x] Blok 3 Faz 0c · [x] Blok 4 Faz 1a · [x] Blok 5 Faz 1b · [x] Blok 6 Faz 1c · [x] Blok 7 (Faz 2 planı yazıldı, onay bekliyor)

### Blok 0 — Hazırlık
- `git checkout -b gece-calismasi`
- `.claude/settings.json`:
  - **allow:** `uv`, `uv run` (pytest/ruff/mypy/lint-imports/python), `git add/commit/status/diff/log/checkout -b`, `curl` (veri indirme)
  - **deny:** `git push`, `rm -rf`, `git reset --hard`, `mongosh`/`mongo`, `Read(.env)`, `Read(.venv/**)`, `Read(data/raw/**)`, `Read(**/*.parquet)`, `Read(node_modules/**)`
- Bu yol haritası, ilerleme kutuları ve "Sabah kontrol et" bölümüyle birlikte `docs/plans/2026-12-05-gece-yol-haritasi.md` dosyasına kopyalanır.

### Blok 1 — Faz 0a: monorepo iskeleti + `nf_core` (planı hazır)
- Mevcut plan Görev 1–8 birebir uygulanır: uv workspace, kanonik modeller, capability sistemi, registry, provenance, CI.
- Görev 8, Adım 4 (CI'yı GitHub'da doğrulama) push gerektirdiği için atlanır ve sabaha not edilir.
- **Çıkış:** `uv run pytest -q`, `ruff check`, `mypy` yeşil.

### Blok 2 — Faz 0b: Wyscout açık veri adaptörü
- Önce plan yazılır: `docs/plans/2026-12-05-faz0b-wyscout-adaptoru.md`.
- `packages/nf_adapters/` (`wyscout/`):
  - ham JSON → SPADL (önce `socceraction`) → `MatchData`
  - `socceraction`, Python 3.12 veya pandas sürümüyle uyumsuzsa ince bir kendi dönüştürücümüz yazılır
- İndirme betiği figshare'den **tek bir lig** indirir (İngiltere 2017/18, 380 maç) ve `data/raw/wyscout/` altına koyar.
- Toplu taşıma biçimi kararı: Pydantic şemasından türeyen Arrow/Parquet. Kısa bir ADR 0002 yazılır.
- `packages/nf_storage/`: yalnızca kanonik katman için Parquet yazıcı/okuyucu ve DuckDB sorgusu. MongoDB kodu yok.
- `import-linter` sözleşmeleri eklenir: `nf_core` hiçbir `nf_*` paketini import etmez, adaptörler yalnızca `nf_core` kullanır.
- Adaptör sözleşme testleri, `tests/fixtures/` altındaki küçük sentetik bir maç dosyasıyla çalışır (gerçek veri git'e girmez).
- **Çıkış:** lig kanonik Parquet'e yüklü (DuckDB ile satır ve maç sayısı kontrol edilmiş), sözleşme testleri geçiyor.
- **İndirme olmazsa:** sentetik veriyle bitirilir, gerçek yükleme sabaha not edilir, Blok 3'e geçilir.

### Blok 3 — Faz 0c: possession ve faz etiketleme
- Plan: `docs/plans/...-faz0c-possession-faz.md`
- `packages/nf_enrich/phases/`: `possession_id` ataması ve `Phase` etiketleri (kurulum, hücum, savunma, iki geçiş, duran top). Bunlar kural tabanlı saf fonksiyonlardır.
- Testler oyuncak aksiyon dizileriyle yazılır. Sonra gerçek ligde faz dağılımı makullük kontrolünden geçer.
- **Çıkış:** Faz 0 tamam (mimarideki Faz 0 çıkış koşulu).

### Blok 4 — Faz 1a: graf nesnesi, dönüşümler, metrik kütüphanesi (veriden bağımsız)
- Plan: `docs/plans/...-faz1a-graf-ve-metrikler.md`
- `packages/nf_graph/`:
  - **Ortak `Graph` nesnesi:** düğümler, yönlü ağırlıklı kenarlar, öznitelikler ve üst veri kartı (tür, kapsam, faz, ağırlık tanımı, versiyon).
  - **Dönüşümler:** eşikleme, dakika başına normalleştirme, düğüm çıkarma, zaman penceresine bölme, katmanlı birleştirme, null model.
  - **Metrikler** (`@register_metric`, NetworkX ile):
    - düğüm düzeyi: derece, PageRank, Personalized PageRank, HITS, betweenness, closeness, eigenvector, Katz, flow centrality
    - düğüm çifti: SimRank, Jaccard, Adamic-Adar, ortak komşu
    - graf düzeyi: yoğunluk, kümelenme, global verimlilik, cebirsel bağlantılılık, en büyük özdeğer, Gini, üçgen motifleri
    - topluluk: Louvain
- Her metrik, sonucu elle bilinen oyuncak graflarla test edilir.
- **Çıkış:** tüm metrik testleri yeşil.
- Blok 2 veya 3 takılırsa bu blok onlardan önce yapılabilir.

### Blok 5 — Faz 1b: graf kurucular
- Plan: `docs/plans/...-faz1b-graf-kuruculari.md`
- Registry'ye kaydolan kurucular: `PassNetwork`, `PlayerZoneGraph` (saha grid'i `nf_enrich`'te), `DefensiveChainNetwork`, `ZoneFlowNetwork`.
- Testler oyuncak `MatchData` ile yazılır. Sonra gerçek ligde 20 takımın ağları kurulur.

### Blok 6 — Faz 1c: xT zenginleştirme + saha çizimi
- xT, kendi uygulamamızla gerçek lig üzerinde fit edilir ve versiyonlanmış bir zenginleştirici olarak kaydedilir. VAEP, model eğitimi gerektirdiği için ayrı bir alt plana bırakılır; zaman kalırsa yapılır.
- Saha üzerinde ağ çizimi (`mplsoccer`, dataviz skill'i ile): 20 takımın hücum ve pres ağları `data/out/` altına PNG olarak (git'e girmez).
- **Çıkış:** Faz 1 tamam.

### Blok 7 — Zaman kalırsa
- Faz 2 (Rol Parmak İzi + Benzerlik) ayrıntılı planı yazılır. Uygulamaya, plan sabah onaylanınca başlanır.

## Sabah kontrol et (gece boyunca doldurulacak)
- Görev 8 CI doğrulaması: dalı push edip Actions'ı kontrol et.
- `.claude/settings.json` yazılamadı: Katman güvenlik kancası [K-060] ajanın ayar dosyasına yazmasını engelliyor. Faz 0a planındaki `deny` listesini (ve istersen allow listesini) kendin ekle.
- Faz 0b: Wyscout eksik oyuncu değişikliği onarımı ve `pyarrow<21` sabitlemesi (ADR 0002). Bir göz at.
- Faz 0c: faz kuralları gerçek veriye göre değişti (kontrolsüz dokunuş, geçiş penceresi 5 sn). Dağılım ve gerekçe `docs/plans/2026-12-05-faz0c-possession-faz.md` sonunda. Futbol tanımları açısından onayın gerekli.
- Faz 1b: saha grid'i plandaki nf_enrich yerine `nf_core/pitch.py`'de (import kuralı). Pres zinciri Wyscout verisinde seyrek; adaptörde ikili mücadeleleri korumak gerekiyor (ayrıntı Faz 1b planı sonunda).
- Faz 1c: deplasman yön hatası bulundu ve düzeltildi (bkz. Faz 0b ve 1c planlarının sonu). xT aynı sezonda fit edilip uygulanıyor; geriye dönük testte tarih kesmeli fit gerekecek. VAEP yapılmadı.
- Ağ çizimleri: `data/out/networks/*.png` (40 dosya). Yeniden üretmek için: `uv run python -m nf_pipelines.draw_team_networks`.
- **Faz 2 planı onayını bekliyor:** `docs/plans/2026-12-06-faz2-rol-ve-benzerlik.md` başındaki 3 karar (faz grupları, Node2Vec yaklaşımı, dakika filtresi).

## Doğrulama (her blok sonunda)
- `uv run pytest -q --tb=short`
- `uv run ruff check .` ve `uv run ruff format --check .`
- `uv run mypy packages`
- `uv run lint-imports` (Blok 2'den itibaren)
- Veri blokları: DuckDB ile maç, aksiyon ve faz dağılımı sayıları. Her bloğun özeti, ilgili plan dosyasının sonuna yazılır.
