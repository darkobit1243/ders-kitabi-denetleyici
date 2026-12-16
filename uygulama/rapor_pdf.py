"""Ön inceleme raporunu PDF olarak üretir.

HTML rapor (rapor.html_rapor, pdf=True) PyMuPDF'in HTML'den PDF üreten Story aracıyla A4 sayfalara dizilir;
internete veya başka bir programa (tarayıcı, Word) ihtiyaç yoktur. Türkçe karakterler için Windows'un Arial
yazı tipi kullanılır; dosyayı küçük tutmak için yalnızca kullanılan harfler PDF'e gömülür.
"""

import io
import os

import pymupdf

from rapor import html_rapor
from surum import SURUM, UYGULAMA_ADI

YAZI_TIPI_KLASORU = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
YAZI_TIPLERI = {"normal": "arial.ttf", "kalin": "arialbd.ttf", "egik": "ariali.ttf", "kalin_egik": "arialbi.ttf"}

SAYFA = pymupdf.paper_rect("a4")                     # 595 x 842 pt
ICERIK_ALANI = SAYFA + (40, 40, -40, -50)            # sol, üst, sağ, alt kenar boşlukları (alt: sayfa numarası için)


def _yazi_tipi_css() -> tuple:
    """(css, arşiv) döndürür. Arial bulunamazsa PyMuPDF'in kendi yazı tipi kullanılır."""
    if not os.path.exists(os.path.join(YAZI_TIPI_KLASORU, YAZI_TIPLERI["normal"])):
        return "", None
    css = (f"@font-face {{font-family: govde; src: url({YAZI_TIPLERI['normal']});}}"
           f"@font-face {{font-family: govde; src: url({YAZI_TIPLERI['kalin']}); font-weight: bold;}}"
           f"@font-face {{font-family: govde; src: url({YAZI_TIPLERI['egik']}); font-style: italic;}}"
           f"@font-face {{font-family: govde; src: url({YAZI_TIPLERI['kalin_egik']}); font-weight: bold; "
           f"font-style: italic;}}")
    return css, pymupdf.Archive(YAZI_TIPI_KLASORU)


def yazi_tipinde_olmayanlari_degistir(metin: str, yedek: str = "?") -> str:
    """Yazı tipinde karşılığı olmayan karakterleri yedek işaretle değiştirir.

    Kitap PDF'lerinden okunan metinde, PDF'in kendi yazı tipine ait "özel kullanım" karakterleri (ör. U+F0F5)
    bulunabiliyor. Böyle bir karakter PDF motorunu başka bir yazı tipine geçirdiğinde, PDF'ten kopyalanan
    metinde "i" harfleri başka bir karaktere ("ඈ") dönüşüyordu.
    """
    yol = os.path.join(YAZI_TIPI_KLASORU, YAZI_TIPLERI["normal"])
    if not os.path.exists(yol):
        return metin
    yazi_tipi = pymupdf.Font(fontfile=yol)
    eksikler = {c for c in set(metin) if ord(c) > 127 and not c.isspace() and not yazi_tipi.has_glyph(ord(c))}
    for c in eksikler:
        metin = metin.replace(c, yedek)
    return metin


def html_den_pdf(html: str, alt_bilgi: str = "") -> bytes:
    """HTML metnini A4 PDF'e çevirir; her sayfanın altına alt bilgi ve "Sayfa x / n" yazar."""
    html = yazi_tipinde_olmayanlari_degistir(html)
    # lang='tr' ile PDF motoru Arial'in Türkçeye özel harf biçimlerini kullanıyor; bu biçimlerin Unicode
    # karşılığı PDF'e yanlış yazıldığı için PDF'ten kopyalanan metinde "i" harfleri "ඈ" oluyordu.
    html = html.replace("<html lang='tr'>", "<html>")
    # Arial'deki "·" (orta nokta) PDF'ten kopyalanınca "ꞏ" çıkıyor; PDF'te ayraç olarak "–" kullanılır
    html, alt_bilgi = html.replace("·", "–"), alt_bilgi.replace("·", "–")
    css, arsiv = _yazi_tipi_css()
    hikaye = pymupdf.Story(html=html, user_css=css, archive=arsiv)

    tampon = io.BytesIO()
    yazici = pymupdf.DocumentWriter(tampon)
    devam = True
    while devam:                                     # içerik bitene kadar yeni sayfa açılır
        cihaz = yazici.begin_page(SAYFA)
        devam, _ = hikaye.place(ICERIK_ALANI)
        hikaye.draw(cihaz)
        yazici.end_page()
    yazici.close()

    belge = pymupdf.open("pdf", tampon.getvalue())
    yazi_tipi = os.path.join(YAZI_TIPI_KLASORU, YAZI_TIPLERI["normal"])
    toplam = belge.page_count
    for no, sayfa in enumerate(belge, 1):
        satir_y = SAYFA.height - 28
        sayfa.draw_line((40, satir_y - 10), (SAYFA.width - 40, satir_y - 10), color=(0.75, 0.75, 0.75), width=0.5)
        ayar = {"fontsize": 7.5, "color": (0.4, 0.4, 0.4)}
        if os.path.exists(yazi_tipi):
            ayar.update(fontname="govde", fontfile=yazi_tipi)
        sayfa.insert_text((40, satir_y), alt_bilgi, **ayar)
        metin = f"Sayfa {no} / {toplam}"
        genislik = pymupdf.get_text_length(metin, fontsize=7.5)
        sayfa.insert_text((SAYFA.width - 40 - genislik, satir_y), metin, **ayar)

    belge.subset_fonts()                             # yalnızca kullanılan harfler gömülür (~4 MB -> ~0,4 MB)
    belge.set_metadata({"title": "Ders Kitabı Ön İnceleme Raporu", "creator": f"{UYGULAMA_ADI} {SURUM}",
                        "producer": "PyMuPDF"})
    return belge.tobytes(garbage=3, deflate=True)


def pdf_rapor(hatalar, istatistik, kitap_adi: str, sinif: int, tarih=None, inceleme_verisi=None,
              inceleyici=None) -> bytes:
    """Ön inceleme raporunu PDF olarak döndürür (html_rapor ile aynı içerik)."""
    html = html_rapor(hatalar, istatistik, kitap_adi, sinif, tarih, inceleme_verisi, inceleyici, pdf=True)
    return html_den_pdf(html, alt_bilgi=f"Ders Kitabı Ön İnceleme Raporu · {kitap_adi} · {UYGULAMA_ADI} {SURUM}")
