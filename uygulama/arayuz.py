"""Streamlit web arayüzü. Yalnızca bu bilgisayarda (localhost) çalışır, internete bağlanmaz.

Başlatmak için:  BASLAT.bat dosyasına veya masaüstü kısayoluna çift tıklayın  (veya: streamlit run arayuz.py)
"""

import hashlib
import json
import os
from datetime import datetime

import streamlit as st

import stil
from surum import ACIKLAMA, GELISTIRICI, SURUM, UYGULAMA_ADI

PROJE_KLASORU = os.path.dirname(os.path.abspath(__file__))
st.set_page_config(page_title=UYGULAMA_ADI, page_icon=os.path.join(PROJE_KLASORU, "simge.png"),
                   layout="wide", initial_sidebar_state="expanded")
st.markdown(stil.CSS, unsafe_allow_html=True)

# Programın ilk açılışında aşağıdaki modüller (PDF okuma, zeyrek Türkçe sözlüğü vb.) birkaç saniyede yüklenir.
# Bu sırada boş sayfa yerine yükleme ekranı gösterilir; modüller bir kez yüklendikten sonra ekran hiç görünmez.
_acilis = st.empty()
_acilis.markdown(stil.acilis_ekrani(), unsafe_allow_html=True)

import pandas as pd                                                   # noqa: E402
import pymupdf                                                        # noqa: E402

import kaynaklar                                                      # noqa: E402
from denetleyici import ADIMLAR, kitabi_denetle                       # noqa: E402
from kontrol_listesi import KAPSAM_NOTU, KAYNAK, durumlar             # noqa: E402
from olcutler import olcut_etiketi                                    # noqa: E402
from pdf_okuyucu import TESSDATA                                      # noqa: E402
from rapor import DEGERLENDIRME_DOSYASI, KRITER_ACIKLAMALARI, html_rapor  # noqa: E402
from yas_seviyesi import sinif_adi                                    # noqa: E402

_acilis.empty()

YUKLEME_KLASORU = os.path.join(PROJE_KLASORU, ".yuklenenler")  # OCR önbelleği dosya adını kullanıyor
ORNEKLER_KLASORU = os.path.join(os.path.dirname(PROJE_KLASORU), "ornekler")   # program klasörünün yanında
KRITERLER = ["Yazım", "Tutarlılık", "Yaş Seviyesi", "İçerik Güvenliği"]
KRITER_RENKLERI_PDF = {"Yazım": (0.78, 0.16, 0.16), "Tutarlılık": (0.12, 0.37, 0.75), "Yaş Seviyesi": (0.9, 0.5, 0.0),
                       "İçerik Güvenliği": (0.42, 0.11, 0.6)}



@st.cache_data(show_spinner=False)
def denetle(pdf_baytlari: bytes, dosya_adi: str, sinif: int, _ilerleme=None):
    """Aynı PDF ve sınıf için denetimi bir kez yapar; sonucu Streamlit önbelleğinde saklar.
    _ilerleme alt çizgiyle başladığı için Streamlit önbellek anahtarına katmaz."""
    os.makedirs(YUKLEME_KLASORU, exist_ok=True)
    yol = os.path.join(YUKLEME_KLASORU, os.path.basename(dosya_adi))
    with open(yol, "wb") as f:
        f.write(pdf_baytlari)
    hatalar, ist = kitabi_denetle(yol, sinif, ilerleme=_ilerleme)
    with pymupdf.open(yol) as belge:
        ist["sayfa_sayisi"] = len(belge)
    return hatalar, ist


def sayfa_goruntusu(pdf_baytlari: bytes, hata) -> bytes:
    """Hatanın bulunduğu sayfayı resim olarak çizer; paragrafı ve hatalı kelimeyi işaretler."""
    with pymupdf.open(stream=pdf_baytlari, filetype="pdf") as belge:
        sayfa = belge[hata.sayfa - 1]
        if hata.konum:
            kutu = pymupdf.Rect(hata.konum) + (-3, -3, 3, 3)
            sayfa.draw_rect(kutu, color=KRITER_RENKLERI_PDF.get(hata.kriter), width=2.5)
            # Yazım hatalarında kelimenin kendisini de sarı ile vurgula
            if hata.kriter == "Yazım" and len(hata.alinti) < 40 and not hata.alinti.startswith("..."):
                for r in sayfa.search_for(hata.alinti, clip=kutu):
                    vurgu = sayfa.add_highlight_annot(r)
                    vurgu.update()
        return sayfa.get_pixmap(dpi=120).tobytes("png")


