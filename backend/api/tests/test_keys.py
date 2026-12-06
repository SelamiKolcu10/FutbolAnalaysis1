"""`nf_api.keys` komut satırı: oluştur → listele → iptal (yerel dosya deposu)."""

import re
from pathlib import Path

import pytest

from nf_api.keys import main, open_key_store
from nf_services import AuthService
from nf_storage.api_keys import ApiKeyFileStore


def test_create_list_revoke(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    keys_file = tmp_path / "auth" / "api_keys.json"
    base = ["--backend", "parquet", "--keys-file", str(keys_file)]

    assert main(["create", *base, "--tenant", "club_a", "--label", "Kulüp A analist"]) == 0
    out = capsys.readouterr().out
    raw = re.search(r"^(nf_\S+)$", out, re.M)
    assert raw is not None, out
    auth = AuthService(ApiKeyFileStore(keys_file))
    session = auth.authenticate(raw.group(1))
    assert session is not None and session.tenant_id == "club_a"

    assert main(["list", *base]) == 0
    listed = capsys.readouterr().out
    key_id = auth.list()[0]["key_id"]
    assert key_id in listed and "Kulüp A analist" in listed and raw.group(1) not in listed

    assert main(["revoke", *base, key_id]) == 0
    capsys.readouterr()
    assert auth.authenticate(raw.group(1)) is None
    assert main(["revoke", *base, key_id]) == 1  # yok


def test_backend_is_required(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        main(["list"])
    assert "--backend" in capsys.readouterr().err


def test_open_key_store_file(tmp_path: Path) -> None:
    store = open_key_store("parquet", keys_file=tmp_path / "k.json")
    assert isinstance(store, ApiKeyFileStore)
    with pytest.raises(ValueError, match="bilinmiyor"):
        open_key_store("sqlite", keys_file=tmp_path / "k.json")
