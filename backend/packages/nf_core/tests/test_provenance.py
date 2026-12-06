from nf_core import Provenance


def test_same_inputs_same_key_regardless_of_param_order() -> None:
    a = Provenance(
        data_version="wy-2018",
        algorithm="pagerank",
        algorithm_version="1.0",
        params={"alpha": 0.85, "w": "xt"},
    )
    b = Provenance(
        data_version="wy-2018",
        algorithm="pagerank",
        algorithm_version="1.0",
        params={"w": "xt", "alpha": 0.85},
    )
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