SUTUNLAR = ["Sayfa", "Paragraf", "Kriter", "İnceleme Ölçütü", "Açıklama", "Alıntı", "Öneri"]


def tabloya_cevir(hatalar) -> pd.DataFrame:
    return pd.DataFrame([{
        "Sayfa": h.sayfa,
        "Paragraf": h.paragraf_no,
        "Kriter": h.kriter,
        "İnceleme Ölçütü": olcut_etiketi(h),
        "Açıklama": h.aciklama,
        "Alıntı": h.alinti,
        "Öneri": h.oneri,
    } for h in hatalar], columns=SUTUNLAR)


def dogruluk_metni() -> str:
    """degerlendirme.py ile ölçülen yakalama oranlarını kısa bir metne çevirir."""
    if not os.path.exists(DEGERLENDIRME_DOSYASI):
        return ""
    with open(DEGERLENDIRME_DOSYASI, encoding="utf-8") as f:
        d = json.load(f)
    oranlar = ", ".join(f"{tur} %{v['oran']:.0f}" for tur, v in d["yakalama"].items())
    return (f"\n\n**Doğruluk ölçümü.** {d['kitap']} kitabının rastgele paragraflarına türü bilinen hatalar "
            f"eklenmiş ve bulunma oranları ölçülmüştür: {oranlar}. Hata eklenmemiş {d['temiz_paragraf']} "
            f"paragrafta {d['temiz_paragraf_yazim_bulgusu']} yazım/noktalama ve "
            f"{d.get('temiz_paragraf_icerik_bulgusu', '-')} içerik güvenliği bulgusu çıkmıştır.")


def kontrol_listesi_tablosu(hatalar) -> pd.DataFrame:
    satirlar = []
    for madde, baslik, icerik, durum, sayi in durumlar(hatalar):
        if baslik:
            continue
        satirlar.append({
            "Madde": madde,
            "Kriter": icerik,
            "Program": durum + (f" – {sayi} bulgu" if sayi is not None else ""),
            "Uygun": False,
        })
    return pd.DataFrame(satirlar)


def alt_bilgi():
    st.markdown(f'<div class="alt-bilgi">{UYGULAMA_ADI} {SURUM} · Geliştiren: {GELISTIRICI} · {ACIKLAMA}<br>'
                'Tüm işlemler bu bilgisayarda yapılır; dosyalar internete gönderilmez.</div>',
                unsafe_allow_html=True)


def karsilama():
    st.markdown('<div class="bolum-baslik">Nasıl kullanılır?</div>', unsafe_allow_html=True)
    for sutun, (no, baslik, metin) in zip(st.columns(3), [
        (1, "Kitabı seçin", "Soldaki panelden ders kitabının PDF dosyasını yükleyin veya örnek kitaplardan birini seçin."),
        (2, "Sınıf düzeyini belirleyin", "Yaş Seviyesi denetimi, kitabın hitap ettiği sınıfa göre farklı ölçütler kullanır."),
        (3, "Denetimi başlatın", "Denetle butonuna basın. Bulgular sayfa ve paragraf bilgisiyle listelenir; "
                                 "bir bulgu seçildiğinde kitabın ilgili sayfası işaretlenmiş olarak gösterilir."),
    ]):
        sutun.markdown(stil.adim_karti(no, baslik, metin), unsafe_allow_html=True)

    st.markdown('<div class="bolum-baslik">Denetlenen kriterler</div>', unsafe_allow_html=True)
    for sutun, kriter in zip(st.columns(len(KRITERLER)), KRITERLER):
        sutun.markdown(stil.kriter_karti(kriter, KRITER_ACIKLAMALARI[kriter]), unsafe_allow_html=True)

    st.write("")
    yontem_bolumu()


