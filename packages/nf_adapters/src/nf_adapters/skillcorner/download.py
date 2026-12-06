"""SkillCorner Open Data'yı GitHub'dan indirir: maç listesi, maç üst verisi, takip verisi.

Takip dosyaları Git LFS'tedir: önce LFS işaretçisi (`raw.githubusercontent.com`) okunur, dosya
`media.githubusercontent.com`'dan indirilir ve işaretçideki sha256 ile doğrulanır. Ham veri git'e
girmez; var olan ve özeti tutan dosyalar yeniden indirilmez.

Kullanım: `uv run python -m nf_adapters.skillcorner.download [--match <id> ...]`
"""

import argparse
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

RAW_URL = "https://raw.githubusercontent.com/SkillCorner/opendata/master/data"
LFS_URL = "https://media.githubusercontent.com/media/SkillCorner/opendata/master/data"


def _get(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=60) as resp:  # noqa: S310 — sabit, güvenilir URL
        data: bytes = resp.read()
    return data


def parse_lfs_pointer(text: str) -> tuple[str, int]:
    """Git LFS işaretçisi → (sha256, bayt)."""
    fields = dict(line.split(" ", 1) for line in text.strip().splitlines() if " " in line)
    oid = fields["oid"].removeprefix("sha256:")
    return oid, int(fields["size"])


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _fetch_small(rel: str, root: Path) -> Path:
    target = root / rel
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(_get(f"{RAW_URL}/{rel}"))
    return target


def _fetch_lfs(rel: str, root: Path) -> Path:
    target = root / rel
    oid, size = parse_lfs_pointer(_get(f"{RAW_URL}/{rel}").decode("utf-8"))
    if target.exists() and target.stat().st_size == size and _sha256(target) == oid:
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(".download")
    urllib.request.urlretrieve(f"{LFS_URL}/{rel}", tmp)  # noqa: S310 — sabit, güvenilir URL
    if _sha256(tmp) != oid:
        tmp.unlink()
        raise ValueError(f"sha256 uyuşmuyor: {rel}")
    tmp.replace(target)
    return target


def match_files(match_id: int) -> tuple[str, str]:
    base = f"matches/{match_id}/{match_id}"
    return f"{base}_match.json", f"{base}_tracking_extrapolated.jsonl"


def download(root: Path, match_ids: list[int] | None = None) -> int:
    listing = json.loads(_fetch_small("matches.json", root).read_text(encoding="utf-8"))
    ids = match_ids or [int(m["id"]) for m in listing]
    for i, match_id in enumerate(ids, start=1):
        meta, tracking = match_files(match_id)
        _fetch_small(meta, root)
        _fetch_lfs(tracking, root)
        print(f"  {i}/{len(ids)} maç {match_id}", flush=True)
    return len(ids)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("data/raw/skillcorner"))
    parser.add_argument("--match", type=int, action="append", dest="matches")
    args = parser.parse_args(argv)
    n = download(args.root, args.matches)
    print(f"indirildi: {n} maç -> {args.root}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
