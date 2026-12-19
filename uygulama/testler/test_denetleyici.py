"""Otomatik testler. Çalıştırmak için proje klasöründe:

    python -m unittest discover -s testler -v
"""

import os
import sys
import unittest

PROJE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJE)

import icerik_guvenligi                              # noqa: E402
import kontrol_listesi                               # noqa: E402
import okunabilirlik                                 # noqa: E402
import tutarlilik                                    # noqa: E402
from hata import Hata                                # noqa: E402
from olcutler import olcut                           # noqa: E402
from rapor import html_rapor                         # noqa: E402
import yas_seviyesi                                  # noqa: E402
import yazim_denetimi                                # noqa: E402
from denetleyici import ADIMLAR, kitabi_denetle      # noqa: E402
from metin_filtresi import incelenebilir_mi          # noqa: E402
from pdf_okuyucu import Paragraf, satirlari_birlestir  # noqa: E402
from turkce import cumlelere_bol, hece_sayisi, kucuk_harf  # noqa: E402

ORNEK_PDF = os.path.join(PROJE, "testler", "ornek_kitap.pdf")


def paragraf(metin, sayfa=1, no=1):
    return Paragraf(sayfa, no, metin, (0, 0, 100, 100))


class TurkceYardimcilari(unittest.TestCase):
    def test_kucuk_harf_turkce_i(self):
        self.assertEqual(kucuk_harf("IŞIK İzmir"), "ışık izmir")

    def test_hece_sayisi_unlulerden(self):
        self.assertEqual(hece_sayisi("kitaplarımızdan"), 6)
        self.assertEqual(hece_sayisi("su"), 1)

    def test_madde_isareti_cumle_ayirir(self):
        self.assertEqual(len(cumlelere_bol("• eğim • fonksiyon • değer")), 3)


class PdfOkuma(unittest.TestCase):
    def test_tireli_kelime_birlestirilir(self):
        self.assertEqual(satirlari_birlestir("öğren-\nciler okula"), "öğrenciler okula")

    def test_yumusak_tire_temizlenir(self):
        self.assertEqual(satirlari_birlestir("yö\xad\nnelik"), "yönelik")


class MetinFiltresi(unittest.TestCase):
    def test_formul_parcasi_atlanir(self):
        self.assertFalse(incelenebilir_mi("2 1 2 1 $ $ = c m"))

    def test_gercek_cumle_incelenir(self):
        self.assertTrue(incelenebilir_mi("Su doğada sürekli bir döngü içindedir."))