def yontem_bolumu():
    """Programın yöntemi, dayandığı kurallar/kaynaklar ve sınırlamaları (kaynaklar.py'den)."""
    with st.expander("📚 Yöntem, Dayanaklar ve Sınırlamalar"):
        st.caption("Programın her bulgusunun hangi kurala dayandığı aşağıda belirtilmiştir. Resmî belgelere dayanan "
                   "kurallar, akademik yöntemler ve bu projede belirlenen kurallar ayrı ayrı gösterilir.")
        t1, t2, t3, t4, t5 = st.tabs(["Dayanaklar", "Yöntem", "Kaynakça", "Projede belirlenen kurallar", "Sınırlamalar"])

        with t1:
            st.markdown("**Hangi kurala ve kaynağa dayanıyoruz?**")
            st.markdown(stil.dayanak_tablosu(kaynaklar.KRITER_DAYANAKLARI), unsafe_allow_html=True)
            st.caption("Dayanak türü: **Resmî** = resmî belge veya kurum kuralı · **Bilimsel** = akademik yayın veya "
                       "açık kaynak dil aracı · **Proje** = bu projede belirlenen, resmî dayanağı olmayan kural.")

        with t2:
            st.markdown(
                "**Yazım ve Noktalama.** Türkçe'de sık yapılan yazım hataları listesi, Türkçe biçimbilim "
                "çözümleyicisi (zeyrek) ile sözlükte bulunmayan kelimeler, bitişik yazılan soru eki \"mi\" ve bağlaç "
                "\"ki\" (ör. \"gelecekmi\", \"biliyorumki\"), küçük harfle başlayan özel adlar (ör. \"türkiye\") ve "
                "noktalama kuralları.\n\n"
                "**Bilgi Tutarlılığı.** Kitabın bütünü taranır. Kelime kökleri neredeyse aynı olan ama farklı "
                "sayılar içeren bildirme cümleleri çelişki olarak raporlanır. Aynı kelimenin hem bitişik hem ayrı "
                "yazıldığı durumlar (ör. \"eş kenar\" / \"eşkenar\") da gösterilir.\n\n"
                "**Yaş Seviyesi.** Her paragrafın Ateşman okunabilirlik puanı sınıf düzeyine göre belirlenen eşikle "
                "karşılaştırılır; sınıf düzeyine göre çok uzun cümleler ayrıca raporlanır. Kitabın geneli için "
                "Türkçe'ye özgü üç formülün sonucu birlikte verilir: Ateşman (1997), Çetinkaya-Uzun (2010) ve "
                "Bezirci-Yılmaz (2010).\n\n"
                "**İçerik Güvenliği.** Kişisel veriler (doğrulama algoritmasına uyan T.C. kimlik numarası, telefon, "
                "kişisel e-posta, IBAN), reklam ve ticari unsurlar (®/™, resmî kurum dışı web adresleri, marka "
                "listesi, satış çağrıları), bağımlılık, şiddet ve hakaret içerebilecek ifadeler taranır. Kelimeler "
                "kökleriyle karşılaştırılır (\"biraz\" kelimesi \"bira\" sanılmaz). Bu bulgular hata değil, bağlamı "
                "kontrol edilmesi önerilen ifadelerdir.\n\n"
                "**İnceleme ölçütleri.** Bulgular TTKB'nin ölçüt başlıkları olan *Bilimsel Yeterlik*, *Dil ve "
                "Anlatım Yeterliği* ve *Güvenli, Etik ve Çevreci İçerik* altında gruplanır; sonuç ekranında 27 "
                "maddelik inceleme kontrol listesi yer alır."
                + dogruluk_metni()
            )

        with t3:
            st.markdown("**Resmî belgeler**\n\n" + "\n".join(f"- {k}" for k in kaynaklar.RESMI_BELGELER))
            st.markdown("**Bilimsel kaynaklar**\n\n" + "\n".join(f"- {k}" for k in kaynaklar.BILIMSEL_KAYNAKLAR))
            st.caption(kaynaklar.DOGRULAMA_NOTU)
            st.markdown("**Kullanılan açık kaynak araçlar**\n\n" + "\n".join(f"- {k}" for k in kaynaklar.ARACLAR))

        with t4:
            st.warning("Aşağıdaki kurallar resmî bir belgeden alınmamıştır; bu projede belirlenmiştir ve "
                       "gerekirse değiştirilebilir.")
            st.markdown("\n".join(f"- {k}" for k in kaynaklar.PROJE_KURALLARI))

        with t5:
            st.markdown("\n".join(f"- {k}" for k in kaynaklar.SINIRLAMALAR))


