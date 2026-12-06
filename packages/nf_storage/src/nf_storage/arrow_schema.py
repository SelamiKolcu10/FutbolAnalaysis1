"""Pydantic kanonik modellerinden Arrow şeması türetir (ADR 0002: şemanın tek kaynağı nf_core)."""

import types
from datetime import date, datetime
from enum import Enum
from typing import Any, Union, get_args, get_origin

import pyarrow as pa
from pydantic import BaseModel

# sıra önemli: bool bir int alt sınıfı, önce denenmeli
_SCALARS: dict[type, pa.DataType] = {
    bool: pa.bool_(),
    str: pa.string(),
    int: pa.int64(),
    float: pa.float64(),
}


def _split_optional(annotation: Any) -> tuple[Any, bool]:
    """`X | None` → (X, True); diğerleri → (annotation, False)."""
    if get_origin(annotation) in (Union, types.UnionType):
        args = [a for a in get_args(annotation) if a is not type(None)]
        if len(args) == 1:
            return args[0], len(args) < len(get_args(annotation))
    return annotation, False


def arrow_type(annotation: Any) -> pa.DataType:
    if get_origin(annotation) is dict:
        key, value = get_args(annotation)
        return pa.map_(arrow_type(key), arrow_type(value))
    if isinstance(annotation, type):
        # sıra önemli: datetime bir date alt sınıfı, StrEnum bir str alt sınıfı
        if issubclass(annotation, datetime):
            return pa.timestamp("us", tz="UTC")
        if issubclass(annotation, date):
            return pa.date32()
        if issubclass(annotation, Enum):
            return pa.string()
        for py_type, arrow in _SCALARS.items():
            if issubclass(annotation, py_type):
                return arrow
    raise TypeError(f"Arrow karşılığı tanımlı olmayan tip: {annotation!r}")


def arrow_schema(model: type[BaseModel]) -> pa.Schema:
    fields = []
    for name, info in model.model_fields.items():
        inner, nullable = _split_optional(info.annotation)
        fields.append(pa.field(name, arrow_type(inner), nullable=nullable))
    return pa.schema(fields)


def to_table(records: list[BaseModel], model: type[BaseModel]) -> pa.Table:
    schema = arrow_schema(model)
    return pa.Table.from_pylist([r.model_dump() for r in records], schema=schema)


BATCH_ROWS = 50_000


def from_table[M: BaseModel](table: pa.Table, model: type[M]) -> list[M]:
    """Arrow tablosu → model listesi. Arrow map sütunları (anahtar, değer) çiftleri döner."""
    map_columns = [f.name for f in table.schema if pa.types.is_map(f.type)]
    result: list[M] = []
    # Parti parti: tüm tabloyu tek seferde sözlüğe çevirmek tepe belleği katlıyordu.
    for batch in table.to_batches(max_chunksize=BATCH_ROWS):
        for row in batch.to_pylist():
            for col in map_columns:
                if row[col] is not None:
                    row[col] = dict(row[col])
            result.append(model.model_validate(row))
    return result
