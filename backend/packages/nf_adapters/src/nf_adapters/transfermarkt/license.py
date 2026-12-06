"""Transfermarkt açık veri setinin lisans etiketi.

Derleme (dcaribou/transfermarkt-datasets, HF aynası) CC0 olarak yayımlanmış, ama içerik
transfermarkt.com'dan kazınmış; sitenin kullanım koşulları ticari kullanımı kısıtlayabilir.
Hukukçu onayına kadar ihtiyatlı varsayılan: ticari kullanım ve yeniden dağıtım kapalı.
"""

from nf_core import DataLicense

OPEN_DATA_LICENSE = DataLicense(
    license_id="CC0-1.0",
    name="Creative Commons Zero 1.0 (derleme); kaynak site koşulları ayrıca geçerli",
    url="https://github.com/dcaribou/transfermarkt-datasets",
    commercial_use=False,
    redistribution=False,
    attribution="Transfermarkt (transfermarkt.com) — dcaribou/transfermarkt-datasets",
    notes="CC0 derleme; kaynak site koşulları hukukçu onayına kadar ihtiyatla kısıtlı sayılır",
)
SOURCE = "transfermarkt"
