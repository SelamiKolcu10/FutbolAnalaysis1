import pyarrow as pa

from nf_core import Action, Match, Player
from nf_storage.arrow_schema import arrow_schema


def test_action_schema_types_and_nullability() -> None:
    s = arrow_schema(Action)
    assert s.field("action_type").type == pa.string()
    assert s.field("start_x").type == pa.float64() and not s.field("start_x").nullable
    assert s.field("action_id").type == pa.int64()
    assert s.field("possession_id").type == pa.int64() and s.field("possession_id").nullable
    assert s.field("phase").type == pa.string() and s.field("phase").nullable
    assert s.field("player_id").nullable


def test_match_and_player_schema() -> None:
    m = arrow_schema(Match)
    assert m.field("kickoff").type == pa.timestamp("us", tz="UTC")
    assert m.field("external_ids").type == pa.map_(pa.string(), pa.string())
    assert arrow_schema(Player).field("birth_date").type == pa.date32()


def test_schema_follows_model_field_order() -> None:
    assert arrow_schema(Action).names == list(Action.model_fields)
