from nf_pipelines.names import short, unique_labels


def test_short_and_unique_labels() -> None:
    assert short("Virgil van Dijk") == "Virgil van Dijk"
    assert short("Alexis Alejandro Sánchez Sánchez") == "A. Sánchez"
    labels = unique_labels(
        {"1": "David Josué Jiménez Silva", "2": "Danilo Luiz da Silva", "3": "Kevin De Bruyne"}
    )
    assert labels == {
        "1": "David Josué Jiménez Silva",
        "2": "Danilo Luiz da Silva",
        "3": "Kevin De Bruyne",
    }
