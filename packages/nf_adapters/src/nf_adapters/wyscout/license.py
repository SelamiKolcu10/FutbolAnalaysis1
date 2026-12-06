"""Wyscout açık veri setinin lisans etiketi (figshare, Pappalardo vd. 2019)."""

from nf_core import DataLicense

OPEN_DATA_LICENSE = DataLicense(
    license_id="CC-BY-4.0",
    name="Creative Commons Attribution 4.0 International",
    url="https://creativecommons.org/licenses/by/4.0/",
    commercial_use=True,
    redistribution=True,
    attribution=(
        "Wyscout açık veri seti — Pappalardo vd. (2019), A public data set of spatio-temporal "
        "match events in soccer competitions, Scientific Data 6, 236"
    ),
)
SOURCE = "wyscout_open"
