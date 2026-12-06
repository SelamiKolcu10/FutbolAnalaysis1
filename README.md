# netfootball — Futbol Ağ Zekâsı Platformu

Maç verisinden pas/savunma ağları kurup oyuncu rolü, vazgeçilmezlik, benzerlik ve uyum analizi yapan platform.

## Yerleşim

    backend/
      packages/   Python katmanları (nf_core, nf_graph, nf_engines, nf_adapters, ...)
      api/        FastAPI (nf_api)
    frontend/
      web/        React paneli
      packages/   ortak TypeScript (api-client, domain, design-tokens)
    mobile/       ileride React Native
    tests/        paket dışı entegrasyon testleri
    docs/         mimari, ADR'ler, planlar

## Kurulum

    uv sync --all-packages
    uv run pytest
    corepack pnpm@10.34.9 install
    corepack pnpm@10.34.9 test

Gizli ayarlar için `.env.example` dosyasını `.env` olarak kopyala.

## Belgeler

- Mimari: `docs/mimari.md`
- Karar kayıtları: `docs/adr/`
- Uygulama planları: `docs/plans/`
