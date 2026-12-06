"""Veri kaynakları ve lisanslar: sonuç katmanındaki `sources` koleksiyonu
(`nf_pipelines.build_profiles`, Faz 6c). Kiracının sonuçları bu etiketlerin kısıtlarını miras
alır; özet `nf_core.combine_licenses` ile (en kısıtlayıcı izin kazanır, kaynak yoksa izin yok)."""

from pydantic import BaseModel

from nf_core import DatasetRecord, LicenseSummary, combine_licenses
from nf_storage.protocols import ResultStore

COLLECTION = "sources"


class SourcesOut(BaseModel):
    datasets: list[DatasetRecord]  # yazılış sırası (lig sırası)
    summary: LicenseSummary


class SourceService:
    def __init__(self, store: ResultStore) -> None:
        self.store = store

    def sources(self) -> SourcesOut:
        datasets = [DatasetRecord.model_validate(r) for r in self.store.read(COLLECTION)]
        return SourcesOut(datasets=datasets, summary=combine_licenses(d.license for d in datasets))
