"""AuthService: anahtar üretimi, yalnızca özetin saklanması, doğrulama ve iptal."""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from nf_services import AuthService, SessionOut, hash_api_key
from nf_storage.api_keys import ApiKeyFileStore


@pytest.fixture
def auth(tmp_path: Path) -> AuthService:
    return AuthService(ApiKeyFileStore(tmp_path / "api_keys.json"))


def test_issue_stores_only_hash(auth: AuthService, tmp_path: Path) -> None:
    issued = auth.issue("club_a", "analist", now=datetime(2026, 12, 6, 10, tzinfo=UTC))
    assert issued.api_key.startswith("nf_") and len(issued.api_key) >= 40
    assert issued.api_key not in repr(issued)
    assert issued.record == {
        "key_id": hash_api_key(issued.api_key)[:12],
        "key_hash": hash_api_key(issued.api_key),
        "tenant_id": "club_a",
        "label": "analist",
        "created_at": "2026-12-06T10:00:00+00:00",
    }
    assert issued.api_key not in (tmp_path / "api_keys.json").read_text(encoding="utf-8")


def test_authenticate_resolves_tenant(auth: AuthService) -> None:
    a = auth.issue("club_a", "analist").api_key
    b = auth.issue("club_b", "scout").api_key
    assert a != b
    assert auth.authenticate(a) == SessionOut(tenant_id="club_a", label="analist")
    assert auth.authenticate(b) == SessionOut(tenant_id="club_b", label="scout")


@pytest.mark.parametrize("raw", [None, "", "nf_yanlis", "baska_" + "x" * 43, "nf_" + "x" * 500])
def test_authenticate_rejects_unknown(auth: AuthService, raw: str | None) -> None:
    auth.issue("club_a", "analist")
    assert auth.authenticate(raw) is None


def test_list_hides_hash_and_revoke(auth: AuthService) -> None:
    issued = auth.issue("club_a", "analist")
    auth.issue("club_b", "scout")
    listed = auth.list()
    assert [r["label"] for r in listed] == ["analist", "scout"]
    assert all("key_hash" not in r for r in listed)
    assert auth.revoke(issued.record["key_id"]) == 1
    assert auth.authenticate(issued.api_key) is None
    assert auth.revoke(issued.record["key_id"]) == 0


def test_issue_validates_tenant_and_label(auth: AuthService) -> None:
    with pytest.raises(ValueError, match="kiracı"):
        auth.issue("../x", "analist")
    with pytest.raises(ValueError, match="etiket"):
        auth.issue("club_a", "  ")
