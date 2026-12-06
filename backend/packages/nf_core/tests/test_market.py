from datetime import date

import pytest
from pydantic import ValidationError

from nf_core import MarketValue, Transfer


def test_transfer_defaults_and_validation() -> None:
    t = Transfer(
        player_id="wyscout:1",
        from_team_id="wyscout:10",
        to_team_id="wyscout:20",
        date=date(2018, 1, 31),
        source="observed",
    )
    assert t.fee_eur is None and t.market_value_eur is None
    with pytest.raises(ValidationError, match="aynı"):
        Transfer(
            player_id="p",
            from_team_id="x",
            to_team_id="x",
            date=date(2018, 1, 1),
            source="observed",
        )
    with pytest.raises(ValidationError):
        Transfer(
            player_id="p",
            from_team_id=None,
            to_team_id="y",
            date=date(2018, 1, 1),
            source="observed",
            fee_eur=-1,
        )


def test_market_value_non_negative() -> None:
    assert MarketValue(player_id="p", date=date(2018, 1, 1), value_eur=5e6).team_id is None
    with pytest.raises(ValidationError):
        MarketValue(player_id="p", date=date(2018, 1, 1), value_eur=-1.0)
