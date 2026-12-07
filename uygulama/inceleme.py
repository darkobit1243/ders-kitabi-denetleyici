"""İnceleyici kararları: her bulgu için "Hata" / "Hata değil" kararı, not, inceleyici bilgileri ve kontrol listesi.

Kararlar her kitap için ayrı bir JSON dosyasında, bu bilgisayarda (.incelemeler klasöründe) saklanır; program
kapatılıp açıldığında kaybolmaz ve hiçbir yere gönderilmez. Kitap, dosyanın içeriğinden hesaplanan bir anahtarla
(md5) tanınır: dosyanın adı değişse de kararlar bulunur, içeriği değişirse yeni bir inceleme başlar.
"""

import hashlib
import json
import os
from datetime import datetime

KLASOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".incelemeler")
INCELEYICI_DOSYASI = os.path.join(KLASOR, "inceleyici.json")

INCELENMEDI, HATA, HATA_DEGIL = "incelenmedi", "hata", "hata_degil"
KARAR_ADLARI = {INCELENMEDI: "İncelenmedi", HATA: "Hata (doğrulandı)", HATA_DEGIL: "Hata değil"}
KARAR_SIMGELERI = {INCELENMEDI: "—", HATA: "✔ Hata", HATA_DEGIL: "✖ Hata değil"}

UYGUN, UYGUN_DEGIL = "Uygun", "Uygun değil"


def bulgu_kimligi(h) -> str:
    """Bir bulgunun kitaptaki yerini ve içeriğini gösteren kısa, sabit kimlik.

    Aynı kitap tekrar denetlendiğinde aynı bulgu aynı kimliği alır; böylece önceki karar yeniden bulunur.
    """
    metin = f"{h.sayfa}|{h.paragraf_no}|{h.kriter}|{h.aciklama}|{h.alinti}"
    return hashlib.sha1(metin.encode("utf-8")).hexdigest()[:12]


def _dosya(kitap_anahtari: str) -> str:
    return os.path.join(KLASOR, f"{kitap_anahtari}.json")


def _yaz(yol: str, veri: dict):
    """Önce geçici dosyaya yazıp sonra yerine koyar; yazma yarıda kalırsa eski dosya bozulmaz."""
    os.makedirs(KLASOR, exist_ok=True)
    gecici = yol + ".tmp"
    with open(gecici, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=1)
    os.replace(gecici, yol)


def _oku(yol: str) -> dict:
    if not os.path.exists(yol):
        return {}
    try:
        with open(yol, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):       # bozuk dosya programı çökertmesin
        return {}


def yukle(kitap_anahtari: str) -> dict:
    """Kitabın kayıtlı incelemesini döndürür: {"kararlar": {kimlik: {...}}, "kontrol_listesi": {madde: karar}}."""
    veri = _oku(_dosya(kitap_anahtari))
    veri.setdefault("kararlar", {})
    veri.setdefault("kontrol_listesi", {})
    return veri


def karar_kaydet(kitap_anahtari: str, kitap_adi: str, kimlik: str, karar: str, not_: str = ""):
    veri = yukle(kitap_anahtari)
    veri["kitap"] = kitap_adi
    if karar == INCELENMEDI and not not_.strip():
        veri["kararlar"].pop(kimlik, None)          # boş kayıt tutulmaz
    else:
        veri["kararlar"][kimlik] = {"karar": karar, "not": not_.strip(),
                                    "tarih": datetime.now().strftime("%d.%m.%Y %H:%M")}
    veri["guncelleme"] = datetime.now().strftime("%d.%m.%Y %H:%M")
    _yaz(_dosya(kitap_anahtari), veri)


def kontrol_listesi_kaydet(kitap_anahtari: str, kitap_adi: str, kararlar: dict):
    """kararlar: {madde_no: "Uygun" / "Uygun değil"}; boş seçimler kaydedilmez."""
    veri = yukle(kitap_anahtari)
    veri["kitap"] = kitap_adi
    veri["kontrol_listesi"] = {m: k for m, k in kararlar.items() if k in (UYGUN, UYGUN_DEGIL)}
    veri["guncelleme"] = datetime.now().strftime("%d.%m.%Y %H:%M")
    _yaz(_dosya(kitap_anahtari), veri)


def karar(veri: dict, h) -> dict:
    """Bulgunun kaydı; kayıt yoksa "İncelenmedi"."""
    return veri.get("kararlar", {}).get(bulgu_kimligi(h), {"karar": INCELENMEDI, "not": ""})


def ozet(hatalar, veri: dict) -> dict:
    sayilar = {INCELENMEDI: 0, HATA: 0, HATA_DEGIL: 0}
    for h in hatalar:
        sayilar[karar(veri, h)["karar"]] += 1
    sayilar["toplam"] = len(hatalar)
    sayilar["incelenen"] = sayilar[HATA] + sayilar[HATA_DEGIL]
    return sayilar


def inceleyici_yukle() -> dict:
    return {"ad": "", "kurum": "", **_oku(INCELEYICI_DOSYASI)}


def inceleyici_kaydet(ad: str, kurum: str):
    _yaz(INCELEYICI_DOSYASI, {"ad": ad.strip(), "kurum": kurum.strip()})
