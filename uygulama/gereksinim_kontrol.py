"""Programın sanal ortamındaki paketleri requirements.txt ile karşılaştırır ve sonucu JSON olarak yazar.

gereksinimler.ps1 tarafından çağrılır. Paketler içe aktarılmaz (import edilmez), yalnızca kurulum
bilgilerine bakılır; bu yüzden kontrol bir saniyeden kısa sürer.
"""

import json
import os
import struct
import sys
from importlib import metadata

# Sürümü değiştirilmemesi gereken paketler: farklı sürüm kuruluysa program başlatılmaz
ZORUNLU_SURUM = {"zeyrek"}   # yazim_denetimi.zeyrek_hatasini_duzelt() bu sürümün iç yapısına göre yazıldı

KLASOR = os.path.dirname(os.path.abspath(__file__))
GEREKSINIMLER = os.path.join(KLASOR, "requirements.txt")              # ana paketler
KILIT = os.path.join(KLASOR, "requirements-kilit.txt")                # yan paketler dahil bütün sürümler


def gereksinimleri_oku(dosya=GEREKSINIMLER):
    with open(dosya, encoding="utf-8") as f:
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


def yan_paketler() -> dict:
    """Kilit dosyasındaki ana paketler dışındaki paketlerin (numpy, pyarrow vb.) durumu."""
    analar = {ad.lower() for ad, _ in gereksinimleri_oku()}
    yanlar = [paket_durumu(ad, s) for ad, s in gereksinimleri_oku(KILIT) if ad.lower() not in analar] \
        if os.path.exists(KILIT) else []
    return {
        "toplam": len(yanlar),
        "eksik": [p["ad"] for p in yanlar if p["durum"] == "eksik"],
        "farkli": [f'{p["ad"]} {p["kurulu"]} (test edilen {p["gereken"]})' for p in yanlar if p["durum"] == "farkli"],
    }


def main():
    sonuc = {
        "python": ".".join(map(str, sys.version_info[:3])),
        "bit": struct.calcsize("P") * 8,
        "paketler": [paket_durumu(ad, surum) for ad, surum in gereksinimleri_oku()],
        "yan_paketler": yan_paketler(),
    }
    print(json.dumps(sonuc))


if __name__ == "__main__":
    main()
