"""Yazdırılabilir ön inceleme raporu (tek HTML dosyası).

Bulgular, Talim ve Terbiye Kurulu Başkanlığının taslak ders kitabı incelemesinde kullandığı ölçüt
başlıklarına (Bilimsel Yeterlik, Dil ve Anlatım Yeterliği) göre gruplanır. Rapor hiçbir dış kaynak
(yazı tipi, resim, internet adresi) kullanmaz; tarayıcıda açılır, Ctrl+P ile yazdırılabilir veya PDF
olarak kaydedilebilir.
"""

import json
import os
from collections import Counter
from datetime import datetime
from html import escape

import inceleme
import kaynaklar
from kontrol_listesi import KAPSAM_NOTU, KAYNAK, durumlar
from olcutler import ALT_BASLIK_SIRASI, OLCUT_SIRASI, olcut
from surum import ACIKLAMA, GELISTIRICI, SURUM, UYGULAMA_ADI, UZUN_AD
from yas_seviyesi import sinif_adi

DEGERLENDIRME_DOSYASI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "degerlendirme_sonucu.json")

KRITER_SIRASI = ["Yazım", "Tutarlılık", "Yaş Seviyesi", "İçerik Güvenliği"]
KRITER_ACIKLAMALARI = {
    "Yazım": "Sık yapılan yazım hataları, Türkçe sözlükte bulunmayan kelimeler, bitişik yazılan \"mi\" ve \"ki\", "
                 "küçük harfle yazılan özel adlar ve noktalama kuralları.",
    "Tutarlılık": "Kitabın farklı yerlerinde farklı sayılarla verilen aynı bilgi ve aynı kelimenin "
                  "farklı yazılışları.",
    "Yaş Seviyesi": "Ateşman, Çetinkaya-Uzun ve Bezirci-Yılmaz okunabilirlik formülleri ve sınıf düzeyine "
                    "göre çok uzun cümleler.",
    "İçerik Güvenliği": "Kişisel veriler (T.C. kimlik no, telefon, e-posta, IBAN), reklam ve ticari unsurlar, "
                        "bağımlılık, şiddet ve hakaret içerebilecek ifadeler.",
}

STIL = """
body { font-family: Arial, Helvetica, sans-serif; color: #1a1a1a; margin: 32px auto; padding: 0 16px;
       max-width: 1000px; font-size: 13px; background: #fff; }
td { overflow-wrap: anywhere; }
h1 { font-size: 20px; margin: 0 0 4px; color: #12315f; }
h2 { font-size: 15px; margin: 28px 0 8px; color: #12315f; border-bottom: 2px solid #12315f; padding-bottom: 4px; }
h3 { font-size: 13.5px; margin: 18px 0 6px; color: #1d4a8a; }
.ust { color: #555; font-size: 11px; letter-spacing: .05em; margin-bottom: 6px; }
.alt { color: #555; margin: 0 0 18px; }
table { border-collapse: collapse; width: 100%; margin-bottom: 8px; }
th, td { border: 1px solid #c8c8c8; padding: 5px 7px; text-align: left; vertical-align: top; }
th { background: #e8eef7; }
.bilgi td:first-child { width: 200px; font-weight: bold; background: #f5f7fa; }
.sayi { text-align: right; width: 60px; }
.uyari { border: 1px solid #d9a400; background: #fff8e1; padding: 10px 12px; margin: 16px 0; }
.not { color: #555; font-size: 12px; }
.alti { color: #666; font-size: 11px; margin-top: 32px; border-top: 1px solid #ccc; padding-top: 8px; }
.karar-hata { color: #1b5e20; font-weight: bold; } .karar-degil { color: #666; }
.imza td { height: 34px; }
@media print { body { margin: 12mm; } h2, h3 { break-after: avoid; } tr { break-inside: avoid; } }
"""

