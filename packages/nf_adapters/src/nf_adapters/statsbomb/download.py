"""StatsBomb açık verisinin bir yarışma-sezonunu GitHub'dan indirir (olaylar, kadrolar, 360).

Ham veri tek gerçek kaynaktır ve git'e girmez. Klasör yerleşimi açık veri deposuyla aynıdır:
`competitions.json`, `matches/<c>/<s>.json`, `events/<m>.json`, `lineups/<m>.json`,
`three-sixty/<m>.json`. Var olan dosyalar yeniden indirilmez.

Kullanım: `uv run python -m nf_adapters.statsbomb.download --competition 9 --season 281`
"""

import argparse
import json
import sys
import urllib.request
from pathlib import Path

BASE_URL = "https://raw.githubusercontent.com/statsbomb/open-data/master/data"


def _fetch(rel: str, root: Path) -> Path:
    target = root / rel
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_suffix(".download")
        urllib.request.urlretrieve(f"{BASE_URL}/{rel}", tmp)  # noqa: S310 — sabit, güvenilir URL
        tmp.replace(target)
    return target


def match_files(match_id: int, *, with_360: bool) -> list[str]:
    """Bir maç için indirilecek göreli yollar."""
    files = [f"events/{match_id}.json", f"lineups/{match_id}.json"]
    if with_360:
        files.append(f"three-sixty/{match_id}.json")
    return files


def download_season(root: Path, competition_id: int, season_id: int) -> int:
    """Yarışma-sezonun tüm maçlarını indirir; indirilen maç sayısını döner."""
    _fetch("competitions.json", root)
    matches_path = _fetch(f"matches/{competition_id}/{season_id}.json", root)
    matches = json.loads(matches_path.read_text(encoding="utf-8"))
    for i, m in enumerate(matches, start=1):
        with_360 = m.get("match_status_360") == "available"
        for rel in match_files(int(m["match_id"]), with_360=with_360):
            _fetch(rel, root)
        print(f"  {i}/{len(matches)} maç (360: {'var' if with_360 else 'yok'})", flush=True)
    return len(matches)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("data/raw/statsbomb"))
    parser.add_argument("--competition", type=int, default=9)
    parser.add_argument("--season", type=int, default=281)
    args = parser.parse_args(argv)
    n = download_season(args.root, args.competition, args.season)
    print(f"indirildi: {n} maç -> {args.root}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
