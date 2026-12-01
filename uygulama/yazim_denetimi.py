"""Kriter 1: Yazım ve noktalama hataları.

Üç tür kontrol yapılır:
  1. Sık yapılan yazım hataları listesi (ör. "herkez" -> "herkes")
  2. Türkçe sözlükte bulunmayan kelimeler (zeyrek biçimbilim çözümleyicisi ile)
  3. Basit noktalama kuralları (virgülden önce boşluk, virgülden sonra boşluk yok vb.)
"""

import logging
import os
import re
from functools import lru_cache

from hata import Hata
from turkce import kucuk_harf

KRITER = "Yazım"

# TDK'ye göre sık yapılan yazım hataları: yanlış -> doğru
BILINEN_HATALAR = {
    "herkez": "herkes",
    "yalnış": "yanlış",
    "yanlız": "yalnız",
    "birşey": "bir şey",
    "herşey": "her şey",
    "hiçbirşey": "hiçbir şey",
    "şuan": "şu an",
    "malesef": "maalesef",
    "orjinal": "orijinal",
    "yada": "ya da",
    "tabiki": "tabii ki",
    "herhangibir": "herhangi bir",
    "pekçok": "pek çok",
    "deyil": "değil",
    "süpriz": "sürpriz",
    "makina": "makine",
    "traş": "tıraş",
    # zeyrek'in başka bir kelime sandığı için sözlükte "var" gördüğü bitişik "ki" ve "mi" yanlışları
    "demekki": "demek ki",
    "öyleki": "öyle ki",
    "şöyleki": "şöyle ki",
    "böyleki": "böyle ki",
    "varmı": "var mı",
    "yokmu": "yok mu",
    "doğrumu": "doğru mu",
    "varmıdır": "var mıdır",
}

# Bitişik yazılan "ki" bağlaçları (TDK). Bunlar "ki" kuralının dışında tutulur.
BITISIK_KI = {"belki", "sanki", "oysaki", "mademki", "halbuki", "hâlbuki", "illaki", "meğerki", "çünkü"}
# Bağlaç olan "ki"den önce gelebilecek fiil olmayan kelimeler ("öyle ki", "ne ki", "şu ki")
KI_ONCESI = {"öyle", "şöyle", "böyle", "demek", "ne", "kim", "şu", "bu", "o", "kaldı"}

# Özel adlar büyük harfle başlar (TDK). Dosyada her satıra bir ad; sözlükte cins ad olarak da
# geçebilen adlar (ör. Van, Ordu, Mısır) yanlış alarm vermemesi için listeye alınmamıştır.
OZEL_ADLAR_DOSYASI = os.path.join(os.path.dirname(__file__), "ozel_adlar.txt")
OZEL_ADLAR = {}
if os.path.exists(OZEL_ADLAR_DOSYASI):
    with open(OZEL_ADLAR_DOSYASI, encoding="utf-8") as f:
        OZEL_ADLAR = {kucuk_harf(s.strip()): s.strip() for s in f if s.strip() and not s.startswith("#")}

# zeyrek sözlüğünde eksik olan ama doğru yazılmış kelimeler (ek_sozluk.txt, her satıra bir kelime)
EK_SOZLUK_DOSYASI = os.path.join(os.path.dirname(__file__), "ek_sozluk.txt")
EK_SOZLUK = set()
if os.path.exists(EK_SOZLUK_DOSYASI):
    with open(EK_SOZLUK_DOSYASI, encoding="utf-8") as f:
        EK_SOZLUK = {kucuk_harf(s.strip()) for s in f if s.strip() and not s.startswith("#")}

# Noktalama kuralları: (desen, açıklama)
NOKTALAMA_KURALLARI = [
    # İki tarafında da gerçek kelime olmalı; aksi hâlde formül parçalarında ("A x ,x ,x") sahte hata çıkıyor
    (re.compile(r"[^\W\d_]{2,}\s+[,;:!?](?=\s+[^\W\d_]{2,})"), "Noktalama işaretinden önce boşluk bırakılmaz."),
    (re.compile(r"[^\W\d_][,;][^\W\d_\s]"), "Virgül veya noktalı virgülden sonra boşluk bırakılmalıdır."),
    (re.compile(r"\b(ve|ile|için|ama|fakat)\s+\1\b", re.IGNORECASE), "Aynı bağlaç arka arkaya iki kez yazılmış."),
]

_cozumleyici = None