# PDF için sade stil. PyMuPDF'in HTML motoru tarayıcı kadar CSS desteklemez: başlık hücrelerindeki arka plan
# rengi satır aralarında gri şeritler çiziyordu, yüzde ile verilen sütun genişlikleri de uygulanmıyordu.
PDF_STIL = """
body { font-family: govde; font-size: 9pt; color: #1a1a1a; }
h1 { font-size: 16pt; color: #12315f; margin: 0 0 2pt 0; }
h2 { font-size: 12pt; color: #12315f; margin: 14pt 0 5pt 0; padding-bottom: 2pt; border-bottom: 1.5pt solid #12315f; }
h3 { font-size: 10pt; color: #1d4a8a; margin: 9pt 0 4pt 0; }
p { margin: 0 0 5pt 0; }
.ust { font-size: 7.5pt; color: #555; letter-spacing: 0.5pt; }
.alt { color: #555; margin-bottom: 8pt; }
table { border-collapse: collapse; width: 100%; margin-bottom: 5pt; }
th, td { border: 0.5pt solid #b0b0b0; padding: 2pt 3pt; text-align: left; vertical-align: top; }
th { font-weight: bold; color: #12315f; }
.bilgi td { padding: 2.5pt 4pt; }
.sayi { text-align: right; }
.uyari { border: 0.75pt solid #d9a400; padding: 6pt; margin: 8pt 0; }
.not { color: #555; font-size: 8pt; }
ul { margin: 0 0 4pt 0; }
.alti { color: #666; font-size: 7.5pt; margin-top: 14pt; padding-top: 4pt; }
.karar-hata { color: #1b5e20; font-weight: bold; } .karar-degil { color: #666; }
.imza td { padding: 9pt 4pt; }
"""

# Bulgu tablolarının sütun genişlikleri: tarayıcıda otomatik, PDF'te nokta (pt) cinsinden sabit
BULGU_BASLIKLARI = ["Sayfa", "Paragraf", "Açıklama", "Alıntı", "Öneri", "İnceleyici kararı"]
PDF_SUTUN_GENISLIKLERI = [30, 30, 175, 95, 60, 90]      # toplam 480 pt; A4'te kenar boşlukları sonrası ~515 pt


def _bulgu_basligi(pdf: bool) -> str:
    hucreler = []
    for i, (ad, genislik) in enumerate(zip(BULGU_BASLIKLARI, PDF_SUTUN_GENISLIKLERI)):
        sinif = " class='sayi'" if i < 2 else ""
        stil = f" style='width:{genislik}pt'" if pdf else ""
        hucreler.append(f"<th{sinif}{stil}>{'Prg.' if pdf and ad == 'Paragraf' else ad}</th>")
    return "<tr>" + "".join(hucreler) + "</tr>"


def atlanan_sayfalar_metni(istatistik) -> str:
    """Denetlenmeyen sayfaları açıklar: "3 (İstiklal Marşı), 4 (Gençliğe Hitabe); 1–10 (kullanıcı ayarı)"."""
    parcalar = []
    resmi = istatistik.get("resmi_metin_sayfalari") or {}
    if resmi:
        parcalar.append(", ".join(f"{s} ({ad})" for s, ad in sorted(resmi.items(), key=lambda x: int(x[0]))))
    bas = istatistik.get("atlanan_bas_sayfa") or 0
    if bas:
        parcalar.append(f"{'1' if bas == 1 else f'1–{bas}'} (kullanıcı ayarı: baştan {bas} sayfa)")
    return "; ".join(parcalar)


def _sayi(x, basamak=1) -> str:
    return f"{x:.{basamak}f}".replace(".", ",")


def _tam(x: int) -> str:
    return f"{x:,}".replace(",", ".")   # Türkçe binlik ayırıcı: 1.393