# ---------------- Kenar çubuğu: adım adım girişler ----------------
with st.sidebar:
    st.markdown(stil.kenar_baslik(), unsafe_allow_html=True)

    st.markdown(stil.kenar_adim(1, "Kitabı seçin"), unsafe_allow_html=True)
    ornekler = sorted(f for f in os.listdir(ORNEKLER_KLASORU) if f.lower().endswith(".pdf")) \
        if os.path.isdir(ORNEKLER_KLASORU) else []
    kaynak = st.radio("PDF kaynağı", ["Bilgisayardan yükle", "Örnek kitaplardan seç"],
                      disabled=not ornekler, label_visibility="collapsed")

    pdf_adi, pdf_baytlari = None, None
    if kaynak == "Bilgisayardan yükle":
        yuklenen = st.file_uploader("Ders kitabı PDF dosyası", type=["pdf"], label_visibility="collapsed")
        if yuklenen is not None:
            pdf_adi, pdf_baytlari = yuklenen.name, yuklenen.getvalue()
    else:
        pdf_adi = st.selectbox("Kitap", ornekler, label_visibility="collapsed")
        with open(os.path.join(ORNEKLER_KLASORU, pdf_adi), "rb") as f:
            pdf_baytlari = f.read()

    st.markdown(stil.kenar_adim(2, "Sınıf düzeyini belirleyin"), unsafe_allow_html=True)
    sinif = st.selectbox("Sınıf düzeyi", list(range(1, 13)), index=8, label_visibility="collapsed",
                         format_func=lambda s: sinif_adi(s, kademe_ile=True))

    st.markdown(stil.kenar_adim(3, "Denetimi başlatın"), unsafe_allow_html=True)
    baslat = st.button("Denetle", type="primary", width="stretch", disabled=pdf_baytlari is None)

    ocr = "✔ Taranmış sayfalar için OCR hazır" if TESSDATA else "⚠ OCR dil dosyaları bulunamadı"
    st.markdown(f'<div class="durum">🔒 Yerel çalışma: dosyalar internete gönderilmez<br>{ocr}</div>',
                unsafe_allow_html=True)

# ---------------- Ana bölüm ----------------
st.markdown(stil.ust_bant(), unsafe_allow_html=True)

anahtar = (hashlib.md5(pdf_baytlari).hexdigest(), sinif) if pdf_baytlari else None

if baslat:
    ekran = st.empty()     # yükleme ekranı; denetim bitince silinir
    son = {"durum": None}

    def ilerleme_goster(adim: int, oran: float, ayrinti: str):
        # Ekranı yalnızca yüzde veya adım değiştiğinde yenile (tarayıcıya gereksiz mesaj gitmesin)
        durum = (adim, round(oran * 100), ayrinti if adim != 1 else "")
        if durum == son["durum"]:
            return
        son["durum"] = durum
        ekran.markdown(stil.yukleme_karti(pdf_adi, ADIMLAR, adim, oran, ayrinti), unsafe_allow_html=True)

    ilerleme_goster(0, 0, "Hazırlanıyor")
    try:
        st.session_state["sonuc"] = denetle(pdf_baytlari, pdf_adi, sinif, _ilerleme=ilerleme_goster)
        st.session_state["anahtar"] = anahtar
        st.session_state["tarih"] = datetime.now()
        ekran.empty()
    except Exception as hata:   # bozuk veya şifreli PDF gibi durumlarda program çökmesin
        ekran.empty()
        st.session_state.pop("anahtar", None)
        st.error("Dosya denetlenemedi. PDF dosyası bozuk, şifreli veya desteklenmeyen biçimde olabilir.\n\n"
                 f"Teknik ayrıntı: {hata}")

if anahtar is None or st.session_state.get("anahtar") != anahtar:
    if pdf_baytlari is not None:
        st.info(f"**{pdf_adi}** seçildi. Denetimi başlatmak için soldaki **Denetle** butonuna basın.")
    karsilama()
    alt_bilgi()
    st.stop()