class YazimDenetimi(unittest.TestCase):
    def test_bilinen_yazim_hatasi_ve_oneri(self):
        hatalar = yazim_denetimi.denetle(paragraf("Herkez suyu tasarruflu kullanmalıdır."))
        self.assertEqual([(h.alinti, h.oneri) for h in hatalar], [("Herkez", "Herkes")])

    def test_dogru_cumlede_hata_yok(self):
        self.assertEqual(yazim_denetimi.denetle(paragraf("Öğrenciler kitaplarını okula getirdi.")), [])

    def test_sozlukte_olmayan_kelime(self):
        hatalar = yazim_denetimi.denetle(paragraf("Sonucu tabloya yazarak bulnuz lütfen."))
        self.assertIn("bulnuz", [h.alinti for h in hatalar])

    def test_zeyrek_sira_hatasi_duzeltildi(self):
        # zeyrek 0.1.3'te "olacak" çözümlendikten sonra "olup" tanınmıyordu
        for kelime in ["olup", "olacak", "olup", "gösteren", "olup"]:
            self.assertTrue(yazim_denetimi.sozlukte_var_mi(kelime), kelime)

    def test_internet_verisi_gerekmez(self):
        # zeyrek'in NLTK ile kelime bölmesi devre dışı; çözümleme veri dosyası olmadan çalışmalı
        import zeyrek.morphology
        yazim_denetimi.cozumleyici()
        self.assertEqual(zeyrek.morphology._tokenize_text("kitap okul"), ["kitap", "okul"])

    def test_bitisik_soru_eki_ve_ki(self):
        bulgular = {h.alinti: (h.aciklama, h.oneri) for h in yazim_denetimi.denetle(paragraf(
            "Biliyorumki bu soruyu çözebilecekmi diye düşündü, sonuç doğrumudur acaba ve öğretmen dediki zor."))}
        self.assertEqual(bulgular["Biliyorumki"], ('Bağlaç olan "ki" ayrı yazılır.', "Biliyorum ki"))
        self.assertEqual(bulgular["çözebilecekmi"], ('Soru eki "mi" ayrı yazılır.', "çözebilecek mi"))
        self.assertEqual(bulgular["doğrumudur"][1], "doğru mudur")
        self.assertEqual(bulgular["dediki"][1], "dedi ki")

    def test_ek_ve_istisnalarda_yanlis_alarm_yok(self):
        # -ki ekli kelimeler, bitişik yazılan bağlaçlar ve "mi" ile biten doğru kelimeler hata değildir
        metin = "Evdeki kitaplar yarınki derste kullanılacak; belki gelir, sanki biliyordu. Kalemi ve resmi koydu."
        self.assertEqual(yazim_denetimi.denetle(paragraf(metin)), [])

    def test_kucuk_harfli_ozel_ad(self):
        hatalar = yazim_denetimi.denetle(paragraf("Çocuklar türkiye haritasında ankara şehrini buldu."))
        self.assertEqual([(h.alinti, h.oneri) for h in hatalar], [("türkiye", "Türkiye"), ("ankara", "Ankara")])

    def test_kesme_isaretli_ek_ingilizce_sayilmaz(self):
        # "Ahmet'in" içindeki "in" İngilizce kelime sayılıp paragraf denetim dışı kalıyordu
        self.assertFalse(yazim_denetimi.ingilizce_mi("Ahmet’in boyu Leyla’nın boyundan uzun, Ersin’in boyundan kısa."))
        self.assertTrue(yazim_denetimi.ingilizce_mi("Journal of Mathematics and Science Education"))

    def test_noktalama_virgulden_once_bosluk(self):
        hatalar = yazim_denetimi.denetle(paragraf("Elma , armut ve kiraz meyvedir."))
        self.assertTrue(any("önce boşluk" in h.aciklama for h in hatalar))


class YasSeviyesi(unittest.TestCase):
    def test_atesman_kisa_cumle_kolay(self):
        self.assertGreater(yas_seviyesi.atesman_puani("Ali top at. Ayşe ip atla."), 90)

    def test_uzun_cumle_ilkokulda_raporlanir(self):
        cumle = "Bu " + "uzun " * 15 + "cümle okunur."
        hatalar = yas_seviyesi.denetle(paragraf(cumle), sinif=3)
        self.assertTrue(any("Cümle çok uzun" in h.aciklama for h in hatalar))

    def test_ayni_cumle_lisede_raporlanmaz(self):
        cumle = "Bu " + "uzun " * 15 + "cümle okunur."
        hatalar = yas_seviyesi.denetle(paragraf(cumle), sinif=11)
        self.assertFalse(any("Cümle çok uzun" in h.aciklama for h in hatalar))