def zeyrek_hatasini_duzelt():
    """zeyrek 0.1.3'teki bir hatayı giderir.

    zeyrek, kelimeleri çözümlerken ortak kullanılan "ses özellikleri" kümelerini
    (set) kopyalamadan değiştiriyor. Bu yüzden bir kelimenin çözümlenmesi sonraki
    kelimelerin sonucunu bozuyordu: "olacak" çözümlendikten sonra "olup" kelimesi
    tanınmaz hâle geliyordu. Kümelerin değiştirildiği iki yer var:
      1. calculate_phonetic_attributes: lru_cache ile saklanan set'i döndürüyor
      2. SearchPath.initial: kökün kendi set'ini kopyalamadan kullanıyor
    Çözüm: iki yerde de set'in bir kopyasını vermek.
    """
    import zeyrek.attributes
    import zeyrek.morphotactics
    import zeyrek.rulebasedanalyzer

    orijinal_hesapla = zeyrek.attributes.calculate_phonetic_attributes

    def kopya_dondur(*args, **kwargs):
        return set(orijinal_hesapla(*args, **kwargs))

    zeyrek.morphotactics.calculate_phonetic_attributes = kopya_dondur
    zeyrek.rulebasedanalyzer.calculate_phonetic_attributes = kopya_dondur

    arama_yolu = zeyrek.morphotactics.SearchPath
    orijinal_baslangic = arama_yolu.initial.__func__

    def baslangic_kopyali(cls, stem_transition, tail):
        yol = orijinal_baslangic(cls, stem_transition, tail)
        yol.phonetic_attributes = set(yol.phonetic_attributes)
        return yol

    arama_yolu.initial = classmethod(baslangic_kopyali)

    # zeyrek metni kelimelere bölmek için NLTK'nın internetten indirilen "punkt_tab" verisini
    # kullanıyor. Biz zeyrek'e zaten tek tek kelime verdiğimiz için bu bölmeye gerek yok;
    # basit split() kullanarak programın internet bağlantısı olmayan bilgisayarlarda da
    # (ör. MEB bilgisayarları) çalışmasını sağlıyoruz.
    import zeyrek.morphology
    zeyrek.morphology._tokenize_text = lambda metin: metin.split()


def cozumleyici():
    """zeyrek'in yüklenmesi birkaç saniye sürdüğü için yalnızca ilk ihtiyaçta yüklenir."""
    global _cozumleyici
    if _cozumleyici is None:
        logging.getLogger("zeyrek").setLevel(logging.ERROR)
        import zeyrek
        zeyrek_hatasini_duzelt()
        _cozumleyici = zeyrek.MorphAnalyzer()
    return _cozumleyici


@lru_cache(maxsize=None)
def sozlukte_var_mi(kelime: str) -> bool:
    """Aynı kelime kitapta yüzlerce kez geçebilir; lru_cache sonucu hatırlar."""
    sonuc = cozumleyici().analyze(kelime)
    return bool(sonuc and sonuc[0]) and sonuc[0][0].pos != "Unk"


def kontrol_edilecek_mi(kelime: str) -> bool:
    """Sözlük kontrolünde yanlış alarm verebilecek kelimeleri atlar."""
    if len(kelime) < 3:
        return False                      # a, b, x gibi değişkenler
    if kelime[0].isupper():
        return False                      # özel isimler, cümle başı, kısaltmalar
    if any(harf in "qwx" for harf in kelime.lower()):
        return False                      # Türkçe'de olmayan harfler: yabancı kelime
    return True


KESME_ISARETLERI = "'’ʼ"   # kitaplarda üç farklı kesme işareti karakteri kullanılabiliyor


def kelimeleri_ayir(metin: str):
    """Metni boşluklardan böler; her parça için (önceki parça, kelime, sonraki parça) döndürür.

    Kesme işaretinden sonraki ek atılır: "Ankara'da" -> "Ankara".
    """
    parcalar = metin.split()
    for i, parca in enumerate(parcalar):
        if parca.endswith("-"):
            continue        # paragraf sonunda yarım kalmış kelime ("prob-")
        if re.search("[-]", parca):
            continue        # PDF fontunun özel karakteri: harf doğru okunamamış ("bedhahlarn")
        kelime = re.split(f"[{KESME_ISARETLERI}]", parca)[0]
        kelime = re.sub(r"^[^\w]+|[^\w]+$", "", kelime)      # baştaki/sondaki noktalamayı at
        if not kelime or not re.fullmatch(r"[^\W\d_]+", kelime):
            continue
        onceki = parcalar[i - 1] if i > 0 else ""
        sonraki = re.sub(r"[^\w]+$", "", parcalar[i + 1]) if i + 1 < len(parcalar) else ""
        yield onceki, kelime, sonraki