hatalar, ist = st.session_state["sonuc"]
sayilar = {k: sum(h.kriter == k for h in hatalar) for k in KRITERLER}

# ---------------- Özet ----------------
tarih = st.session_state.get("tarih")
st.markdown(f'<div class="kitap-bilgi">📘 <b>{pdf_adi}</b> &nbsp;·&nbsp; {sinif_adi(sinif, kademe_ile=True)} &nbsp;·&nbsp; '
            f'{ist["sayfa_sayisi"]} sayfa &nbsp;·&nbsp; formül/tablo olarak atlanan '
            f'{format(ist["atlanan_paragraf"], ",").replace(",", ".")} parça &nbsp;·&nbsp; '
            f'Denetim: {tarih:%d.%m.%Y %H:%M}</div>',
            unsafe_allow_html=True)

kartlar = [(ist["incelenen_paragraf"], "İncelenen paragraf", stil.LACIVERT)]
kartlar += [(sayilar[k], f"{k} bulgusu", stil.KRITER_RENKLERI_HEX[k]) for k in KRITERLER]
kartlar.append((len(hatalar), "Toplam olası hata", "#2e7d32"))
for sutun, (deger, etiket, renk) in zip(st.columns(len(kartlar)), kartlar):
    sutun.markdown(stil.ozet_karti(deger, etiket, renk), unsafe_allow_html=True)

if ist["metinsiz_sayfalar"]:
    st.warning(f"Şu sayfalarda metin okunamadı: {', '.join(map(str, ist['metinsiz_sayfalar']))}")

o = ist.get("okunabilirlik")
if o and o["olculen_paragraf"]:
    st.markdown('<div class="bolum-baslik">Kitabın genel okunabilirliği</div>', unsafe_allow_html=True)
    virgullu = lambda x: f"{x:.1f}".replace(".", ",")
    for sutun, (deger, etiket) in zip(st.columns(3), [
        (virgullu(o["atesman"]), f"Ateşman (1997) · {o['atesman_duzeyi']}"),
        (virgullu(o["cetinkaya_uzun"]), f"Çetinkaya-Uzun (2010) · {o['cetinkaya_duzeyi']}"),
        (virgullu(o["bezirci_yilmaz"]), f"Bezirci-Yılmaz (2010) · {o['bezirci_duzeyi']}"),
    ]):
        sutun.markdown(stil.ozet_karti(deger, etiket, stil.KRITER_RENKLERI_HEX["Yaş Seviyesi"]), unsafe_allow_html=True)
    oran = round(100 * o["seviye_ustu_paragraf"] / o["olculen_paragraf"])
    st.caption(f"Ortalama cümle {virgullu(o['ortalama_cumle'])} kelime, ortalama kelime {virgullu(o['ortalama_hece'])} "
               f"hece. Ölçülen {o['olculen_paragraf']} paragraftan {o['seviye_ustu_paragraf']} tanesi (%{oran}) "
               f"Bezirci-Yılmaz formülüne göre kitabın kademesinin üstünde. Formüller farklı sonuç verebildiği için "
               f"birlikte yorumlanmalıdır.")

st.write("")
ad = os.path.splitext(pdf_adi)[0]
i1, i2, _ = st.columns([1, 1, 2])
i1.download_button("📄 Denetim raporu", html_rapor(hatalar, ist, pdf_adi, sinif, tarih).encode("utf-8"),
                   file_name=f"denetim_raporu_{ad}.html", mime="text/html", width="stretch",
                   help="Yazdırılabilir rapor; tarayıcıda açıp Ctrl+P ile PDF olarak kaydedebilirsiniz.")
i2.download_button("📊 Excel tablosu",
                   tabloya_cevir(hatalar).to_csv(index=False, sep=";").encode("utf-8-sig"),
                   file_name=f"bulgular_{ad}.csv", mime="text/csv", width="stretch", disabled=not hatalar,
                   help="Bütün bulgular; Excel ile açılabilen CSV dosyası.")

