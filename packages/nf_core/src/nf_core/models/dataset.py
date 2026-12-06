"""Veri seti lisans etiketleri ve sonuçlara miras kuralı (sağlayıcıdan bağımsız, saf)."""

from collections.abc import Iterable

from pydantic import BaseModel, Field

from nf_core.models.base import CanonicalModel


class DataLicense(CanonicalModel):
    """Bir veri setinin kullanım hakları. `attribution` None = atıf zorunlu değil."""

    license_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    url: str | None = None
    commercial_use: bool
    redistribution: bool
    attribution: str | None = None
    notes: str | None = None


class DatasetRecord(CanonicalModel):
    """Kanonik depoya yüklenmiş bir veri parçasının etiketi (Parquet için düz alanlar)."""

    dataset_id: str = Field(min_length=1)
    source: str = Field(min_length=1)
    description: str | None = None
    competition_id: str | None = None
    season_id: str | None = None
    license_id: str = Field(min_length=1)
    license_name: str = Field(min_length=1)
    license_url: str | None = None
    commercial_use: bool
    redistribution: bool
    attribution: str | None = None
    notes: str | None = None

    @classmethod
    def of(
        cls,
        lic: DataLicense,
        *,
        dataset_id: str,
        source: str,
        description: str | None = None,
        competition_id: str | None = None,
        season_id: str | None = None,
    ) -> "DatasetRecord":
        return cls(
            dataset_id=dataset_id,
            source=source,
            description=description,
            competition_id=competition_id,
            season_id=season_id,
            license_id=lic.license_id,
            license_name=lic.name,
            license_url=lic.url,
            commercial_use=lic.commercial_use,
            redistribution=lic.redistribution,
            attribution=lic.attribution,
            notes=lic.notes,
        )

    @property
    def license(self) -> DataLicense:
        return DataLicense(
            license_id=self.license_id,
            name=self.license_name,
            url=self.license_url,
            commercial_use=self.commercial_use,
            redistribution=self.redistribution,
            attribution=self.attribution,
            notes=self.notes,
        )


class LicenseSummary(BaseModel):
    """Bir sonucun miras aldığı birleşik kısıtlar: en kısıtlayıcı izin kazanır."""

    commercial_use: bool
    redistribution: bool
    license_ids: list[str]
    attributions: list[str]


def combine_licenses(licenses: Iterable[DataLicense]) -> LicenseSummary:
    """Girdi yoksa hiçbir izin verilmez: bilinmeyen köken serbest sayılmaz."""
    items = list(licenses)
    return LicenseSummary(
        commercial_use=bool(items) and all(x.commercial_use for x in items),
        redistribution=bool(items) and all(x.redistribution for x in items),
        license_ids=sorted({x.license_id for x in items}),
        attributions=sorted({x.attribution for x in items if x.attribution}),
    )