def sahte_hata_mi(onceki: str, kelime: str, sonraki: str) -> bool:
    """PDF'ten metin çıkarılırken oluşan, kitapta gerçekte olmayan "hataları" ayıklar."""
    # Matematikte değişkene veya sayıya eklenen kısa ek: "b nin", "x ten", "3 ün", "a nın".
    # Yalnızca kısa parçalar için geçerli; "f fonkiyonunun" gibi uzun kelimeler yine denetlenir.
    if (len(onceki) == 1 or (onceki and onceki[-1].isdigit())) and len(kelime) <= 5:
        return True
    # Satır sonunda tiresi kaybolmuş bölünmüş kelime: "fonk siyonların", "yü rütebilmeniz"
    if onceki.isalpha() and sozlukte_var_mi(kucuk_harf(onceki + kelime)):
        return True
    if sonraki.isalpha() and sozlukte_var_mi(kucuk_harf(kelime + sonraki)):
        return True
    return False


def buyuk_harfi_koru(kelime: str, oneri: str) -> str:
    """Hatalı kelime büyük harfle başlıyorsa öneri de büyük harfle başlar: "Demekki" -> "Demek ki"."""
    if kelime[:1].isupper() and oneri:
        ilk = {"i": "İ", "ı": "I"}.get(oneri[0], oneri[0].upper())
        return ilk + oneri[1:]
    return oneri


def son_unlu(kelime: str):
    unluler = [h for h in kelime if h in "aeıioöuü"]
    return unluler[-1] if unluler else None


# Ünlü uyumu: kelimenin son ünlüsüne göre soru ekinin ünlüsü (kitap-mı, ev-mi, okul-mu, göz-mü)
SORU_UNLUSU = {"a": "ı", "ı": "ı", "e": "i", "i": "i", "o": "u", "u": "u", "ö": "ü", "ü": "ü"}


def soru_eki_ekleri(u: str):
    """Soru ekinden sonra gelebilecek kişi ve zaman ekleri: mı, mıyım, mısın, mıdır, mıydı, mıymış..."""
    a_e = "a" if u in "ıu" else "e"
    return ["", f"y{u}m", f"s{u}n", f"d{u}r", f"y{u}z", f"s{u}n{u}z", f"d{u}rl{a_e}r", f"yd{u}",
            f"yd{u}m", f"yd{u}n", f"yd{u}k", f"ym{u}ş", f"ys{a_e}"]


def soru_eki_bitisik_mi(kucuk: str):
    """Bitişik yazılmış soru ekini bulur: "gelecekmi" -> "gelecek mi", "güzelmiydi" -> "güzel miydi".

    Kelimenin sonu "mi" + (varsa) kişi/zaman eki ise ve geri kalan kısım sözlükte bulunan bir
    kelimeyse ek bitişik yazılmış demektir. Ekin ünlüsü kelimenin son ünlüsüne uymalıdır.
    Bulursa (kelime, ek) ikilisini, bulamazsa None döndürür.
    """
    for u in "ıiuü":
        for ek in soru_eki_ekleri(u):
            soru = "m" + u + ek
            if not kucuk.endswith(soru):
                continue
            kok = kucuk[:-len(soru)]
            if len(kok) >= 2 and SORU_UNLUSU.get(son_unlu(kok)) == u and sozlukte_var_mi(kok):
                return kok, soru
    return None


@lru_cache(maxsize=None)
def fiil_mi(kelime: str) -> bool:
    return any(a.pos == "Verb" for cozum in cozumleyici().analyze(kelime) for a in cozum)


def ki_bitisik_mi(kucuk: str):
    """Bitişik yazılmış "ki" bağlacını bulur: "biliyorumki" -> "biliyorum ki", "dediki" -> "dedi ki".

    "evdeki", "yarınki" gibi -ki ekli kelimeler sözlükte bulunduğu için buraya hiç gelmez.
    Yanlış alarmı önlemek için "ki"den önceki kısım bir fiil (biliyorum, dedi) veya "öyle, ne, şu"
    gibi bilinen kelimelerden biri olmalıdır.
    """
    if not kucuk.endswith("ki") or kucuk in BITISIK_KI:
        return None
    kok = kucuk[:-2]
    if len(kok) >= 2 and sozlukte_var_mi(kok) and (kok in KI_ONCESI or fiil_mi(kok)):
        return kok
    return None