def okunabilirlik_bolumu(o: dict, sinif: int) -> list:
    if not o or not o["olculen_paragraf"]:
        return []
    oran = 100 * o["seviye_ustu_paragraf"] / o["olculen_paragraf"]
    kademe = "İlköğretim, 1-8" if sinif <= 8 else "Lise, 9-12"
    return [
        "<h3>Kitabın genel okunabilirliği</h3>",
        "<table><tr><th>Formül</th><th class='sayi'>Değer</th><th>Düzey</th></tr>",
        f"<tr><td>Ateşman (1997)</td><td class='sayi'>{_sayi(o['atesman'])}</td><td>{o['atesman_duzeyi']}</td></tr>",
        f"<tr><td>Çetinkaya-Uzun (2010)</td><td class='sayi'>{_sayi(o['cetinkaya_uzun'])}</td>"
        f"<td>{o['cetinkaya_duzeyi']}</td></tr>",
        f"<tr><td>Bezirci-Yılmaz (2010)</td><td class='sayi'>{_sayi(o['bezirci_yilmaz'])}</td>"
        f"<td>{o['bezirci_duzeyi']}</td></tr></table>",
        f"<p class='not'>Ortalama cümle uzunluğu {_sayi(o['ortalama_cumle'])} kelime, ortalama kelime uzunluğu "
        f"{_sayi(o['ortalama_hece'], 2)} hece. En az 15 kelimelik {o['olculen_paragraf']} paragrafın "
        f"{o['seviye_ustu_paragraf']} tanesi (%{_sayi(oran, 0)}) Bezirci-Yılmaz formülüne göre kitabın kademesinin "
        f"({kademe}) üstündedir. Formüller farklı sonuçlar verebildiği için birlikte yorumlanmalıdır; "
        f"Bezirci-Yılmaz formülü çok heceli terimlere yüksek ağırlık verdiğinden terim yoğun paragraflarda "
        f"yüksek sonuç üretir.</p>",
    ]


def dogruluk_bolumu() -> list:
    if not os.path.exists(DEGERLENDIRME_DOSYASI):
        return []
    with open(DEGERLENDIRME_DOSYASI, encoding="utf-8") as f:
        d = json.load(f)
    satirlar = "".join(f"<tr><td>{escape(tur)}</td><td class='sayi'>{v['bulunan']}/{v['denenen']}</td>"
                       f"<td class='sayi'>%{_sayi(v['oran'], 0)}</td></tr>" for tur, v in d["yakalama"].items())
    return [
        "<h2>Programın Doğruluk Ölçümü</h2>",
        f"<p class='not'>Gerçek bir ders kitabının ({escape(d['kitap'])}, {d['sinif']}. Sınıf) rastgele seçilen "
        f"paragraflarına türü bilinen hatalar eklenmiş ve programın bunları bulup bulmadığı ölçülmüştür "
        f"({d['tarih']}).</p>",
        f"<table><tr><th>Eklenen hata türü</th><th class='sayi'>Bulunan</th><th class='sayi'>Oran</th></tr>"
        f"{satirlar}</table>",
        f"<p class='not'>Hata eklenmemiş {d['temiz_paragraf']} paragrafta {d['temiz_paragraf_yazim_bulgusu']} "
        f"yazım/noktalama bulgusu (bir kısmı kitaptaki gerçek hatalar, bir kısmı yanlış alarm) ve "
        f"{d.get('temiz_paragraf_icerik_bulgusu', '-')} içerik güvenliği bulgusu çıkmıştır. "
        f"Yazım dışındaki testler, kuralların gerçek kitap metninde çalıştığını gösterir; kitapta doğal olarak "
        f"bulunabilecek her hata türünün bulunacağı anlamına gelmez.</p>",
    ]


def dayanaklar_bolumu() -> list:
    e = escape
    satirlar = "".join(f"<tr><td>{e(k)}</td><td>{e(n)}</td><td>{e(t)}</td><td>{e(d)}</td></tr>"
                       for k, n, t, d in kaynaklar.KRITER_DAYANAKLARI)
    liste = lambda ogeler: "<ul>" + "".join(f"<li>{e(o)}</li>" for o in ogeler) + "</ul>"
    return [
        "<h2>Dayanaklar ve Kaynaklar</h2>",
        "<h3>Hangi kurala ve kaynağa dayanılıyor?</h3>",
        "<table><tr><th>Kriter</th><th>Neye bakılıyor</th><th>Dayanak türü</th><th>Dayanak</th></tr>"
        f"{satirlar}</table>",
        "<p class='not'>Dayanak türü: Resmî = resmî belge veya kurum kuralı; Bilimsel = akademik yayın veya açık "
        "kaynak dil aracı; Proje = bu projede belirlenen, resmî dayanağı olmayan kural.</p>",
        "<h3>Projede belirlenen kurallar (resmî değildir)</h3>", liste(kaynaklar.PROJE_KURALLARI),
        "<h3>Sınırlamalar</h3>", liste(kaynaklar.SINIRLAMALAR),
        "<h3>Kaynakça</h3><p class='not'><b>Resmî belgeler</b></p>", liste(kaynaklar.RESMI_BELGELER),
        "<p class='not'><b>Bilimsel kaynaklar</b></p>", liste(kaynaklar.BILIMSEL_KAYNAKLAR),
        f"<p class='not'>{e(kaynaklar.DOGRULAMA_NOTU)}</p>",
        "<p class='not'><b>Kullanılan açık kaynak araçlar</b></p>", liste(kaynaklar.ARACLAR),
    ]


