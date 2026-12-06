"""SkillCorner Open Data lisans etiketi (MIT; depodaki LICENSE dosyası)."""

from nf_core import DataLicense

OPEN_DATA_LICENSE = DataLicense(
    license_id="MIT",
    name="MIT License (SkillCorner Open Data)",
    url="https://github.com/SkillCorner/opendata/blob/master/LICENSE",
    commercial_use=True,
    redistribution=True,
    attribution="SkillCorner Open Data (github.com/SkillCorner/opendata)",
    notes=(
        "MIT: telif bildirimi korunarak ticari kullanım ve dağıtım serbest. SkillCorner "
        "kullananlardan atıf rica ediyor. Sağlayıcı notu: oyuncu kimliklerinin ~%97'si doğru; "
        "yayın görüntüsünden takip (görüntü dışındaki oyuncular tahmin edilir)."
    ),
)
SOURCE = "skillcorner_open"