class Tutarlilik(unittest.TestCase):
    def test_celisen_sayilar_bulunur(self):
        ps = [paragraf("Dünyadaki suyun yaklaşık %97'si okyanuslarda bulunur.", 1),
              paragraf("Dünyadaki suyun yaklaşık %87'si okyanuslardadır.", 2)]
        self.assertEqual(len(tutarlilik.sayisal_celiskiler(ps)), 1)

    def test_farkli_nesneler_celiski_sayilmaz(self):
        ps = [paragraf("Resim kursu saat 10.00'da başlayıp 14.00'te bitmektedir.", 1),
              paragraf("Bale kursu saat 11.00'de başlayıp 13.00'te bitmektedir.", 2)]
        self.assertEqual(tutarlilik.sayisal_celiskiler(ps), [])

    def test_gorsel_numarasi_celiski_sayilmaz(self):
        ps = [paragraf("Pembe taburelerin yüksekliği ve aradaki mesafe Görsel 1'de verilmiştir.", 1),
              paragraf("Pembe taburelerin yüksekliği ve aradaki mesafe Görsel 2'de verilmiştir.", 2)]
        self.assertEqual(tutarlilik.sayisal_celiskiler(ps), [])

    def test_yazim_birligi(self):
        ps = [paragraf("Bir eş kenar üçgen çizelim.", 1), paragraf("Eşkenar üçgenin açıları eşittir.", 2)]
        self.assertEqual([h.alinti for h in tutarlilik.yazim_birligi(ps)], ["eş kenar"])


class Okunabilirlik(unittest.TestCase):
    """Değerler elle hesaplanmıştır."""

    def test_cetinkaya_uzun(self):
        # 6 kelime, 9 hece, 2 cümle: 118,823 - 25,987 x 1,5 - 0,971 x 3 = 76,93
        s = okunabilirlik.istatistik("Ali top at. Ayşe ip atla.")
        self.assertAlmostEqual(okunabilirlik.cetinkaya_uzun(s), 76.93, places=2)
        self.assertEqual(okunabilirlik.cetinkaya_duzeyi(76.93), "Bağımsız okuma (5.-7. Sınıf)")

    def test_bezirci_yilmaz(self):
        # 1 cümle, 3 kelime: 6, 6 ve 5 heceli -> YOD = √(3 x (1 x 3,5 + 2 x 26,25)) = √168 = 12,96
        s = okunabilirlik.istatistik("Öğretmenlerimiz sınıflarımızı düzenlediler.")
        self.assertAlmostEqual(okunabilirlik.bezirci_yilmaz(s), 168 ** 0.5, places=6)
        self.assertEqual(okunabilirlik.bezirci_duzeyi(12.96), "Lisans")

    def test_atesman_ust_sinir(self):
        self.assertEqual(okunabilirlik.atesman(okunabilirlik.istatistik("Ali top at. Ayşe ip atla.")), 100.0)


class IncelemeOlcutleri(unittest.TestCase):
    def test_eslestirme(self):
        h = lambda kriter, aciklama="": Hata(1, 1, kriter, aciklama, "")
        self.assertEqual(olcut(h("Tutarlılık", "Bu bilgi kitabın başka bir yerinde ...")),
                         ("Bilimsel Yeterlik", "Bilgi tutarlılığı"))
        self.assertEqual(olcut(h("Tutarlılık", "Yazım birliği yok: ...")),
                         ("Dil ve Anlatım Yeterliği", "Yazım birliği"))
        self.assertEqual(olcut(h("Yazım")), ("Dil ve Anlatım Yeterliği", "Yazım ve noktalama"))
        self.assertEqual(olcut(h("Yaş Seviyesi")),
                         ("Dil ve Anlatım Yeterliği", "Seviyeye uygunluk ve okunabilirlik"))