def kontrol_listesi_bolumu(hatalar, kararlar: dict = None, pdf: bool = False) -> list:
    kararlar = kararlar or {}
    # PDF yazı tipinde (Arial) ☐/☒ işaretleri bulunmadığı için PDF'te [X] / [ ] kullanılır
    if pdf:
        kutu = lambda madde, secenek: "[X]" if kararlar.get(madde) == secenek else "[ &nbsp;]"
    else:
        kutu = lambda madde, secenek: "☒" if kararlar.get(madde) == secenek else "☐"
    satirlar = []
    for madde, baslik, icerik, durum, sayi in durumlar(hatalar):
        if baslik:
            satirlar.append(f"<tr><th colspan='4'>{madde}. {escape(baslik)}</th></tr>")
        else:
            durum_metni = escape(durum) + (f" – <b>{sayi} bulgu</b>" if sayi is not None else "")
            ayrac = "<br>" if pdf else " &nbsp; "      # PDF'te dar sütunda alt alta
            satirlar.append(f"<tr><td class='sayi'>{madde}</td><td>{escape(icerik)}</td><td>{durum_metni}</td>"
                            f"<td>{kutu(madde, inceleme.UYGUN)} Uygun{ayrac}"
                            f"{kutu(madde, inceleme.UYGUN_DEGIL)} Uygun değil</td></tr>")
    return [
        "<h2>İnceleme Kontrol Listesi</h2>",
        f"<p class='not'>Kaynak: {escape(KAYNAK)}. {escape(KAPSAM_NOTU)} Madde metinleri kısaltılmıştır. "
        "Programın otomatik olarak taradığı maddelerde bulgu sayısı verilmiştir; diğer maddeler bağlam ve uzman "
        "yorumu gerektirdiğinden inceleyici tarafından değerlendirilmelidir.</p>",
        ("<table><tr><th class='sayi' style='width:30pt'>Madde</th><th style='width:210pt'>Kriter</th>"
         "<th style='width:160pt'>Program</th><th style='width:80pt'>İnceleyici</th></tr>" if pdf else
         "<table><tr><th class='sayi'>Madde</th><th>Kriter</th><th>Program</th><th>İnceleyici</th></tr>")
        + "".join(satirlar) + "</table>",
    ]


def inceleme_bolumu(hatalar, veri: dict) -> list:
    """İnceleyicinin kararlarının özeti: kaç bulgu doğrulandı, kaçı hata değil, kaçı incelenmedi."""
    oz = inceleme.ozet(hatalar, veri)
    dogrulanan = Counter(olcut(h)[0] for h in hatalar if inceleme.karar(veri, h)["karar"] == inceleme.HATA)
    satirlar = "".join(f"<tr><td>{ana}</td><td class='sayi'>{dogrulanan.get(ana, 0)}</td></tr>"
                       for ana in OLCUT_SIRASI if dogrulanan.get(ana))
    parca = [
        "<h2>İnceleme Durumu</h2>",
        "<table><tr><th>İnceleyici kararı</th><th class='sayi'>Bulgu</th></tr>",
        f"<tr><td>Hata (inceleyici tarafından doğrulandı)</td><td class='sayi'>{oz[inceleme.HATA]}</td></tr>",
        f"<tr><td>Hata değil (yanlış alarm)</td><td class='sayi'>{oz[inceleme.HATA_DEGIL]}</td></tr>",
        f"<tr><td>İncelenmedi</td><td class='sayi'>{oz[inceleme.INCELENMEDI]}</td></tr>",
        f"<tr><th>Toplam</th><th class='sayi'>{oz['toplam']}</th></tr></table>",
    ]
    if satirlar:
        parca.append("<h3>Doğrulanan hataların ölçütlere dağılımı</h3><table><tr><th>İnceleme ölçütü</th>"
                     f"<th class='sayi'>Hata</th></tr>{satirlar}</table>")
    if oz[inceleme.INCELENMEDI]:
        parca.append(f"<p class='not'>{oz[inceleme.INCELENMEDI]} bulgu henüz incelenmemiştir; bu bulgular olası "
                     "hata olarak kabul edilmelidir.</p>")
    return parca