with st.expander("📋 İnceleme Kontrol Listesi (27 madde)"):
    st.caption(f"Kaynak: {KAYNAK}. {KAPSAM_NOTU} Madde metinleri kısaltılmıştır. Otomatik taranan maddelerde "
               "bulgu sayısı verilmiştir; diğerleri uzman değerlendirmesi gerektirir. \"Uygun\" sütunu "
               "inceleyicinin işaretlemesi içindir ve yalnızca bu oturumda tutulur; yazdırılabilir raporda "
               "boş kutular yer alır.")
    st.data_editor(kontrol_listesi_tablosu(hatalar), hide_index=True, width="stretch", disabled=["Madde", "Kriter", "Program"],
                   column_config={"Madde": st.column_config.TextColumn(width="small"),
                                  "Kriter": st.column_config.TextColumn(width="large"),
                                  "Program": st.column_config.TextColumn(width="large"),
                                  "Uygun": st.column_config.CheckboxColumn(width="small")})

if not hatalar:
    st.success("Bu kitapta olası hata bulunamadı.")
    alt_bilgi()
    st.stop()

# ---------------- Bulgular ve sayfa önizleme ----------------
st.markdown('<div class="bolum-baslik">Bulgular</div>', unsafe_allow_html=True)
f1, f2 = st.columns([2, 1])
secenekler = ["Tümü"] + [k for k in KRITERLER if sayilar[k]]
secilen = f1.segmented_control(
    "Kriter", secenekler, default="Tümü", label_visibility="collapsed",
    format_func=lambda k: f"Tümü ({len(hatalar)})" if k == "Tümü" else f"{stil.KRITER_SIMGELERI[k]} {k} ({sayilar[k]})",
) or "Tümü"
arama = f2.text_input("Ara", placeholder="🔍 Bulgularda ara (ör. bulnuz, uzun)", label_visibility="collapsed")

gosterilecek = [h for h in hatalar if (secilen == "Tümü" or h.kriter == secilen)
                and (not arama or arama.lower() in (h.aciklama + " " + h.alinti).lower())]

sol, sag = st.columns([3, 2], gap="large")
with sol:
    st.caption(f"{len(gosterilecek)} bulgu · Kitabın ilgili sayfasını görmek için bir satır seçin.")
    secim = st.dataframe(
        tabloya_cevir(gosterilecek), width="stretch", hide_index=True, height=560,
        on_select="rerun", selection_mode="single-row",
        column_config={
            "Sayfa": st.column_config.NumberColumn(width="small"),
            "Paragraf": st.column_config.NumberColumn("Prg.", width="small"),
            "Kriter": st.column_config.TextColumn(width="small"),
            "İnceleme Ölçütü": st.column_config.TextColumn(width="medium"),
            "Açıklama": st.column_config.TextColumn(width="large"),
            "Alıntı": st.column_config.TextColumn(width="medium"),
            "Öneri": st.column_config.TextColumn(width="medium"),
        },
    )

with sag:
    secili = secim.selection.rows
    if secili and secili[0] < len(gosterilecek):
        h = gosterilecek[secili[0]]
        renk = stil.KRITER_RENKLERI_HEX[h.kriter]
        st.markdown(f'<div class="bolum-baslik" style="margin-top:0">Sayfa {h.sayfa} · Paragraf {h.paragraf_no}'
                    f' · <span style="color:{renk}">{h.kriter}</span></div>', unsafe_allow_html=True)
        st.markdown(stil.ayrinti_karti("İnceleme ölçütü", olcut_etiketi(h), renk), unsafe_allow_html=True)
        st.markdown(stil.ayrinti_karti("Açıklama", h.aciklama, renk), unsafe_allow_html=True)
        st.markdown(stil.ayrinti_karti("Alıntı", h.alinti, renk), unsafe_allow_html=True)
        if h.oneri:
            st.markdown(stil.ayrinti_karti("Öneri", h.oneri, renk), unsafe_allow_html=True)
        st.image(sayfa_goruntusu(pdf_baytlari, h), width="stretch")
    else:
        st.markdown('<div class="bos-onizleme">📄<br><br>Soldaki tablodan bir bulgu seçtiğinizde<br>'
                    'kitabın ilgili sayfası burada,<br>hatalı bölüm işaretlenmiş olarak gösterilir.</div>',
                    unsafe_allow_html=True)

yontem_bolumu()
alt_bilgi()
