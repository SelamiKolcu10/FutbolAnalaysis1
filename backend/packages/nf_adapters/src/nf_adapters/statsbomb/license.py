"""StatsBomb açık veri setinin lisans etiketi (StatsBomb Public Data User Agreement)."""

from nf_core import DataLicense

OPEN_DATA_LICENSE = DataLicense(
    license_id="StatsBomb-Public-Data",
    name="StatsBomb Public Data User Agreement",
    url="https://github.com/statsbomb/open-data/blob/master/LICENSE.pdf",
    commercial_use=False,
    redistribution=False,
    attribution="StatsBomb açık verisi (github.com/statsbomb/open-data)",
    notes=(
        "Atıf zorunlu. Ticari kullanım ve ham verinin yeniden dağıtımı hukukçu onayına kadar "
        "kapalı sayılır (ihtiyatlı varsayılan)."
    ),
)
SOURCE = "statsbomb_open"
