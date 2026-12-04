"""Wyscout açık veri setini figshare'den indirir (CC BY 4.0, Pappalardo vd. 2019).

Ham veri tek gerçek kaynaktır ve git'e girmez (`data/raw/wyscout/`).
Kullanım: `uv run python -m nf_adapters.wyscout.download data/raw/wyscout`
"""

import sys
import urllib.request
import zipfile
from pathlib import Path

# socceraction 1.5.3 PublicWyscoutLoader ile aynı kaynaklar
DATASET_URLS = {
    "competitions": "https://ndownloader.figshare.com/files/15073685",
    "teams": "https://ndownloader.figshare.com/files/15073697",
    "players": "https://ndownloader.figshare.com/files/15073721",
    "matches": "https://ndownloader.figshare.com/files/14464622",
    "events": "https://ndownloader.figshare.com/files/14464685",
}


def store_download(downloaded: Path, name: str, root: Path) -> None:
    """İndirilen dosya zip ise `root`'a açılır, değilse `<name>.json` olarak taşınır."""
    if zipfile.is_zipfile(downloaded):
        with zipfile.ZipFile(downloaded) as zf:
            zf.extractall(root)
    else:
        downloaded.replace(root / f"{name}.json")


def download_open_data(root: Path) -> None:
    root.mkdir(parents=True, exist_ok=True)
    for name, url in DATASET_URLS.items():
        target = root / f"{name}.download"
        print(f"indiriliyor: {name} <- {url}")
        urllib.request.urlretrieve(url, target)  # noqa: S310 — sabit, güvenilir URL
        store_download(target, name, root)


if __name__ == "__main__":
    download_open_data(Path(sys.argv[1] if len(sys.argv) > 1 else "data/raw/wyscout"))