class IcerikGuvenligi(unittest.TestCase):
    def test_tc_kimlik_dogrulama(self):
        self.assertTrue(icerik_guvenligi.tc_kimlik_gecerli_mi("10000000146"))
        self.assertFalse(icerik_guvenligi.tc_kimlik_gecerli_mi("12345678901"))
        self.assertFalse(icerik_guvenligi.tc_kimlik_gecerli_mi("01234567890"))

    def test_kisisel_veri(self):
        bulunan = [a for a, _ in icerik_guvenligi.kisisel_veriler(
            "Ali 0532 123 45 67 ile arar, ali@gmail.com yazar; destek@meb.gov.tr resmidir.")]
        self.assertEqual(bulunan, ["0532 123 45 67", "ali@gmail.com"])

    def test_resmi_web_adresi_bulgu_degil(self):
        bulunan = [a for a, _ in icerik_guvenligi.ticari_unsurlar("www.eba.gov.tr ve www.ornekmagaza.com")]
        self.assertEqual(bulunan, ["www.ornekmagaza.com"])

    def test_hassas_ifade_kok_eslestirme(self):
        bul = lambda k: [m for m, _ in icerik_guvenligi.hassas_ifadeler(k)]
        self.assertEqual(bul("sigarasını"), ["4.4"])
        self.assertEqual(bul("kavgaya"), ["4.5"])
        for zararsiz in ["biraz", "esrarengiz", "döviz", "içkin"]:
            self.assertEqual(bul(zararsiz), [], zararsiz)

    def test_kontrol_listesi_27_madde(self):
        maddeler = [d for d in kontrol_listesi.durumlar([]) if d[1] is None]
        self.assertEqual(len(maddeler), 27)
        otomatik = [d[0] for d in maddeler if d[3].startswith("Otomatik")]
        self.assertEqual(otomatik, ["4.1", "4.2", "4.4", "4.5"])


class OrnekKitaplarCevapAnahtari(unittest.TestCase):
    """Programla birlikte verilen her örnek kitapta, cevap anahtarındaki hataların hepsi bulunmalı ve
    anahtarda olmayan hiçbir bulgu çıkmamalı."""

    def test_her_ornek_kitap(self):
        import ornek_kitaplari_olustur as ornek
        for kitap in ornek.KITAPLAR:
            yol = os.path.join(ornek.ORNEKLER, kitap["dosya"])
            if not os.path.exists(yol):
                self.skipTest(f"{kitap['dosya']} bulunamadı")
            with self.subTest(kitap=kitap["dosya"]):
                hatalar, _ = kitabi_denetle(yol, kitap["sinif"])
                eslesir = lambda h, b: (h.sayfa == b[0] and h.kriter == b[1]
                                        and b[3] in h.alinti + " " + h.aciklama)
                eksik = [b[:3] for b in kitap["hatalar"] if not any(eslesir(h, b) for h in hatalar)]
                fazla = [(h.sayfa, h.kriter, h.alinti) for h in hatalar
                         if not any(eslesir(h, b) for b in kitap["hatalar"])]
                self.assertEqual(eksik, [], "bulunamayan beklenen hatalar")
                self.assertEqual(fazla, [], "cevap anahtarında olmayan bulgular")


