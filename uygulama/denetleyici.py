"""Bütün adımları birleştirir: PDF'i oku -> denetlenecek paragrafları seç -> kriterleri uygula."""

import re
from collections import defaultdict

import icerik_guvenligi
import okunabilirlik
import tutarlilik
import yas_seviyesi
import yazim_denetimi
from metin_filtresi import incelenebilir_mi
from pdf_okuyucu import paragraflari_cikar
from turkce import kucuk_harf

# Ders kitaplarının başında bulunan ve değiştirilmeden yer alması gereken resmî metinler denetlenmez: eski
# kelimeleri ("vecd", "hürriyyet") sözlükte bulunamıyor, uzun cümleleri yaş seviyesi bulgusu oluyordu.
# Sayfa, metnin kendine özgü ifadeleriyle tanınır (yalnızca adına bakılmaz; bir Türkçe kitabının ders
# sayfasında "İstiklal Marşı" adı geçebilir). Bir sayfa, listedeki ifadelerin hepsini içeriyorsa atlanır.
RESMI_METINLER = {
    "İstiklal Marşı": ["korkma sönmez bu şafaklarda"],
    "Gençliğe Hitabe": ["ey türk gençliği", "birinci vazifen"],
}


def resmi_metin_sayfalari(paragraflar) -> dict:
    """{sayfa numarası: metnin adı} döndürür (ör. {3: "İstiklal Marşı", 4: "Gençliğe Hitabe"})."""
    sayfa_metni = defaultdict(str)
    for p in paragraflar:
        sayfa_metni[p.sayfa] += " " + p.metin
    sonuc = {}
    for sayfa, metin in sayfa_metni.items():
        sade = re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", kucuk_harf(metin)))   # noktalama ve boşluk farkı önemsiz
        for ad, ifadeler in RESMI_METINLER.items():
            if all(i in sade for i in ifadeler):
                sonuc[sayfa] = ad
                break
    return sonuc


# Arayüzdeki yükleme ekranında gösterilen adımlar (sırası kitabi_denetle ile aynıdır)
ADIMLAR = [
    "PDF okunuyor",
    "Yazım ve yaş seviyesi denetleniyor",
    "Bilgi tutarlılığı karşılaştırılıyor",
    "İçerik güvenliği taranıyor",
    "Okunabilirlik hesaplanıyor",
]
# Her adımın toplam ilerleme çubuğundaki payı (yaklaşık süreleriyle orantılı)
_PAYLAR = [0.40, 0.40, 0.08, 0.09, 0.03]


def _bildir(ilerleme, adim: int, adim_orani: float, ayrinti: str = ""):
    """ilerleme(adim_no, toplam_oran, ayrinti) çağırır; toplam_oran 0 ile 1 arasındadır."""
    if ilerleme:
        toplam = sum(_PAYLAR[:adim]) + _PAYLAR[adim] * adim_orani
        ilerleme(adim, min(1.0, toplam), ayrinti)


def kitabi_denetle(pdf_yolu: str, sinif: int, ilerleme=None, atlanacak_sayfa: int = 0):
    """atlanacak_sayfa: kitabın başından denetlenmeyecek sayfa sayısı (kapak, künye, içindekiler için; 0 = hiçbiri).
    İstiklal Marşı ve Gençliğe Hitabe sayfaları bu ayardan bağımsız olarak her zaman atlanır."""
    def sayfa_okundu(sayfa_no, toplam, ocr):
        _bildir(ilerleme, 0, sayfa_no / toplam, f"Sayfa {sayfa_no} / {toplam}" + (" (OCR)" if ocr else ""))

    _bildir(ilerleme, 0, 0)
    paragraflar, metinsiz_sayfalar = paragraflari_cikar(pdf_yolu, ilerleme=sayfa_okundu)
    resmi_metinler = resmi_metin_sayfalari(paragraflar)
    atlanan_sayfalar = set(resmi_metinler) | set(range(1, atlanacak_sayfa + 1))
    paragraflar = [p for p in paragraflar if p.sayfa not in atlanan_sayfalar]
    metinsiz_sayfalar = [s for s in metinsiz_sayfalar if s not in atlanan_sayfalar]
    incelenecekler = [p for p in paragraflar if incelenebilir_mi(p.metin)]

    hatalar = []
    for i, p in enumerate(incelenecekler, 1):
        bulunanlar = yazim_denetimi.denetle(p) + yas_seviyesi.denetle(p, sinif)
        for h in bulunanlar:
            h.konum = p.konum
        hatalar += bulunanlar
        if i % 25 == 0 or i == len(incelenecekler):
            _bildir(ilerleme, 1, i / len(incelenecekler), f"Paragraf {i} / {len(incelenecekler)}")

    # Tutarlılık kitabın bütününe bakar (iki farklı yerdeki bilgiyi karşılaştırır)
    _bildir(ilerleme, 2, 0, f"{len(incelenecekler)} paragraf birbiriyle karşılaştırılıyor")
    hatalar += tutarlilik.denetle(incelenecekler)

    # İçerik güvenliği bütün paragraflarda aranır: kişisel veri veya web adresi tablo ve
    # künye gibi "cümle olmayan" parçalarda da geçebilir
    for i, p in enumerate(paragraflar, 1):
        bulunanlar = icerik_guvenligi.denetle(p)
        for h in bulunanlar:
            h.konum = p.konum
        hatalar += bulunanlar
        if i % 100 == 0 or i == len(paragraflar):
            _bildir(ilerleme, 3, i / len(paragraflar), f"Parça {i} / {len(paragraflar)}")
    hatalar.sort(key=lambda h: (h.sayfa, h.paragraf_no))

    _bildir(ilerleme, 4, 0, "Ateşman, Çetinkaya-Uzun, Bezirci-Yılmaz")
    istatistik = {
        "toplam_paragraf": len(paragraflar),
        "incelenen_paragraf": len(incelenecekler),
        "atlanan_paragraf": len(paragraflar) - len(incelenecekler),
        "metinsiz_sayfalar": metinsiz_sayfalar,
        "resmi_metin_sayfalari": resmi_metinler,          # {sayfa: ad}; denetlenmedi
        "atlanan_bas_sayfa": atlanacak_sayfa,             # kullanıcının atladığı ilk sayfalar
        # Kitabın bütünü için üç Türkçe okunabilirlik formülü
        "okunabilirlik": okunabilirlik.kitap_ozeti(incelenecekler, sinif),
    }
    _bildir(ilerleme, 4, 1, "Tamamlandı")
    return hatalar, istatistik
