"""Servis katmanı: kullanım senaryoları. G/Ç yapmaz; depo arayüzü (`nf_storage.results.ResultStore`)
dışarıdan verilir. API (`apps/api`) yalnızca bu paketi çağırır."""

from nf_services.profiles import ProfileService, RoleProfileOut

__all__ = ["ProfileService", "RoleProfileOut"]