@unittest.skipUnless(os.path.exists(ORNEK_PDF), "ornek_kitap.pdf bulunamadı")
class InceleyiciKararlari(unittest.TestCase):
    """Bulgu kararları, notlar ve kontrol listesi bu bilgisayarda kaydedilip rapora yazılmalı."""

    def setUp(self):
        import tempfile
        import inceleme
        self.inceleme = inceleme
        self.gecici = tempfile.TemporaryDirectory()
        self.eski = (inceleme.KLASOR, inceleme.INCELEYICI_DOSYASI)
        inceleme.KLASOR = self.gecici.name           # gerçek kayıtlara dokunulmaz
        inceleme.INCELEYICI_DOSYASI = os.path.join(self.gecici.name, "inceleyici.json")
        self.h1 = Hata(20, 3, "Yazım", "Türkçe sözlükte bulunamayan kelime (olası yazım hatası).", "cigabayt")
        self.h2 = Hata(159, 15, "Yazım", "Türkçe sözlükte bulunamayan kelime (olası yazım hatası).", "bulnuz")
        self.h3 = Hata(40, 2, "Yaş Seviyesi", "Cümle çok uzun: 27 kelime", "...")

    def tearDown(self):
        self.inceleme.KLASOR, self.inceleme.INCELEYICI_DOSYASI = self.eski
        self.gecici.cleanup()

    def test_bulgu_kimligi_sabit_ve_ayirt_edici(self):
        i = self.inceleme
        self.assertEqual(i.bulgu_kimligi(self.h1), i.bulgu_kimligi(Hata(20, 3, "Yazım", self.h1.aciklama, "cigabayt")))
        self.assertNotEqual(i.bulgu_kimligi(self.h1), i.bulgu_kimligi(self.h2))

    def test_karar_kaydedilir_ve_geri_okunur(self):
        i = self.inceleme
        i.karar_kaydet("kitap1", "kitap.pdf", i.bulgu_kimligi(self.h1), i.HATA, "Doğrusu gigabayt")
        i.karar_kaydet("kitap1", "kitap.pdf", i.bulgu_kimligi(self.h3), i.HATA_DEGIL)
        veri = i.yukle("kitap1")                          # program yeniden açılmış gibi dosyadan okunur
        self.assertEqual(i.karar(veri, self.h1), {**i.karar(veri, self.h1), "karar": i.HATA, "not": "Doğrusu gigabayt"})
        self.assertEqual(i.karar(veri, self.h2)["karar"], i.INCELENMEDI)
        oz = i.ozet([self.h1, self.h2, self.h3], veri)
        self.assertEqual((oz[i.HATA], oz[i.HATA_DEGIL], oz[i.INCELENMEDI], oz["incelenen"]), (1, 1, 1, 2))
        # Kararı geri almak: notsuz "İncelenmedi" kaydı silinir
        i.karar_kaydet("kitap1", "kitap.pdf", i.bulgu_kimligi(self.h3), i.INCELENMEDI)
        self.assertNotIn(i.bulgu_kimligi(self.h3), i.yukle("kitap1")["kararlar"])

    def test_bozuk_dosya_programi_cokertmez(self):
        os.makedirs(self.inceleme.KLASOR, exist_ok=True)
        with open(os.path.join(self.inceleme.KLASOR, "bozuk.json"), "w", encoding="utf-8") as f:
            f.write("{yarım")
        self.assertEqual(self.inceleme.yukle("bozuk"), {"kararlar": {}, "kontrol_listesi": {}})

    def test_inceleyici_ve_kararlar_rapora_yazilir(self):
        i = self.inceleme
        i.karar_kaydet("kitap1", "kitap.pdf", i.bulgu_kimligi(self.h1), i.HATA, "Doğrusu gigabayt")
        i.kontrol_listesi_kaydet("kitap1", "kitap.pdf", {"4.1": i.UYGUN, "4.2": "", "4.4": i.UYGUN_DEGIL})
        i.inceleyici_kaydet(" Ayşe Yılmaz ", "Örnek Kurum")
        veri, kisi = i.yukle("kitap1"), i.inceleyici_yukle()
        self.assertEqual(veri["kontrol_listesi"], {"4.1": i.UYGUN, "4.4": i.UYGUN_DEGIL})
        self.assertEqual(kisi, {"ad": "Ayşe Yılmaz", "kurum": "Örnek Kurum"})
        ist = {"incelenen_paragraf": 10, "atlanan_paragraf": 0, "metinsiz_sayfalar": [], "okunabilirlik": None}
        metin = html_rapor([self.h1, self.h2], ist, "kitap.pdf", 9, inceleme_verisi=veri, inceleyici=kisi)
        for parca in ["İnceleme Durumu", "Hata (doğrulandı)", "Not: Doğrusu gigabayt", "Ayşe Yılmaz · Örnek Kurum",
                      "İnceleyici Onayı", "☒ Uygun &nbsp; ☐ Uygun değil", "☐ Uygun &nbsp; ☒ Uygun değil"]:
            self.assertIn(parca, metin)
        self.assertNotIn("http", metin, "rapor dış bağlantı içermemeli")


