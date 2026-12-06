# Faz 5j — Pilot öncesi sertleştirme: erişim anahtarı (dal `faz5j-erisim-anahtari`, `main`'den)

Kullanıcı yönergesi (2026-12-06): "Opus ile devam et sen" → Faz 5i'de önerilen sonraki dilim
(kimlik doğrulama, CORS) önerilen varsayılanlarla yapılır, kararlar sonda açık karar olarak
listelenir. Atlas ağ kısıtı (0.0.0.0/0) yalnızca Atlas konsolundan değişir → kullanıcıya kalır.

## Kararlar (önerilen varsayılanlar)

- **Yöntem: kiracı başına erişim anahtarı**, `Authorization: Bearer <anahtar>`. Kiracı anahtardan
  çıkar; `X-Tenant-Id` başlığı kaldırılır (gönderilirse yok sayılır). Gerekçe: pilot 1–3 kulüp,
  dış kimlik sağlayıcısı (OAuth2/JWT) kararı ve hesabı gerektirmez; Bearer başlığı web ve React
  Native'de aynı çalışır (çerez/CSRF yok). Kullanıcı başına giriş ve rol tabanlı yetki sonraki
  adım (açık karar).
- **Anahtar:** `nf_` + `secrets.token_urlsafe(32)` (256 bit). Sunucu yalnızca SHA-256 özetini
  saklar (yüksek entropili anahtar → yavaş özet gerekmez). Kayıt: `key_id` (özetin ilk 12 hanesi,
  listeleme/iptal için), `key_hash`, `tenant_id`, `label`, `created_at`. İptal = kaydı silmek
  (anında etkili, önbellek yok).
- **Depo:** arayüz `nf_storage.protocols.ApiKeyStore`; Mongo `api_keys` koleksiyonu (kiracısız,
  özet benzersiz indeksli; arama kiracı bilinmeden yapılır) ve yerel JSON dosyası
  (`data/auth/api_keys.json`, `NF_API_KEYS_FILE`). API'de anahtar deposu sonuç deposunu izler:
  `NF_RESULTS_BACKEND=mongo` → Mongo, `parquet` → dosya.
- **Servis:** `nf_services.auth` — `generate_api_key`, `hash_api_key`, `AuthService.authenticate`
  → `SessionOut(tenant_id, label)`; G/Ç yok.
- **API 0.8.0:** `/v1/health` ve `/v1/meta` açık; diğer tüm uçlar anahtar ister. Eksik/geçersiz →
  401 + `WWW-Authenticate: Bearer`. Yeni `GET /v1/me` → `SessionOut`. CORS izinli başlık
  `Authorization`; kökler `NF_CORS_ORIGINS`'ten (değişmedi).
- **Yönetim:** `uv run python -m nf_api.keys create|list|revoke --backend mongo|parquet`
  (arka uç zorunlu: üretim/yerel karışmasın). `create` anahtarı yalnızca bir kez yazdırır.
- **Web:** giriş ekranı (tek alan "Erişim anahtarı"), anahtar `/v1/me` ile doğrulanır.
  Oturum durumu `@nf/domain` `createSessionStore` (saf, mobilde aynı); kalıcılık web'de
  `platform/credentials.ts` (localStorage, try/catch). Herhangi bir 401 → oturum kapanır, sorgu
  önbelleği temizlenir. Üst çubukta kiracı etiketi + "Çıkış". `VITE_TENANT_ID` kalkar.

## Görevler

1. `nf_storage`: `ApiKeyStore` arayüzü, `ApiKeyFileStore`, `ApiKeyMongoStore` (+ testler).
2. `nf_services.auth` (+ testler); import kuralı: servisler `nf_storage.api_keys` import etmez.
3. API 0.8.0: Bearer bağımlılığı, `/v1/me`, CORS başlığı, `main.py` anahtar deposu seçimi;
   `nf_api.keys` komut satırı; OpenAPI dışa aktarımı (+ testler).
4. `api-client`: tip üretimi, `getApiKey`, `me(apiKey?)`; `domain`: `createSessionStore`,
   `useSession` (+ testler).
5. Web: giriş ekranı, oturum kapısı, 401 → çıkış, üst çubuk (+ testler); ekran görüntüleri.
6. Canlı doğrulama: Atlas'ta geçici anahtar → `/v1/me` ve bir veri ucu → anahtar iptal → 401.
   Belgeler (CLAUDE.md komutu), sonuçlar bu dosyanın sonunda.

Doğrulama: `uv run pytest`, ruff, mypy, lint-imports; JS test/typecheck/build; 390 px koyu +
1440 px açık giriş ekranı ve giriş sonrası takımlar sayfası, yatay taşma yok.

## İlerleme (2026-12-06)

- [x] 1–5 tamam (5 commit). Python testleri, ruff, mypy, lint-imports 10/10; JS (design-tokens 10,
  api-client 8, domain 41, web 20), tip denetimi, derleme. Ekran: 390 px koyu + 1440 px açık giriş,
  hata, derin bağlantı (`/teams/wyscout:1612`) girişten sonra açılıyor, yeniden yüklemede oturum
  korunuyor, çıkış depoyu temizliyor; yatay taşma yok. Yerel API: anahtarsız 401, anahtarla 200.
- [x] 6: Atlas canlı doğrulaması. `-m real_db` anahtar deposu testi (benzersiz indeks, iptal)
  geçti. Mongo arka uçlu API: `/v1/health?deep=true` 200; anahtarsız `/v1/teams` 401; geçici
  anahtarla `/v1/me` 200 (`public`), `/v1/teams` 200 (58 takım); `nf_api.keys revoke` sonrası aynı
  anahtar `/v1/me` ve `/v1/teams` 401 (anında). Atlas `api_keys` boş bırakıldı (`list`: anahtar yok).
- [x] `main`'e birleştirildi ve gönderildi.

**Pilot için kullanıcı adımı:** kulüp başına anahtar üret
(`uv run python -m nf_api.keys create --backend mongo --tenant <kiracı> --label "<kulüp, kişi>"`),
anahtarı güvenli kanaldan ilet. Şu an Atlas'ta hiç anahtar yok → panel ve API veri uçları anahtarsız
kullanılamaz.

Açık kararlar: kullanıcı başına giriş / rol tabanlı yetki; üretim CORS kökleri; Atlas ağ kısıtı
(konsol); anahtar localStorage'da (XSS riski; pilot için kabul); oturum kapanınca "anahtar iptal
edildi" bildirimi yok; anahtar araması önbelleksiz (her istekte bir Mongo sorgusu).