def imza_bolumu(inceleyici: dict) -> list:
    ad = escape(inceleyici.get("ad") or "") or "&nbsp;"
    kurum = escape(inceleyici.get("kurum") or "") or "&nbsp;"
    return ["<h2>İnceleyici Onayı</h2>",
            "<table class='bilgi imza'>",
            f"<tr><td>Adı soyadı</td><td>{ad}</td></tr>",
            f"<tr><td>Kurumu / birimi</td><td>{kurum}</td></tr>",
            "<tr><td>Tarih</td><td>&nbsp;</td></tr><tr><td>İmza</td><td>&nbsp;</td></tr></table>"]


def html_rapor(hatalar, istatistik, kitap_adi: str, sinif: int, tarih: datetime = None,
               inceleme_verisi: dict = None, inceleyici: dict = None, pdf: bool = False) -> str:
    """inceleme_verisi: inceleme.yukle() sonucu (kararlar ve kontrol listesi); inceleyici: {"ad", "kurum"}.
    pdf=True: PDF'e çevrilecek sürüm (rapor_pdf.py); sade stil ve sabit sütun genişlikleri kullanılır."""
    tarih = tarih or datetime.now()
    inceleyici = inceleyici or {}
    veri = inceleme_verisi or {"kararlar": {}, "kontrol_listesi": {}}
    e = escape
    ana_sayilar = Counter(olcut(h)[0] for h in hatalar)
    alt_sayilar = Counter(olcut(h) for h in hatalar)

    parcalar = [
        "<!DOCTYPE html><html lang='tr'><head><meta charset='utf-8'>",
        f"<title>Ön İnceleme Raporu – {e(kitap_adi)}</title><style>{PDF_STIL if pdf else STIL}</style></head><body>",
        "<div class='ust'>MİLLÎ EĞİTİM BAKANLIĞINA SUNULMAK ÜZERE HAZIRLANMIŞ ÖĞRENCİ PROJESİ</div>",
        f"<h1>Ders Kitabı Ön İnceleme Raporu</h1><p class='alt'>{e(UZUN_AD)}</p>",
        "<table class='bilgi'>",
        f"<tr><td>Kitap dosyası</td><td>{e(kitap_adi)}</td></tr>",
        f"<tr><td>Sınıf düzeyi</td><td>{sinif_adi(sinif, kademe_ile=True)}</td></tr>",
        f"<tr><td>Denetim tarihi</td><td>{tarih:%d.%m.%Y %H:%M}</td></tr>",
    ]
    if "sayfa_sayisi" in istatistik:
        parcalar.append(f"<tr><td>Sayfa sayısı</td><td>{istatistik['sayfa_sayisi']}</td></tr>")
    parcalar.append(f"<tr><td>İncelenen paragraf</td><td>{_tam(istatistik['incelenen_paragraf'])} "
                    f"(formül/tablo olarak atlanan: {_tam(istatistik['atlanan_paragraf'])})</td></tr>")
    if istatistik["metinsiz_sayfalar"]:
        sayfalar = ", ".join(str(s) for s in istatistik["metinsiz_sayfalar"])
        parcalar.append(f"<tr><td>Metin okunamayan sayfalar</td><td>{sayfalar}</td></tr>")
    if atlanan_sayfalar_metni(istatistik):
        parcalar.append(f"<tr><td>Denetlenmeyen sayfalar</td><td>{e(atlanan_sayfalar_metni(istatistik))}</td></tr>")
    parcalar.append(f"<tr><td>Program</td><td>{e(UYGULAMA_ADI)} {SURUM}</td></tr>")
    if inceleyici.get("ad") or inceleyici.get("kurum"):
        parcalar.append(f"<tr><td>İnceleyici</td><td>{e(inceleyici.get('ad', ''))}"
                        + (f" · {e(inceleyici['kurum'])}" if inceleyici.get("kurum") else "") + "</td></tr>")
    parcalar.append("</table>")

    parcalar.append(
        "<div class='uyari'><b>Önemli:</b> Bu rapor bir <b>ön inceleme</b> raporudur. Bulgular otomatik olarak "
        "üretilmiş <b>olası</b> hatalardır ve her birinin kitapta bir uzman tarafından kontrol edilmesi gerekir. "
        "Bulgular, Talim ve Terbiye Kurulu Başkanlığının ders kitabı incelemesinde kullandığı ölçüt "
        "başlıklarından <i>Bilimsel Yeterlik</i>, <i>Dil ve Anlatım Yeterliği</i> ve <i>Güvenli, Etik ve Çevreci "
        "İçerik</i> altında gruplanmıştır; rapor resmî incelemenin yerine geçmez ve bu ölçütlerin tamamını "
        "kapsamaz. <i>Güvenli, Etik ve Çevreci İçerik</i> başlığındaki bulgular hata değil, bağlamı kontrol "
        "edilmesi önerilen ifadelerdir. Matematik formülleri ve tablolar denetlenmez; taranmış sayfalarda OCR "
        "kaynaklı okuma hataları olabilir.</div>")

    # Özet: ölçüt -> alt başlık -> bulgu sayısı
    parcalar.append("<h2>Özet</h2><table><tr><th>İnceleme ölçütü</th><th>Alt başlık</th>"
                    "<th class='sayi'>Bulgu</th></tr>")
    for ana in OLCUT_SIRASI:
        for alt in ALT_BASLIK_SIRASI:
            if alt_sayilar.get((ana, alt)):
                parcalar.append(f"<tr><td>{ana}</td><td>{alt}</td><td class='sayi'>{alt_sayilar[(ana, alt)]}</td></tr>")
    parcalar.append(f"<tr><th colspan='2'>Toplam</th><th class='sayi'>{len(hatalar)}</th></tr></table>")
    parcalar += inceleme_bolumu(hatalar, veri)

    # Bulgular: ölçüt başlıkları altında
    for ana in OLCUT_SIRASI:
        parcalar.append(f"<h2>{ana} ({ana_sayilar.get(ana, 0)})</h2>")
        if ana == "Dil ve Anlatım Yeterliği":
            parcalar += okunabilirlik_bolumu(istatistik.get("okunabilirlik"), sinif)
        if not ana_sayilar.get(ana):
            parcalar.append("<p class='not'>Bu başlık altında olası hata bulunamadı.</p>")
        for alt in ALT_BASLIK_SIRASI:
            bulgular = [h for h in hatalar if olcut(h) == (ana, alt)]
            if not bulgular:
                continue
            parcalar.append(f"<h3>{alt} ({len(bulgular)})</h3><table>{_bulgu_basligi(pdf)}")
            for h in bulgular:
                k = inceleme.karar(veri, h)
                sinif_ = {inceleme.HATA: "karar-hata", inceleme.HATA_DEGIL: "karar-degil"}.get(k["karar"], "")
                karar_metni = f"<span class='{sinif_}'>{e(inceleme.KARAR_ADLARI[k['karar']])}</span>"
                if k.get("not"):
                    karar_metni += f"<br><span class='not'>Not: {e(k['not'])}</span>"
                parcalar.append(f"<tr><td class='sayi'>{h.sayfa}</td><td class='sayi'>{h.paragraf_no}</td>"
                                f"<td>{e(h.aciklama)}</td><td>{e(h.alinti)}</td><td>{e(h.oneri)}</td>"
                                f"<td>{karar_metni}</td></tr>")
            parcalar.append("</table>")

    parcalar += kontrol_listesi_bolumu(hatalar, veri.get("kontrol_listesi"), pdf)
    parcalar += imza_bolumu(inceleyici)
    parcalar += dogruluk_bolumu()
    parcalar += dayanaklar_bolumu()

    parcalar.append(f"<p class='alti'>{e(UYGULAMA_ADI)} {SURUM} · Geliştiren: {e(GELISTIRICI)} · "
                    f"{e(ACIKLAMA)} Tüm işlemler bilgisayarda yerel olarak yapılmıştır.</p></body></html>")
    return "".join(parcalar)