class ResmiMetinSayfalari(unittest.TestCase):
    """İstiklal Marşı ve Gençliğe Hitabe sayfaları tanınıp denetlenmemeli."""

    def test_resmi_metinler_taninir(self):
        from denetleyici import resmi_metin_sayfalari
        paragraflar = [
            Paragraf(3, 1, "İSTİKLÂL MARŞI", (0, 0, 1, 1), False),
            Paragraf(3, 2, "Korkma,  sönmez bu şafaklarda yüzen al sancak;", (0, 0, 1, 1), False),
            Paragraf(4, 1, "GENÇLİĞE HİTABE Ey Türk gençliği! Birinci vazifen, Türk istiklâlini...", (0, 0, 1, 1), False),
            # Bir ders sayfasında yalnızca adının geçmesi sayfayı atlatmamalı
            Paragraf(20, 1, "İstiklal Marşı'nın ilk kıtasını okuyunuz. Gençliğe Hitabe'yi tartışınız.", (0, 0, 1, 1), False),
        ]
        self.assertEqual(resmi_metin_sayfalari(paragraflar), {3: "İstiklal Marşı", 4: "Gençliğe Hitabe"})

    def test_bastan_sayfa_atlama(self):
        hatalar, ist = kitabi_denetle(ORNEK_PDF, sinif=4)
        self.assertTrue(any(h.sayfa == 1 for h in hatalar))
        hatalar, ist = kitabi_denetle(ORNEK_PDF, sinif=4, atlanacak_sayfa=1)
        self.assertFalse(any(h.sayfa == 1 for h in hatalar))
        self.assertEqual(ist["atlanan_bas_sayfa"], 1)


class GereksinimKontrolu(unittest.TestCase):
    """BASLAT.bat'ın açılışta yaptığı paket kontrolü (gereksinim_kontrol.py)."""

    def test_kurulu_paketler_requirements_ile_ayni(self):
        import gereksinim_kontrol
        for p in (gereksinim_kontrol.paket_durumu(ad, surum) for ad, surum in gereksinim_kontrol.gereksinimleri_oku()):
            self.assertEqual(p["durum"], "tamam", p)

    def test_eksik_ve_farkli_surum(self):
        import gereksinim_kontrol
        self.assertEqual(gereksinim_kontrol.paket_durumu("boyle-bir-paket-yok", "1.0")["durum"], "eksik")
        self.assertEqual(gereksinim_kontrol.paket_durumu("pandas", "0.0.1")["durum"], "farkli")
        # zeyrek'in farklı sürümü programı çalıştırmaz: eksik sayılır
        self.assertEqual(gereksinim_kontrol.paket_durumu("zeyrek", "0.0.1")["durum"], "eksik")

    def test_kilit_dosyasi(self):
        # Ana paketlerin sürümleri kilit dosyasında da aynı olmalı ve bu bilgisayardaki ortam kilide uymalı
        import gereksinim_kontrol
        kilit = {ad.lower(): s for ad, s in gereksinim_kontrol.gereksinimleri_oku(gereksinim_kontrol.KILIT)}
        for ad, surum in gereksinim_kontrol.gereksinimleri_oku():
            self.assertEqual(kilit.get(ad.lower()), surum, ad)
        yan = gereksinim_kontrol.yan_paketler()
        self.assertGreater(yan["toplam"], 0)
        self.assertEqual((yan["eksik"], yan["farkli"]), ([], []))


