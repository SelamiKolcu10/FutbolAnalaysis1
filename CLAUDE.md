# netfootball — proje kuralları

- Mimari: `docs/mimari.md` (yalnızca ilgili bölümü oku). Kararlar: `docs/adr/`. Planlar: `docs/plans/`.
- Paketler `packages/<ad>/src/<ad>/`, testler `packages/<ad>/tests/`. Bağımlılık tek yönlü; `nf_core` hiçbir `nf_*` paketini import etmez.
- Çekirdek saftır: `nf_core`, `nf_graph`, `nf_engines` dosya/ağ/DB erişimi yapmaz. G/Ç yalnızca `nf_adapters`, `nf_storage`.
- Yeni builder/metrik/motor = yeni dosya + registry dekoratörü; mevcut kod değişmez.
- Komutlar: `uv run pytest`, `uv run ruff check .`, `uv run ruff format .`, `uv run mypy`.
- Gizli bilgiler `.env` (git'e girmez). Kod tanımlayıcıları İngilizce, yorum/hata mesajları Türkçe.
