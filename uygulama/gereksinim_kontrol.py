"""Programın sanal ortamındaki paketleri requirements.txt ile karşılaştırır ve sonucu JSON olarak yazar.

gereksinimler.ps1 tarafından çağrılır. Paketler içe aktarılmaz (import edilmez), yalnızca kurulum
bilgilerine bakılır; bu yüzden kontrol bir saniyeden kısa sürer.
"""

import json
import os
import sys
from importlib import metadata

# Sürümü değiştirilmemesi gereken paketler: farklı sürüm kuruluysa program başlatılmaz
ZORUNLU_SURUM = {"zeyrek"}   # yazim_denetimi.zeyrek_hatasini_duzelt() bu sürümün iç yapısına göre yazıldı

GEREKSINIMLER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "requirements.txt")


def gereksinimleri_oku():
    with open(GEREKSINIMLER, encoding="utf-8") as f:
        for satir in f:
            satir = satir.split("#")[0].strip()
            if "==" in satir:
                ad, surum = satir.split("==")
                yield ad.strip(), surum.strip()


def paket_durumu(ad: str, gereken: str) -> dict:
    try:
        kurulu = metadata.version(ad)
    except metadata.PackageNotFoundError:
        return {"ad": ad, "gereken": gereken, "kurulu": None, "durum": "eksik"}
    if kurulu == gereken:
        durum = "tamam"
    else:
        durum = "eksik" if ad in ZORUNLU_SURUM else "farkli"
    return {"ad": ad, "gereken": gereken, "kurulu": kurulu, "durum": durum}


def main():
    sonuc = {
        "python": ".".join(map(str, sys.version_info[:3])),
        "paketler": [paket_durumu(ad, surum) for ad, surum in gereksinimleri_oku()],
    }
    print(json.dumps(sonuc))


if __name__ == "__main__":
    main()