class UctanUca(unittest.TestCase):
    """Bilinçli hatalar içeren test PDF'inde üç kriterin de hatasını bulmalı."""

    def test_ornek_kitap(self):
        hatalar, ist = kitabi_denetle(ORNEK_PDF, sinif=4)
        kriterler = {h.kriter for h in hatalar}
        self.assertEqual(kriterler, {"Yazım", "Tutarlılık", "Yaş Seviyesi", "İçerik Güvenliği"})
        self.assertIn("Herkez", [h.alinti for h in hatalar])
        for h in hatalar:
            self.assertIsNotNone(h.konum, "her bulgunun sayfadaki konumu olmalı")

    def test_on_inceleme_raporu(self):
        hatalar, ist = kitabi_denetle(ORNEK_PDF, sinif=4)
        metin = html_rapor(hatalar, ist, "ornek_kitap.pdf", 4)
        for bolum in ["Bilimsel Yeterlik", "Dil ve Anlatım Yeterliği", "Çetinkaya-Uzun", "Bezirci-Yılmaz",
                      "4. Sınıf (İlkokul)", "ön inceleme", "İnceleme Kontrol Listesi",
                      "Güvenli, Etik ve Çevreci İçerik", "4.1 Kişisel verilerin korunması",
                      "Dayanaklar ve Kaynaklar", "Projede belirlenen kurallar", "Ateşman, E. (1997)"]:
            self.assertIn(bolum, metin)
        self.assertNotIn("http", metin, "rapor dış bağlantı içermemeli")

    def test_pdf_rapor(self):
        """PDF rapor üretilmeli; PDF'ten kopyalanan metin doğru olmalı (Türkçe "i" ve ayraçlar bozulmamalı)."""
        import pymupdf
        from rapor_pdf import pdf_rapor
        hatalar, ist = kitabi_denetle(ORNEK_PDF, sinif=4)
        pdf = pdf_rapor(hatalar, ist, "ornek_kitap.pdf", 4, inceleyici={"ad": "Ayşe Yılmaz", "kurum": "Örnek Kurum"})
        self.assertTrue(pdf.startswith(b"%PDF"))
        belge = pymupdf.open("pdf", pdf)
        metin = "".join(s.get_text() for s in belge).replace("\xa0", " ")
        for parca in ["Ders Kitabı Ön İnceleme Raporu", "İnceleme Durumu", "İnceleme Kontrol Listesi",
                      "İnceleyici Onayı", "Ayşe Yılmaz – Örnek Kurum", "Herkez", f"Sayfa 1 / {belge.page_count}"]:
            self.assertIn(parca, metin)
        self.assertNotIn("ඈ", metin, "lang='tr' yüzünden 'i' harfleri bozuk kopyalanıyordu")
        self.assertNotIn("ꞏ", metin, "orta nokta bozuk kopyalanıyordu")

    def test_pdf_yazi_tipinde_olmayan_karakter(self):
        from rapor_pdf import YAZI_TIPI_KLASORU, yazi_tipinde_olmayanlari_degistir
        if not os.path.exists(os.path.join(YAZI_TIPI_KLASORU, "arial.ttf")):
            self.skipTest("Arial yazı tipi yok")
        # Kitap PDF'lerinden gelen "özel kullanım" karakteri (U+F0F5) değiştirilir, Türkçe harfler kalır
        self.assertEqual(yazi_tipinde_olmayanlari_degistir("taş\uf0f5m ığüşöç İĞÜŞÖÇ"), "taş?m ığüşöç İĞÜŞÖÇ")

    def test_ilerleme_bildirimi(self):
        """Yükleme ekranı için: adımlar sırayla gelmeli, oran hiç geri gitmemeli ve %100'de bitmeli."""
        bildirimler = []
        kitabi_denetle(ORNEK_PDF, sinif=4, ilerleme=lambda adim, oran, ayrinti: bildirimler.append((adim, oran)))
        adimlar = [a for a, _ in bildirimler]
        oranlar = [o for _, o in bildirimler]
        self.assertEqual(sorted(set(adimlar)), list(range(len(ADIMLAR))))
        self.assertEqual(adimlar, sorted(adimlar))
        self.assertEqual(oranlar, sorted(oranlar))
        self.assertAlmostEqual(oranlar[-1], 1.0)


if __name__ == "__main__":
    unittest.main()
