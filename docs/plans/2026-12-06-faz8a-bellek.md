# Faz 8a — Kanonik okuma belleği (dal `faz8a-bellek`, `main`'den)

Kullanıcı yönergesi (2026-12-06): `/goal devam`. `build_profiles` bu oturumda iki kez sistem belleği
azaldığı için durduruldu. Karar gerektirmeyen mühendislik işi: nedeni ölçüp gidermek.

## Ölçüm (ağır iş yeniden koşulmadan)

Tek lig (`wyscout:364`, 380 maç, 484 bin aksiyon) `read_all_match_data` ile yüklendi; süreç belleği
Windows `GetProcessMemoryInfo` ile ölçüldü.

| | önce | sonra |
|---|---|---|
| kalıcı | 1,22 GB | 1,22 GB |
| **tepe** | **3,46 GB** | **1,24 GB** (−%64) |

## Neden ve düzeltme

- `read_all_match_data(lig)` kadro, aksiyon, kare ve takip tablolarını **tüm ligler** için okuyup
  pydantic nesnesine çeviriyor, sonra Python'da süzüyordu (tek lig için ~1,4 M aksiyon nesnesi).
  → `_read(..., match_ids=)` süzgeci Arrow okumasında (`isin`); boş küme hiç okumaz.
- `from_table` tüm tabloyu tek seferde sözlük listesine çeviriyordu → 50 bin satırlık partiler.
- Davranış değişmedi: pytest 443, real_data 28 geçti; yeni test (bir ligin toplu okuması diğer
  ligin satırlarını içermez).

Açık: kalıcı bellek (lig başına ~1,2 GB pydantic nesnesi) üç ligi birlikte tutan ligler arası
benzerlikte hâlâ ~3,7 GB; daha fazlası için ham dizilerle çalışan bir benzerlik yolu gerekir (ayrı iş).
