from nf_adapters.transfermarkt.license import OPEN_DATA_LICENSE as TM
from nf_adapters.wyscout.license import OPEN_DATA_LICENSE as WY


def test_wyscout_open_data_requires_attribution() -> None:
    assert WY.license_id == "CC-BY-4.0"
    assert WY.attribution and "Pappalardo" in WY.attribution
    assert WY.commercial_use and WY.redistribution


def test_transfermarkt_is_conservative_until_legal_review() -> None:
    assert not TM.commercial_use
    assert not TM.redistribution
    assert TM.notes
