# Faz 0a — Monorepo İskeleti ve `nf_core` Uygulama Planı

> **Ajanlar için:** Görev görev uygula (superpowers:executing-plans veya subagent-driven-development). Adımlar `- [ ]` kutularıyla işaretlenir; biten adımı `- [x]` yap.

**Amaç:** Python monorepo iskeletini, araç zincirini (uv, ruff, mypy, pytest, CI) ve `nf_core` paketini (kanonik model, yetenek sistemi, registry, köken/önbellek anahtarı) kurmak.

**Mimari:** `uv` workspace; her katman `packages/<ad>/` altında `src/` düzeninde ayrı bir Python paketi. `nf_core` hiçbir `nf_*` paketine bağımlı değildir ve dosya/ağ/veritabanı erişimi yapmaz (mimari ilke 2). Tüm kanonik tipler donmuş (frozen) Pydantic modelleridir.

**Teknoloji:** Python 3.12, uv workspace, Pydantic v2, pytest, ruff, mypy (strict + pydantic eklentisi), GitHub Actions.

## Genel Kısıtlar

- Python `>=3.12` (sistemdeki 3.10 kullanılmaz; `uv python install 3.12`).
- Kanonik saha: 105 × 68 m, hücum soldan sağa; aksiyon formatı SPADL temellidir.
- `nf_core` yalnızca `pydantic` dışa bağımlılığına sahiptir.
- Kod tanımlayıcıları İngilizce, yorum ve hata mesajları Türkçe.
- Her commit mesajı şu satırla biter: `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`
- Ayrıntılı tasarım: `docs/mimari.md` ("Veri katmanı", "Kod organizasyonu" bölümleri).
- Kapsam dışı (sonraki planlar): `import-linter` sözleşmeleri ve Wyscout adaptörü (0b, ilk paketler arası bağımlılık orada doğar), possession/faz etiketleme algoritması (0c), toplu veri taşıma biçimi (DataFrame/Arrow şeması — 0b'de karar verilir; Pydantic modelleri şemanın kaynağıdır).

## Dosya Haritası

```text
pyproject.toml                         # workspace kökü + ruff/mypy/pytest ayarları
.python-version                        # 3.12
README.md                              # kısa: ne, nasıl kurulur, belge yolları
CLAUDE.md                              # kısa proje kuralları + yollar
.claude/settings.json                  # okunmaması gereken klasörler (deny)
.github/workflows/ci.yml               # ruff + mypy + pytest
packages/nf_core/
├── pyproject.toml
├── src/nf_core/
│   ├── __init__.py                    # yayınlanan arayüz (public API)
│   ├── py.typed
│   ├── capabilities.py                # Capability, missing_capabilities
│   ├── registry.py                    # Registry, RegistryEntry, RegistryError
│   ├── provenance.py                  # Provenance.cache_key
│   └── models/
│       ├── __init__.py
│       ├── base.py                    # CanonicalModel
│       ├── entities.py                # Competition, Season, Team, Player, Match
│       ├── lineup.py                  # Appearance
│       ├── phase.py                   # Phase
│       ├── action.py                  # Action + SPADL enum'ları
│       └── match_data.py              # MatchData (adaptör çıktı sözleşmesi)
└── tests/
    ├── test_smoke.py
    ├── test_capabilities.py
    ├── test_entities.py
    ├── test_action.py
    ├── test_match_data.py
    ├── test_registry.py
    └── test_provenance.py
```

---

### Görev 1: Workspace iskeleti ve araç zinciri

**Dosyalar:**
- Oluştur: `pyproject.toml`, `.python-version`, `README.md`, `CLAUDE.md`, `.claude/settings.json`
- Oluştur: `packages/nf_core/pyproject.toml`, `packages/nf_core/src/nf_core/__init__.py`, `packages/nf_core/src/nf_core/py.typed`
- Test: `packages/nf_core/tests/test_smoke.py`

**Arayüzler:**
- Üretir: `nf_core.__version__: str == "0.1.0"`; komutlar `uv run pytest`, `uv run ruff check .`, `uv run mypy`

- [ ] **Adım 1: Python 3.12 kur ve sabitle**

```bash
uv python install 3.12
echo 3.12 > .python-version
```

- [ ] **Adım 2: Kök `pyproject.toml`**

```toml
[project]
name = "netfootball"
version = "0.0.0"
requires-python = ">=3.12"
dependencies = ["nf-core"]

[tool.uv.sources]
nf-core = { workspace = true }

[tool.uv.workspace]
members = ["packages/*"]

[dependency-groups]
dev = ["pytest>=8.3", "ruff>=0.8", "mypy>=1.13"]

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B", "SIM"]

[tool.mypy]
python_version = "3.12"
strict = true
plugins = ["pydantic.mypy"]
files = ["packages/*/src"]

[tool.pytest.ini_options]
testpaths = ["packages"]
addopts = "--import-mode=importlib -q"
```

- [ ] **Adım 3: `packages/nf_core/pyproject.toml`**

```toml
[project]
name = "nf-core"
version = "0.1.0"
description = "Kanonik model, sözleşmeler ve registry — saf çekirdek"
requires-python = ">=3.12"
dependencies = ["pydantic>=2.8"]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/nf_core"]
```

- [ ] **Adım 4: Başarısız smoke testi yaz** — `packages/nf_core/tests/test_smoke.py`

```python
import nf_core


def test_version() -> None:
    assert nf_core.__version__ == "0.1.0"
```

- [ ] **Adım 5: Paketi oluştur**

`packages/nf_core/src/nf_core/__init__.py`:

```python
"""netfootball çekirdeği: kanonik model, sözleşmeler, registry. G/Ç yapmaz."""

__version__ = "0.1.0"
```

`packages/nf_core/src/nf_core/py.typed`: boş dosya.

- [ ] **Adım 6: Kur ve doğrula**

Çalıştır: `uv sync --all-packages && uv run pytest && uv run ruff check . && uv run ruff format --check . && uv run mypy`
Beklenen: `1 passed`, ruff hatasız, mypy `Success: no issues found`.

- [ ] **Adım 7: Proje belgeleri ve ayarlar**

`README.md`:

```markdown
# netfootball — Futbol Ağ Zekâsı Platformu

Maç verisinden pas/savunma ağları kurup oyuncu rolü, vazgeçilmezlik, benzerlik ve uyum analizi yapan platform.

## Kurulum

    uv sync --all-packages
    uv run pytest

Gizli ayarlar için `.env.example` dosyasını `.env` olarak kopyala.

## Belgeler

- Mimari: `docs/mimari.md`
- Karar kayıtları: `docs/adr/`
- Uygulama planları: `docs/plans/`
```

`CLAUDE.md`:

```markdown
# netfootball — proje kuralları

- Mimari: `docs/mimari.md` (yalnızca ilgili bölümü oku). Kararlar: `docs/adr/`. Planlar: `docs/plans/`.
- Paketler `packages/<ad>/src/<ad>/`, testler `packages/<ad>/tests/`. Bağımlılık tek yönlü; `nf_core` hiçbir `nf_*` paketini import etmez.
- Çekirdek saftır: `nf_core`, `nf_graph`, `nf_engines` dosya/ağ/DB erişimi yapmaz. G/Ç yalnızca `nf_adapters`, `nf_storage`.
- Yeni builder/metrik/motor = yeni dosya + registry dekoratörü; mevcut kod değişmez.
- Komutlar: `uv run pytest`, `uv run ruff check .`, `uv run ruff format .`, `uv run mypy`.
- Gizli bilgiler `.env` (git'e girmez). Kod tanımlayıcıları İngilizce, yorum/hata mesajları Türkçe.
```

`.claude/settings.json`:

```json
{
  "permissions": {
    "deny": [
      "Read(./.venv/**)",
      "Read(./node_modules/**)",
      "Read(./data/**)",
      "Read(./**/*.parquet)",
      "Read(./mlruns/**)",
      "Read(./.env)"
    ]
  }
}
```

- [ ] **Adım 8: Commit**

```bash
git add pyproject.toml uv.lock .python-version README.md CLAUDE.md .claude/settings.json packages/nf_core
git commit -m "build: uv workspace iskeleti ve nf_core paketi"
```

---

### Görev 2: Yetenek (capability) sistemi

**Dosyalar:**
- Oluştur: `packages/nf_core/src/nf_core/capabilities.py`
- Değiştir: `packages/nf_core/src/nf_core/__init__.py`
- Test: `packages/nf_core/tests/test_capabilities.py`

**Arayüzler:**
- Üretir: `Capability(StrEnum)` değerleri `events, lineups, freeze_frames, tracking, transfers, market_values`; `missing_capabilities(required: Iterable[Capability], available: Iterable[Capability]) -> frozenset[Capability]`

- [ ] **Adım 1: Başarısız test**

```python
from nf_core import Capability, missing_capabilities


def test_capability_values_are_stable_strings() -> None:
    assert Capability.EVENTS == "events"
    assert Capability("freeze_frames") is Capability.FREEZE_FRAMES


def test_missing_capabilities_none_missing() -> None:
    assert missing_capabilities([Capability.EVENTS], [Capability.EVENTS, Capability.LINEUPS]) == frozenset()


def test_missing_capabilities_reports_gap() -> None:
    got = missing_capabilities(
        [Capability.EVENTS, Capability.TRACKING], [Capability.EVENTS]
    )
    assert got == frozenset({Capability.TRACKING})
```

- [ ] **Adım 2: Çalıştır, başarısız olduğunu gör**

Çalıştır: `uv run pytest packages/nf_core/tests/test_capabilities.py`
Beklenen: `ImportError: cannot import name 'Capability'`

- [ ] **Adım 3: Uygula** — `capabilities.py`

```python
"""Veri yetenekleri: bir veri setinin ne içerdiği ve bir modülün neye ihtiyaç duyduğu."""

from collections.abc import Iterable
from enum import StrEnum


class Capability(StrEnum):
    EVENTS = "events"
    LINEUPS = "lineups"
    FREEZE_FRAMES = "freeze_frames"
    TRACKING = "tracking"
    TRANSFERS = "transfers"
    MARKET_VALUES = "market_values"


def missing_capabilities(
    required: Iterable[Capability], available: Iterable[Capability]
) -> frozenset[Capability]:
    """`required` içinde olup `available` içinde olmayan yetenekler."""
    return frozenset(required) - frozenset(available)
```

`__init__.py` sonuna ekle:

```python
from nf_core.capabilities import Capability, missing_capabilities

__all__ = ["Capability", "__version__", "missing_capabilities"]
```

- [ ] **Adım 4: Testler + kalite**

Çalıştır: `uv run pytest && uv run ruff check . && uv run mypy`
Beklenen: tümü geçer.

- [ ] **Adım 5: Commit** — `git commit -m "feat(nf_core): yetenek sistemi"`

---

### Görev 3: Kimlik varlıkları ve kadro (Competition, Season, Team, Player, Match, Appearance)

**Dosyalar:**
- Oluştur: `models/__init__.py`, `models/base.py`, `models/entities.py`, `models/lineup.py`
- Değiştir: `nf_core/__init__.py`
- Test: `packages/nf_core/tests/test_entities.py`

**Arayüzler:**
- Üretir: `CanonicalModel` (frozen, extra="forbid"); `Competition(competition_id, name, country=None, external_ids={})`, `Season(season_id, competition_id, name, external_ids={})`, `Team(team_id, name, external_ids={})`, `Player(player_id, name, birth_date=None, external_ids={})`, `Match(match_id, competition_id, season_id, home_team_id, away_team_id, kickoff=None, home_score=None, away_score=None, external_ids={})`, `Appearance(match_id, team_id, player_id, is_starter, minute_in, minute_out, position=None)` + `.minutes_played: int`

- [ ] **Adım 1: Başarısız test**

```python
import pytest
from pydantic import ValidationError

from nf_core import Appearance, Match, Player


def _match(**kw: object) -> Match:
    base: dict[str, object] = {
        "match_id": "m1",
        "competition_id": "c1",
        "season_id": "s1",
        "home_team_id": "t1",
        "away_team_id": "t2",
    }
    base.update(kw)
    return Match(**base)  # type: ignore[arg-type]


def test_external_ids_map_provider_to_id() -> None:
    p = Player(player_id="p1", name="Arda", external_ids={"wyscout": "123", "transfermarkt": "9"})
    assert p.external_ids["wyscout"] == "123"


def test_models_are_frozen() -> None:
    p = Player(player_id="p1", name="Arda")
    with pytest.raises(ValidationError):
        p.name = "X"  # type: ignore[misc]


def test_unknown_fields_rejected() -> None:
    with pytest.raises(ValidationError):
        Player(player_id="p1", name="Arda", wyscout_id="1")  # type: ignore[call-arg]


def test_match_home_and_away_must_differ() -> None:
    with pytest.raises(ValidationError, match="ev sahibi ve deplasman"):
        _match(away_team_id="t1")


def test_appearance_minutes() -> None:
    a = Appearance(match_id="m1", team_id="t1", player_id="p1", is_starter=True, minute_in=0, minute_out=67)
    assert a.minutes_played == 67


def test_appearance_out_before_in_rejected() -> None:
    with pytest.raises(ValidationError):
        Appearance(match_id="m1", team_id="t1", player_id="p1", is_starter=False, minute_in=70, minute_out=60)
```

- [ ] **Adım 2: Çalıştır, başarısız olduğunu gör** — Beklenen: `ImportError`

- [ ] **Adım 3: Uygula**

`models/base.py`:

```python
from pydantic import BaseModel, ConfigDict


class CanonicalModel(BaseModel):
    """Tüm kanonik tiplerin tabanı: değişmez, bilinmeyen alanı reddeder."""

    model_config = ConfigDict(frozen=True, extra="forbid")
```

`models/entities.py`:

```python
"""Kimlik ve üst veri varlıkları. `external_ids`: sağlayıcı adı -> o sağlayıcıdaki kimlik."""

from datetime import date, datetime
from typing import Self

from pydantic import Field, model_validator

from nf_core.models.base import CanonicalModel


class Competition(CanonicalModel):
    competition_id: str
    name: str
    country: str | None = None
    external_ids: dict[str, str] = Field(default_factory=dict)


class Season(CanonicalModel):
    season_id: str
    competition_id: str
    name: str
    external_ids: dict[str, str] = Field(default_factory=dict)


class Team(CanonicalModel):
    team_id: str
    name: str
    external_ids: dict[str, str] = Field(default_factory=dict)


class Player(CanonicalModel):
    player_id: str
    name: str
    birth_date: date | None = None
    external_ids: dict[str, str] = Field(default_factory=dict)


class Match(CanonicalModel):
    match_id: str
    competition_id: str
    season_id: str
    home_team_id: str
    away_team_id: str
    kickoff: datetime | None = None
    home_score: int | None = Field(default=None, ge=0)
    away_score: int | None = Field(default=None, ge=0)
    external_ids: dict[str, str] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _teams_differ(self) -> Self:
        if self.home_team_id == self.away_team_id:
            raise ValueError("ev sahibi ve deplasman takımı aynı olamaz")
        return self
```

`models/lineup.py`:

```python
from typing import Self

from pydantic import Field, model_validator

from nf_core.models.base import CanonicalModel


class Appearance(CanonicalModel):
    """Bir oyuncunun bir maçta sahada kaldığı dakika aralığı."""

    match_id: str
    team_id: str
    player_id: str
    is_starter: bool
    minute_in: int = Field(ge=0)
    minute_out: int = Field(ge=0)
    position: str | None = None

    @model_validator(mode="after")
    def _out_after_in(self) -> Self:
        if self.minute_out < self.minute_in:
            raise ValueError("çıkış dakikası giriş dakikasından önce olamaz")
        return self

    @property
    def minutes_played(self) -> int:
        return self.minute_out - self.minute_in
```

`models/__init__.py`:

```python
from nf_core.models.base import CanonicalModel
from nf_core.models.entities import Competition, Match, Player, Season, Team
from nf_core.models.lineup import Appearance

__all__ = ["Appearance", "CanonicalModel", "Competition", "Match", "Player", "Season", "Team"]
```

`nf_core/__init__.py` içindeki import ve `__all__`'a bu yedi adı ekle (`from nf_core.models import ...`).

- [ ] **Adım 4: Testler + kalite** — `uv run pytest && uv run ruff check . && uv run mypy`

- [ ] **Adım 5: Commit** — `git commit -m "feat(nf_core): kimlik varlıkları ve kadro"`

---

### Görev 4: Faz ve Aksiyon (SPADL temelli)

**Dosyalar:**
- Oluştur: `models/phase.py`, `models/action.py`
- Değiştir: `models/__init__.py`, `nf_core/__init__.py`
- Test: `packages/nf_core/tests/test_action.py`

**Arayüzler:**
- Üretir: `Phase(StrEnum)`: `build_up, attack, defence, transition_to_attack, transition_to_defence, set_piece`; `ActionType`, `ActionResult`, `BodyPart` (StrEnum, SPADL adları); `PITCH_LENGTH = 105.0`, `PITCH_WIDTH = 68.0`; `Action(action_id, match_id, period_id, time_seconds, team_id, player_id, action_type, result, bodypart, start_x, start_y, end_x, end_y, possession_id=None, phase=None)`

- [ ] **Adım 1: Başarısız test**

```python
import pytest
from pydantic import ValidationError

from nf_core import PITCH_LENGTH, PITCH_WIDTH, Action, ActionResult, ActionType, BodyPart, Phase


def _action(**kw: object) -> Action:
    base: dict[str, object] = {
        "action_id": 0,
        "match_id": "m1",
        "period_id": 1,
        "time_seconds": 12.5,
        "team_id": "t1",
        "player_id": "p1",
        "action_type": "pass",
        "result": "success",
        "bodypart": "foot",
        "start_x": 52.5,
        "start_y": 34.0,
        "end_x": 70.0,
        "end_y": 20.0,
    }
    base.update(kw)
    return Action(**base)  # type: ignore[arg-type]


def test_pitch_is_105_by_68() -> None:
    assert (PITCH_LENGTH, PITCH_WIDTH) == (105.0, 68.0)


def test_action_parses_spadl_names() -> None:
    a = _action()
    assert a.action_type is ActionType.PASS
    assert a.result is ActionResult.SUCCESS
    assert a.bodypart is BodyPart.FOOT
    assert a.phase is None and a.possession_id is None


@pytest.mark.parametrize("field,value", [("start_x", 105.1), ("end_y", -0.1), ("start_y", 68.5)])
def test_coordinates_must_be_on_pitch(field: str, value: float) -> None:
    with pytest.raises(ValidationError):
        _action(**{field: value})


def test_unknown_action_type_rejected() -> None:
    with pytest.raises(ValidationError):
        _action(action_type="backheel_magic")


def test_phase_values() -> None:
    assert {p.value for p in Phase} == {
        "build_up", "attack", "defence", "transition_to_attack", "transition_to_defence", "set_piece",
    }
    assert _action(phase="set_piece").phase is Phase.SET_PIECE
```

- [ ] **Adım 2: Çalıştır, başarısız olduğunu gör** — Beklenen: `ImportError`

- [ ] **Adım 3: Uygula**

`models/phase.py`:

```python
from enum import StrEnum


class Phase(StrEnum):
    """Oyun fazı; aksiyonu yapan takımın bakış açısından."""

    BUILD_UP = "build_up"  # kurulum
    ATTACK = "attack"  # hücum
    DEFENCE = "defence"  # savunma
    TRANSITION_TO_ATTACK = "transition_to_attack"  # hücuma geçiş
    TRANSITION_TO_DEFENCE = "transition_to_defence"  # savunmaya geçiş
    SET_PIECE = "set_piece"  # duran top
```

`models/action.py`:

```python
"""Tek bir saha olayı. SPADL temelli; koordinatlar 105x68 m, hücum soldan sağa."""

from enum import StrEnum

from pydantic import Field

from nf_core.models.base import CanonicalModel
from nf_core.models.phase import Phase

PITCH_LENGTH = 105.0
PITCH_WIDTH = 68.0


class ActionType(StrEnum):
    PASS = "pass"
    CROSS = "cross"
    THROW_IN = "throw_in"
    FREEKICK_CROSSED = "freekick_crossed"
    FREEKICK_SHORT = "freekick_short"
    CORNER_CROSSED = "corner_crossed"
    CORNER_SHORT = "corner_short"
    TAKE_ON = "take_on"
    FOUL = "foul"
    TACKLE = "tackle"
    INTERCEPTION = "interception"
    SHOT = "shot"
    SHOT_PENALTY = "shot_penalty"
    SHOT_FREEKICK = "shot_freekick"
    KEEPER_SAVE = "keeper_save"
    KEEPER_CLAIM = "keeper_claim"
    KEEPER_PUNCH = "keeper_punch"
    KEEPER_PICK_UP = "keeper_pick_up"
    CLEARANCE = "clearance"
    BAD_TOUCH = "bad_touch"
    NON_ACTION = "non_action"
    DRIBBLE = "dribble"
    GOALKICK = "goalkick"


class ActionResult(StrEnum):
    FAIL = "fail"
    SUCCESS = "success"
    OFFSIDE = "offside"
    OWNGOAL = "owngoal"
    YELLOW_CARD = "yellow_card"
    RED_CARD = "red_card"


class BodyPart(StrEnum):
    FOOT = "foot"
    HEAD = "head"
    OTHER = "other"
    HEAD_OTHER = "head/other"
    FOOT_LEFT = "foot_left"
    FOOT_RIGHT = "foot_right"


class Action(CanonicalModel):
    action_id: int = Field(ge=0, description="Maç içinde artan sıra numarası")
    match_id: str
    period_id: int = Field(ge=1, le=5)
    time_seconds: float = Field(ge=0)
    team_id: str
    player_id: str | None
    action_type: ActionType
    result: ActionResult
    bodypart: BodyPart
    start_x: float = Field(ge=0, le=PITCH_LENGTH)
    start_y: float = Field(ge=0, le=PITCH_WIDTH)
    end_x: float = Field(ge=0, le=PITCH_LENGTH)
    end_y: float = Field(ge=0, le=PITCH_WIDTH)
    possession_id: int | None = None
    phase: Phase | None = None
```

`models/__init__.py` ve `nf_core/__init__.py` dışa aktarımlarına `Action, ActionResult, ActionType, BodyPart, Phase, PITCH_LENGTH, PITCH_WIDTH` ekle.

- [ ] **Adım 4: Testler + kalite** — `uv run pytest && uv run ruff check . && uv run mypy`

- [ ] **Adım 5: Commit** — `git commit -m "feat(nf_core): SPADL temelli aksiyon ve faz"`

---

### Görev 5: `MatchData` — adaptör çıktı sözleşmesi

**Dosyalar:**
- Oluştur: `models/match_data.py`
- Değiştir: `models/__init__.py`, `nf_core/__init__.py`
- Test: `packages/nf_core/tests/test_match_data.py`

**Arayüzler:**
- Tüketir: `Match`, `Appearance`, `Action`, `Capability`
- Üretir: `MatchData(match: Match, capabilities: frozenset[Capability], appearances: tuple[Appearance, ...] = (), actions: tuple[Action, ...] = ())`. 0b'deki her adaptör maç başına bunu üretir.

- [ ] **Adım 1: Başarısız test**

```python
import pytest
from pydantic import ValidationError

from nf_core import Action, Appearance, Capability, Match, MatchData

MATCH = Match(match_id="m1", competition_id="c1", season_id="s1", home_team_id="t1", away_team_id="t2")


def _action(action_id: int, **kw: object) -> Action:
    base: dict[str, object] = {
        "action_id": action_id, "match_id": "m1", "period_id": 1, "time_seconds": float(action_id),
        "team_id": "t1", "player_id": "p1", "action_type": "pass", "result": "success",
        "bodypart": "foot", "start_x": 10.0, "start_y": 10.0, "end_x": 20.0, "end_y": 20.0,
    }
    base.update(kw)
    return Action(**base)  # type: ignore[arg-type]


def _app(**kw: object) -> Appearance:
    base: dict[str, object] = {
        "match_id": "m1", "team_id": "t1", "player_id": "p1",
        "is_starter": True, "minute_in": 0, "minute_out": 90,
    }
    base.update(kw)
    return Appearance(**base)  # type: ignore[arg-type]


def test_valid_match_data() -> None:
    md = MatchData(
        match=MATCH,
        capabilities=frozenset({Capability.EVENTS, Capability.LINEUPS}),
        appearances=(_app(),),
        actions=(_action(0), _action(1)),
    )
    assert len(md.actions) == 2


def test_actions_require_events_capability() -> None:
    with pytest.raises(ValidationError, match="events"):
        MatchData(match=MATCH, capabilities=frozenset(), actions=(_action(0),))


def test_appearances_require_lineups_capability() -> None:
    with pytest.raises(ValidationError, match="lineups"):
        MatchData(match=MATCH, capabilities=frozenset({Capability.EVENTS}), appearances=(_app(),))


def test_records_must_belong_to_same_match() -> None:
    with pytest.raises(ValidationError, match="aynı maç"):
        MatchData(match=MATCH, capabilities=frozenset({Capability.EVENTS}), actions=(_action(0, match_id="m2"),))


def test_team_must_be_in_match() -> None:
    with pytest.raises(ValidationError, match="takım"):
        MatchData(match=MATCH, capabilities=frozenset({Capability.EVENTS}), actions=(_action(0, team_id="t9"),))


def test_action_ids_strictly_increasing() -> None:
    with pytest.raises(ValidationError, match="artan"):
        MatchData(match=MATCH, capabilities=frozenset({Capability.EVENTS}), actions=(_action(1), _action(1)))
```

- [ ] **Adım 2: Çalıştır, başarısız olduğunu gör** — Beklenen: `ImportError`

- [ ] **Adım 3: Uygula** — `models/match_data.py`

```python
"""Bir adaptörün tek maç için ürettiği kanonik paket."""

from typing import Self

from pydantic import model_validator

from nf_core.capabilities import Capability
from nf_core.models.action import Action
from nf_core.models.base import CanonicalModel
from nf_core.models.entities import Match
from nf_core.models.lineup import Appearance


class MatchData(CanonicalModel):
    match: Match
    capabilities: frozenset[Capability]
    appearances: tuple[Appearance, ...] = ()
    actions: tuple[Action, ...] = ()

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        if self.actions and Capability.EVENTS not in self.capabilities:
            raise ValueError("aksiyon var ama 'events' yeteneği beyan edilmemiş")
        if self.appearances and Capability.LINEUPS not in self.capabilities:
            raise ValueError("kadro var ama 'lineups' yeteneği beyan edilmemiş")

        match_id = self.match.match_id
        records = (*self.actions, *self.appearances)
        if any(r.match_id != match_id for r in records):
            raise ValueError("tüm kayıtlar aynı maça ait olmalı")

        teams = {self.match.home_team_id, self.match.away_team_id}
        if any(r.team_id not in teams for r in records):
            raise ValueError("kayıttaki takım bu maçta oynamıyor")

        ids = [a.action_id for a in self.actions]
        if any(b <= a for a, b in zip(ids, ids[1:], strict=False)):
            raise ValueError("action_id'ler kesin artan sırada olmalı")
        return self
```

Dışa aktarımlara `MatchData` ekle.

- [ ] **Adım 4: Testler + kalite** — `uv run pytest && uv run ruff check . && uv run mypy`

- [ ] **Adım 5: Commit** — `git commit -m "feat(nf_core): MatchData adaptör sözleşmesi"`

---

### Görev 6: Registry (eklenti kayıt defteri)

**Dosyalar:**
- Oluştur: `packages/nf_core/src/nf_core/registry.py`
- Değiştir: `nf_core/__init__.py`
- Test: `packages/nf_core/tests/test_registry.py`

**Arayüzler:**
- Tüketir: `Capability`
- Üretir: `Registry[T](kind: str)` — `.register(name, *, requires=(), version="0.1.0") -> Callable[[T], T]`, `.get(name) -> RegistryEntry[T]`, `.names() -> list[str]`, `.available(caps) -> list[str]`, `.unavailable(caps) -> dict[str, frozenset[Capability]]`; `RegistryEntry[T](name, obj, requires, version)`; `RegistryError`. Faz 1'de `nf_graph` bunu `builders = Registry[...]("builder")` olarak örnekler.

- [ ] **Adım 1: Başarısız test**

```python
from collections.abc import Callable

import pytest

from nf_core import Capability, Registry, RegistryError


def _registry() -> Registry[Callable[[], str]]:
    return Registry[Callable[[], str]]("builder")


def test_register_and_get() -> None:
    reg = _registry()

    @reg.register("pass_network", requires={Capability.EVENTS}, version="1.2.0")
    def build() -> str:
        return "ok"

    entry = reg.get("pass_network")
    assert entry.obj is build and entry.obj() == "ok"
    assert entry.requires == frozenset({Capability.EVENTS})
    assert entry.version == "1.2.0"


def test_duplicate_name_rejected() -> None:
    reg = _registry()
    reg.register("a")(lambda: "1")
    with pytest.raises(RegistryError, match="zaten kayıtlı"):
        reg.register("a")(lambda: "2")


def test_unknown_name_lists_known() -> None:
    reg = _registry()
    reg.register("a")(lambda: "1")
    with pytest.raises(RegistryError, match=r"\['a'\]"):
        reg.get("b")


def test_available_filters_by_capability() -> None:
    reg = _registry()
    reg.register("pass_network", requires={Capability.EVENTS})(lambda: "")
    reg.register("cover_network", requires={Capability.EVENTS, Capability.FREEZE_FRAMES})(lambda: "")

    caps = {Capability.EVENTS, Capability.LINEUPS}
    assert reg.names() == ["cover_network", "pass_network"]
    assert reg.available(caps) == ["pass_network"]
    assert reg.unavailable(caps) == {"cover_network": frozenset({Capability.FREEZE_FRAMES})}
```

- [ ] **Adım 2: Çalıştır, başarısız olduğunu gör** — Beklenen: `ImportError`

- [ ] **Adım 3: Uygula** — `registry.py`

```python
"""Eklenti kayıt defteri: builder, metrik, motor ve adaptörler dekoratörle kaydolur."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass

from nf_core.capabilities import Capability


class RegistryError(Exception):
    pass


@dataclass(frozen=True)
class RegistryEntry[T]:
    name: str
    obj: T
    requires: frozenset[Capability]
    version: str


class Registry[T]:
    def __init__(self, kind: str) -> None:
        self.kind = kind
        self._entries: dict[str, RegistryEntry[T]] = {}

    def register(
        self, name: str, *, requires: Iterable[Capability] = (), version: str = "0.1.0"
    ) -> Callable[[T], T]:
        def decorator(obj: T) -> T:
            if name in self._entries:
                raise RegistryError(f"{self.kind} '{name}' zaten kayıtlı")
            self._entries[name] = RegistryEntry(name, obj, frozenset(requires), version)
            return obj

        return decorator

    def get(self, name: str) -> RegistryEntry[T]:
        try:
            return self._entries[name]
        except KeyError:
            raise RegistryError(
                f"{self.kind} '{name}' bulunamadı. Kayıtlı: {self.names()}"
            ) from None

    def names(self) -> list[str]:
        return sorted(self._entries)

    def available(self, capabilities: Iterable[Capability]) -> list[str]:
        caps = frozenset(capabilities)
        return [n for n in self.names() if self._entries[n].requires <= caps]

    def unavailable(self, capabilities: Iterable[Capability]) -> dict[str, frozenset[Capability]]:
        caps = frozenset(capabilities)
        return {
            n: self._entries[n].requires - caps
            for n in self.names()
            if not self._entries[n].requires <= caps
        }
```

Dışa aktarımlara `Registry, RegistryEntry, RegistryError` ekle.

- [ ] **Adım 4: Testler + kalite** — `uv run pytest && uv run ruff check . && uv run mypy`

- [ ] **Adım 5: Commit** — `git commit -m "feat(nf_core): eklenti registry'si"`

---

### Görev 7: Köken (provenance) ve önbellek anahtarı

**Dosyalar:**
- Oluştur: `packages/nf_core/src/nf_core/provenance.py`
- Değiştir: `nf_core/__init__.py`
- Test: `packages/nf_core/tests/test_provenance.py`

**Arayüzler:**
- Üretir: `Provenance(data_version: str, algorithm: str, algorithm_version: str, params: dict[str, JsonValue] = {})` + `.cache_key() -> str` (64 karakter sha256 hex). Mimari ilke 7: aynı üçlü → aynı anahtar.

- [ ] **Adım 1: Başarısız test**

```python
from nf_core import Provenance


def test_same_inputs_same_key_regardless_of_param_order() -> None:
    a = Provenance(data_version="wy-2018", algorithm="pagerank", algorithm_version="1.0", params={"alpha": 0.85, "w": "xt"})
    b = Provenance(data_version="wy-2018", algorithm="pagerank", algorithm_version="1.0", params={"w": "xt", "alpha": 0.85})
    assert a.cache_key() == b.cache_key()
    assert len(a.cache_key()) == 64


def test_any_change_changes_key() -> None:
    base = Provenance(data_version="d1", algorithm="x", algorithm_version="1.0", params={"k": 1})
    variants = [
        base.model_copy(update={"data_version": "d2"}),
        base.model_copy(update={"algorithm_version": "1.1"}),
        base.model_copy(update={"params": {"k": 2}}),
    ]
    assert all(v.cache_key() != base.cache_key() for v in variants)
```

- [ ] **Adım 2: Çalıştır, başarısız olduğunu gör** — Beklenen: `ImportError`

- [ ] **Adım 3: Uygula** — `provenance.py`

```python
"""Her sonucun kökeni: veri versiyonu + algoritma versiyonu + parametreler."""

import hashlib
import json

from pydantic import Field, JsonValue

from nf_core.models.base import CanonicalModel


class Provenance(CanonicalModel):
    data_version: str
    algorithm: str
    algorithm_version: str
    params: dict[str, JsonValue] = Field(default_factory=dict)

    def cache_key(self) -> str:
        """Alan ve parametre sırasından bağımsız, kararlı sha256 anahtarı."""
        payload = json.dumps(
            self.model_dump(mode="json"), sort_keys=True, separators=(",", ":"), ensure_ascii=False
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()
```

Dışa aktarımlara `Provenance` ekle.

- [ ] **Adım 4: Testler + kalite** — `uv run pytest && uv run ruff check . && uv run mypy`

- [ ] **Adım 5: Commit** — `git commit -m "feat(nf_core): köken ve önbellek anahtarı"`

---

### Görev 8: CI (GitHub Actions)

**Dosyalar:**
- Oluştur: `.github/workflows/ci.yml`

- [ ] **Adım 1: Workflow**

```yaml
name: ci

on:
  push:
    branches: [main]
  pull_request:

jobs:
  python:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v6
      - run: uv python install
      - run: uv sync --all-packages --locked
      - run: uv run ruff check .
      - run: uv run ruff format --check .
      - run: uv run mypy
      - run: uv run pytest
```

- [ ] **Adım 2: Yerelde aynı komutları çalıştır**

Çalıştır: `uv sync --all-packages --locked && uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest`
Beklenen: tümü yeşil; pytest toplam 25+ test geçer.

- [ ] **Adım 3: Commit ve push**

```bash
git add .github/workflows/ci.yml
git commit -m "ci: ruff, mypy ve pytest"
git push
```

- [ ] **Adım 4: CI sonucunu doğrula** — `gh run list --limit 1` (gh yoksa GitHub'da Actions sekmesi). Beklenen: `completed success`.

---

## Sonraki planlar (bu plan bittiğinde yazılacak)

- **0b — Wyscout açık veri adaptörü:** `nf_adapters` paketi, veri indirme (`data/raw/`, git'e girmez), `socceraction`/`kloppy` ile SPADL dönüşümü → `MatchData`; adaptör sözleşme testleri; toplu taşıma biçimi (DataFrame/Arrow) kararı; `import-linter` ile ilk paketler arası kural (`nf_core` → hiçbir `nf_*`).
- **0c — Possession ve faz etiketleme:** `possession_id` ve `Phase` atama kuralları, oyuncak maç dizileriyle testler.
