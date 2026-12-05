# netfootball — proje kuralları

- Mimari: `docs/mimari.md` (yalnızca ilgili bölümü oku). Kararlar: `docs/adr/`. Planlar: `docs/plans/`.
- Paketler `packages/<ad>/src/<ad>/`, testler `packages/<ad>/tests/`. Bağımlılık tek yönlü; `nf_core` hiçbir `nf_*` paketini import etmez.
- Çekirdek saftır: `nf_core`, `nf_graph`, `nf_engines` dosya/ağ/DB erişimi yapmaz. G/Ç yalnızca `nf_adapters`, `nf_storage`.
- Yeni builder/metrik/motor = yeni dosya + registry dekoratörü; mevcut kod değişmez.
- Komutlar: `uv run pytest`, `uv run ruff check .`, `uv run ruff format .`, `uv run mypy`, `uv run lint-imports`. Gerçek veri testleri: `uv run pytest -m real_data`; gerçek MongoDB (`.env`): `-m real_db`.
- Veri: ham `data/raw/` (indir: `uv run python -m nf_adapters.wyscout.download`), kanonik `data/canonical/<kiracı>/` (yükle: `uv run python -m nf_pipelines.load_wyscout_open`), çizimler `data/out/` (`uv run python -m nf_pipelines.draw_team_networks`). Motorlar: `nf_pipelines.build_profiles` (→ `data/results/`), `validate_similarity`, `similar_players --player "<ad>"`, `validate_irreplaceability --competition <id>`, `validate_transfers`, `case_study --player "<ad>"` (→ `data/out/case_studies/`), `load_transfermarkt` (CSV'ler `data/raw/transfermarkt/`; r2.dev bu ağda engelli, HF aynası `ngeorgea/transfermarkt-player-scores`). Sonuçlar MongoDB'ye: `publish_results` veya `build_profiles --backend mongo` (ADR 0001). API: `uv run uvicorn nf_api.main:app` (`apps/api`, başlık `X-Tenant-Id`). Deney kaydı: `data/experiments/<kiracı>/runs.jsonl`. Bunlar git'e girmez; dosyaları bütünüyle okuma, DuckDB ile sorgula.
- Kanonik yön: her takım soldan sağa hücum eder (adaptör sözleşmesi, gerçek veri testiyle korunur).
- Gizli bilgiler `.env` (git'e girmez). Kod tanımlayıcıları İngilizce, yorum/hata mesajları Türkçe.