def bitisik_ek_hatasi(kelime: str, kucuk: str):
    """Sözlükte bulunamayan kelimede bitişik yazılmış "mi" veya "ki" varsa (açıklama, öneri) döndürür."""
    soru = soru_eki_bitisik_mi(kucuk)
    if soru:
        kok = kelime[:len(soru[0])]           # büyük/küçük harf korunur
        return "Soru eki \"mi\" ayrı yazılır.", f"{kok} {soru[1]}"
    kok = ki_bitisik_mi(kucuk)
    if kok:
        return "Bağlaç olan \"ki\" ayrı yazılır.", f"{kelime[:len(kok)]} ki"
    return None


INGILIZCE_KELIMELER = {"the", "of", "and", "in", "to", "for", "with", "on", "is", "from"}


def ingilizce_mi(metin: str) -> bool:
    """Kaynakça gibi İngilizce bölümleri Türkçe sözlükle denetlememek için.

    Kelimeler bütün harflerle (ç, ğ, ı, ö, ş, ü dahil) ayrılır; yalnızca [a-z] ile ayırmak "için"
    kelimesini "i" + "in" yapıyor ve Türkçe paragrafları İngilizce sanıyordu.
    Kesme işaretinden sonraki ekler önce silinir: "Ahmet'in" kelimesindeki "in" İngilizce sayılmamalı.
    En az iki FARKLI İngilizce kelime aranır: matematikteki "x in", "a in" tekrarları da yanıltmasın.
    """
    metin = re.sub(f"[{KESME_ISARETLERI}][^\\W\\d_]+", "", kucuk_harf(metin))
    kelimeler = set(re.findall(r"[^\W\d_]+", metin))
    return len(kelimeler & INGILIZCE_KELIMELER) >= 2


def denetle(paragraf) -> list:
    hatalar = []
    metin = paragraf.metin
    # OCR ile okunan sayfalarda harfler yanlış okunabildiği için sözlük kontrolü yapılmaz
    sozluk_kontrolu = not paragraf.ocr and not ingilizce_mi(metin)

    for onceki, kelime, sonraki in kelimeleri_ayir(metin):
        kucuk = kucuk_harf(kelime)
        if kucuk in BILINEN_HATALAR:
            hatalar.append(Hata(paragraf.sayfa, paragraf.paragraf_no, KRITER, "Yanlış yazılmış kelime.",
                                kelime, buyuk_harfi_koru(kelime, BILINEN_HATALAR[kucuk])))
        elif sozluk_kontrolu and kucuk in OZEL_ADLAR and kelime[0].islower():
            hatalar.append(Hata(paragraf.sayfa, paragraf.paragraf_no, KRITER,
                                "Özel adlar büyük harfle başlar.", kelime, OZEL_ADLAR[kucuk]))
        elif (sozluk_kontrolu and kontrol_edilecek_mi(kelime) and kucuk not in EK_SOZLUK
              and not sozlukte_var_mi(kucuk) and not sahte_hata_mi(onceki, kelime, sonraki)):
            ek_hatasi = bitisik_ek_hatasi(kelime, kucuk)
            if ek_hatasi:
                hatalar.append(Hata(paragraf.sayfa, paragraf.paragraf_no, KRITER,
                                    ek_hatasi[0], kelime, ek_hatasi[1]))
            else:
                hatalar.append(Hata(paragraf.sayfa, paragraf.paragraf_no, KRITER,
                                    "Türkçe sözlükte bulunamayan kelime (olası yazım hatası).", kelime))
        elif (sozluk_kontrolu and len(kelime) >= 3 and kelime[0].isupper() and kelime[1:].islower()
              and kucuk not in EK_SOZLUK and not sozlukte_var_mi(kucuk)):
            # Büyük harfle başlayan kelimeler özel ad olabileceği için sözlükle denetlenmez; ama cümle
            # başındaki "Biliyorumki", "Doğrumudur" gibi bitişik ekler yine aranır.
            ek_hatasi = bitisik_ek_hatasi(kelime, kucuk)
            if ek_hatasi:
                hatalar.append(Hata(paragraf.sayfa, paragraf.paragraf_no, KRITER,
                                    ek_hatasi[0], kelime, ek_hatasi[1]))

    for desen, aciklama in NOKTALAMA_KURALLARI:
        for eslesme in desen.finditer(metin):
            bas, son = max(0, eslesme.start() - 15), eslesme.end() + 15
            hatalar.append(Hata(paragraf.sayfa, paragraf.paragraf_no, KRITER,
                                aciklama, "..." + metin[bas:son] + "..."))
    return hatalar
