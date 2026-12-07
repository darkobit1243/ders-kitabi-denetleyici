"""Arayüzün görsel tasarımı: renkler, CSS ve HTML parçaları.

Hiçbir dış kaynak (yazı tipi, CDN, internet adresi) kullanılmaz; simge base64 olarak sayfaya gömülür.
"""

import base64
import os
from html import escape

from surum import SURUM, UYGULAMA_ADI, UZUN_AD

LACIVERT = "#12315f"
KRITER_RENKLERI_HEX = {"Yazım": "#c62828", "Tutarlılık": "#1f5fbf", "Yaş Seviyesi": "#e67e00",
                       "İçerik Güvenliği": "#6a1b9a"}
KRITER_SIMGELERI = {"Yazım": "✎", "Tutarlılık": "⇄", "Yaş Seviyesi": "◔", "İçerik Güvenliği": "⚑"}

_SIMGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "simge.png")
with open(_SIMGE, "rb") as f:
    SIMGE_BASE64 = base64.b64encode(f.read()).decode()

CSS = f"""
<style>
/* Streamlit'in geliştirici menüsünü, Deploy butonunu ve üst renk şeridini gizle.
   Araç çubuğunun (stToolbar) tamamı gizlenmez: kenar çubuğunu yeniden açan buton onun içindedir. */
[data-testid="stMainMenu"], [data-testid="stToolbarActions"], [data-testid="stAppDeployButton"],
[data-testid="stDecoration"], [data-testid="stStatusWidget"], footer {{ display: none !important; }}
header[data-testid="stHeader"] {{ background: transparent; }}

/* Kenar çubuğunu açma butonu: kapatıldığında sol üstte belirgin bir "Menü" düğmesi olarak görünür */
[data-testid="stExpandSidebarButton"] {{ background: {LACIVERT} !important; color: #fff !important;
  border-radius: 8px !important; padding: 4px 10px !important; box-shadow: 0 2px 6px rgba(18,49,95,.25); }}
[data-testid="stExpandSidebarButton"]::after {{ content: "Menü"; font-size: .85rem; margin-left: 4px; }}
[data-testid="stExpandSidebarButton"] * {{ color: #fff !important; }}
.block-container {{ padding-top: 1.2rem; padding-bottom: 2rem; max-width: 1400px; }}

/* Üst bant */
.ust-bant {{ background: linear-gradient(135deg, {LACIVERT} 0%, #1d4a8a 100%); color: #fff;
  border-radius: 14px; padding: 22px 28px; display: flex; align-items: center; gap: 22px;
  margin-bottom: 18px; box-shadow: 0 4px 14px rgba(18, 49, 95, .18); }}
.ust-bant img {{ width: 68px; height: 68px; border-radius: 14px; background: #fff; padding: 4px; }}
.ust-bant h1 {{ color: #fff; font-size: 1.65rem; line-height: 1.25; margin: 0; padding: 0; font-weight: 700; }}
.ust-bant p {{ color: #d7e2f3; margin: 4px 0 0; font-size: .95rem; }}
.ust-satir {{ color: #b9c9e4; font-size: .78rem; letter-spacing: .06em; margin-bottom: 4px; font-weight: 600; }}
.rozetler {{ margin-left: auto; display: flex; flex-direction: column; gap: 6px; align-items: flex-end; }}
.rozet {{ background: rgba(255,255,255,.14); border: 1px solid rgba(255,255,255,.35); color: #fff;
  border-radius: 999px; padding: 3px 12px; font-size: .8rem; white-space: nowrap; }}

/* Kartlar */
.kart {{ background: #fff; border: 1px solid #e1e6ee; border-radius: 12px; padding: 16px 18px; height: 100%; }}
.kart h4 {{ margin: 0 0 6px; font-size: 1.02rem; color: {LACIVERT}; }}
.kart p {{ margin: 0; color: #4a5568; font-size: .9rem; line-height: 1.45; }}
.adim-no {{ display: inline-flex; width: 28px; height: 28px; border-radius: 50%; background: {LACIVERT};
  color: #fff; align-items: center; justify-content: center; font-weight: 700; margin-bottom: 8px; }}
.kriter-kart {{ border-left: 5px solid var(--renk); }}
.kriter-simge {{ font-size: 1.4rem; color: var(--renk); }}

/* Özet sayıları */
.ozet {{ background: #fff; border: 1px solid #e1e6ee; border-radius: 12px; padding: 14px 16px;
  border-top: 4px solid var(--renk, {LACIVERT}); }}
.ozet .deger {{ font-size: clamp(1.25rem, 2vw, 1.9rem); font-weight: 700; color: #1a202c; line-height: 1.1;
  white-space: nowrap; }}
.ozet .etiket {{ color: #5a6577; font-size: .85rem; margin-top: 2px; }}

/* Başlıklar ve bilgi kutuları */
.bolum-baslik {{ font-size: 1.1rem; font-weight: 700; color: {LACIVERT}; margin: 18px 0 8px; }}
.kitap-bilgi {{ background: #eef3fa; border: 1px solid #d3deee; border-radius: 10px; padding: 10px 14px;
  color: #1a202c; margin-bottom: 12px; }}
.bos-onizleme {{ border: 2px dashed #c9d3e2; border-radius: 12px; padding: 40px 20px; text-align: center;
  color: #6b778a; background: #fafbfd; }}
.ayrinti {{ background: #fff; border: 1px solid #e1e6ee; border-left: 5px solid var(--renk);
  border-radius: 10px; padding: 12px 14px; margin-bottom: 10px; font-size: .92rem; }}
.ayrinti b {{ color: {LACIVERT}; }}
.alt-bilgi {{ color: #6b778a; font-size: .8rem; text-align: center; margin-top: 28px;
  padding-top: 12px; border-top: 1px solid #e1e6ee; }}

/* Dayanaklar tablosu */
.dayanak-tablo {{ width: 100%; border-collapse: collapse; font-size: .88rem; background: #fff; }}
.dayanak-tablo th {{ background: #e8eef7; color: {LACIVERT}; text-align: left; padding: 7px 9px; }}
.dayanak-tablo td {{ border-top: 1px solid #e1e6ee; padding: 7px 9px; vertical-align: top; }}
.dayanak-tur {{ color: #fff; border-radius: 999px; padding: 2px 9px; font-size: .78rem; white-space: nowrap; }}

/* Kenar çubuğu */
section[data-testid="stSidebar"] {{ background: #fff; border-right: 1px solid #e1e6ee; }}
.kenar-baslik {{ display: flex; align-items: center; gap: 10px; margin-bottom: 4px; }}
.kenar-baslik img {{ width: 38px; height: 38px; border-radius: 8px; }}
.kenar-baslik span {{ font-weight: 700; color: {LACIVERT}; font-size: 1.05rem; line-height: 1.2; }}
.kenar-adim {{ font-weight: 700; color: {LACIVERT}; font-size: .9rem; margin: 14px 0 2px; }}
.durum {{ font-size: .82rem; color: #4a5568; background: #f4f6fa; border-radius: 8px; padding: 8px 10px;
  margin-top: 6px; line-height: 1.5; }}

/* İlk açılışta modüller yüklenirken bütün sayfayı kaplayan ekran (acilis.html ile aynı görünüm) */
.acilis {{ position: fixed; inset: 0; z-index: 1000100; display: flex; align-items: center; justify-content: center;
  background: linear-gradient(160deg, #f4f6fa 0%, #e3eaf5 100%); }}
.acilis-kutu {{ background: #fff; width: 92%; max-width: 520px; border-radius: 18px; overflow: hidden; text-align: center;
  box-shadow: 0 12px 40px rgba(18, 49, 95, .16); }}
.acilis-bant {{ background: linear-gradient(135deg, {LACIVERT} 0%, #1d4a8a 100%); color: #fff; padding: 26px 24px 22px; }}
.acilis-bant img {{ width: 78px; height: 78px; border-radius: 16px; background: #fff; padding: 5px; }}
.acilis-bant h2 {{ color: #fff; font-size: 1.4rem; margin: 12px 0 2px; padding: 0; }}
.acilis-bant p {{ color: #d7e2f3; margin: 0; font-size: .88rem; }}
.acilis-govde {{ padding: 22px 26px 24px; color: {LACIVERT}; font-weight: 600; display: flex; align-items: center;
  justify-content: center; gap: 12px; }}
.acilis-govde .cark {{ margin: 0; width: 26px; height: 26px; border-width: 3px; }}
.acilis-alt {{ color: #6b778a; font-size: .8rem; padding: 0 20px 18px; }}

/* Denetim sırasında gösterilen yükleme ekranı */
.yukleme-arka {{ position: fixed; inset: 0; z-index: 1000100; display: flex; align-items: center;
  justify-content: center; background: rgba(228, 234, 245, .94); padding: 16px; }}
.yukleme {{ background: #fff; border: 1px solid #e1e6ee; border-radius: 16px; padding: 30px 34px;
  width: 100%; max-width: 640px; box-shadow: 0 12px 40px rgba(18, 49, 95, .16); }}
.yukleme-ust {{ display: flex; align-items: center; gap: 18px; margin-bottom: 20px; }}
.yukleme-ust img {{ width: 54px; height: 54px; border-radius: 12px; }}
.yukleme-ust h3 {{ margin: 0; padding: 0; color: {LACIVERT}; font-size: 1.25rem; }}
.yukleme-ust p {{ margin: 2px 0 0; color: #5a6577; font-size: .9rem; }}
.cark {{ margin-left: auto; width: 34px; height: 34px; border-radius: 50%; border: 4px solid #dbe4f1;
  border-top-color: {LACIVERT}; animation: don 0.9s linear infinite; flex-shrink: 0; }}
@keyframes don {{ to {{ transform: rotate(360deg); }} }}
.cubuk {{ height: 12px; background: #e8eef7; border-radius: 999px; overflow: hidden; }}
.cubuk > div {{ height: 100%; border-radius: 999px; transition: width .3s ease;
  background: linear-gradient(90deg, {LACIVERT}, #2f6fc4, {LACIVERT}); background-size: 200% 100%;
  animation: akis 1.6s linear infinite; }}
@keyframes akis {{ from {{ background-position: 200% 0; }} to {{ background-position: 0 0; }} }}
.cubuk-alt {{ display: flex; justify-content: space-between; color: #5a6577; font-size: .85rem; margin: 6px 0 16px; }}
.cubuk-alt b {{ color: {LACIVERT}; }}
.adimlar {{ list-style: none; margin: 0; padding: 0; }}
.adimlar li {{ display: flex; align-items: center; gap: 10px; padding: 7px 0; color: #9aa5b5; font-size: .95rem;
  border-top: 1px solid #f0f3f8; }}
.adimlar li .im {{ width: 22px; height: 22px; border-radius: 50%; border: 2px solid #cfd8e6; display: inline-flex;
  align-items: center; justify-content: center; font-size: .75rem; flex-shrink: 0; }}
.adimlar li.bitti {{ color: #2e7d32; }}
.adimlar li.bitti .im {{ background: #2e7d32; border-color: #2e7d32; color: #fff; }}
.adimlar li.aktif {{ color: {LACIVERT}; font-weight: 700; }}
.adimlar li.aktif .im {{ border-color: {LACIVERT}; border-top-color: transparent; animation: don 0.9s linear infinite; }}
.adimlar li .ayr {{ margin-left: auto; font-weight: 400; color: #5a6577; font-size: .85rem; }}
.yukleme-not {{ margin-top: 14px; font-size: .82rem; color: #6b778a; background: #f4f6fa; border-radius: 8px;
  padding: 8px 12px; }}

/* İnceleme ilerlemesi */
.inceleme {{ background: #fff; border: 1px solid #e1e6ee; border-radius: 12px; padding: 12px 16px; margin: 12px 0 4px; }}
.inceleme-ust {{ display: flex; justify-content: space-between; align-items: baseline; flex-wrap: wrap; gap: 8px;
  margin-bottom: 8px; }}
.inceleme-ust b {{ color: {LACIVERT}; }}
.inceleme-sayilar span {{ margin-left: 14px; font-size: .88rem; color: #4a5568; white-space: nowrap; }}
.inceleme-sayilar i {{ display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 5px; }}
.inceleme-cubuk {{ height: 10px; background: #e8eef7; border-radius: 999px; overflow: hidden; display: flex; }}

/* Dosya yükleme alanını Türkçeleştir (Streamlit bu metinleri İngilizce gösteriyor) */
[data-testid="stFileUploaderDropzone"] button [data-testid="stMarkdownContainer"],
[data-testid="stFileUploaderDropzone"] button [data-testid="stIconMaterial"] {{ display: none !important; }}
[data-testid="stFileUploaderDropzone"] button::after {{ content: "📂  PDF dosyası seç"; font-size: .9rem; }}
[data-testid="stFileUploaderDropzoneInstructions"] span {{ display: none !important; }}
[data-testid="stFileUploaderDropzoneInstructions"] > div::after {{ content: "veya dosyayı buraya sürükleyin (en fazla 500 MB)";
  font-size: .8rem; color: #6b778a; }}
</style>
"""


def ust_bant() -> str:
    return f"""
<div class="ust-bant">
  <img src="data:image/png;base64,{SIMGE_BASE64}" alt="">
  <div>
    <div class="ust-satir">MİLLÎ EĞİTİM BAKANLIĞINA SUNULMAK ÜZERE HAZIRLANMIŞ ÖĞRENCİ PROJESİ</div>
    <h1>{escape(UZUN_AD)}</h1>
    <p>Ders kitabı PDF dosyalarında yazım, bilgi tutarlılığı, yaş seviyesine uygunluk ve içerik güvenliği denetimi</p>
  </div>
  <div class="rozetler">
    <span class="rozet">Sürüm {SURUM}</span>
    <span class="rozet">🔒 Çevrimdışı çalışır</span>
  </div>
</div>"""


def kenar_baslik() -> str:
    return (f'<div class="kenar-baslik"><img src="data:image/png;base64,{SIMGE_BASE64}" alt="">'
            f'<span>{escape(UYGULAMA_ADI)}</span></div>')


def kenar_adim(no: int, metin: str) -> str:
    return f'<div class="kenar-adim">{no}. {escape(metin)}</div>'


def adim_karti(no: int, baslik: str, metin: str) -> str:
    return f'<div class="kart"><div class="adim-no">{no}</div><h4>{escape(baslik)}</h4><p>{escape(metin)}</p></div>'


def kriter_karti(kriter: str, aciklama: str) -> str:
    renk = KRITER_RENKLERI_HEX[kriter]
    return (f'<div class="kart kriter-kart" style="--renk:{renk}"><div class="kriter-simge">'
            f'{KRITER_SIMGELERI[kriter]}</div><h4>{escape(kriter)}</h4><p>{escape(aciklama)}</p></div>')


def ozet_karti(deger, etiket: str, renk: str = LACIVERT) -> str:
    if isinstance(deger, int):
        deger = f"{deger:,}".replace(",", ".")    # Türkçe binlik ayırıcı: 1.393
    return (f'<div class="ozet" style="--renk:{renk}"><div class="deger">{deger}</div>'
            f'<div class="etiket">{escape(etiket)}</div></div>')


DAYANAK_RENKLERI = {"Resmî": "#12315f", "Bilimsel": "#2e7d32", "Proje": "#8a6d00"}


def dayanak_tablosu(satirlar) -> str:
    """Kriter – neye bakılıyor – dayanak türü – dayanak tablosu (uzun metinler satır kırarak gösterilir)."""
    govde = "".join(
        f"<tr><td><b>{escape(k)}</b></td><td>{escape(n)}</td>"
        f"<td><span class='dayanak-tur' style='background:{DAYANAK_RENKLERI.get(t, LACIVERT)}'>{escape(t)}</span></td>"
        f"<td>{escape(d)}</td></tr>" for k, n, t, d in satirlar)
    return ("<table class='dayanak-tablo'><tr><th>Kriter</th><th>Neye bakılıyor</th><th>Tür</th><th>Dayanak</th></tr>"
            f"{govde}</table>")


def inceleme_durumu(incelenen: int, toplam: int, hata: int, hata_degil: int) -> str:
    """İnceleyicinin kaç bulguya karar verdiğini gösteren çubuk (yeşil: hata, gri: hata değil)."""
    yuzde = round(100 * incelenen / toplam) if toplam else 0
    h, d = (100 * hata / toplam, 100 * hata_degil / toplam) if toplam else (0, 0)
    return f"""
<div class="inceleme">
  <div class="inceleme-ust">
    <div><b>İnceleme durumu:</b> {incelenen} / {toplam} bulguya karar verildi (%{yuzde})</div>
    <div class="inceleme-sayilar">
      <span><i style="background:#2e7d32"></i>Hata: {hata}</span>
      <span><i style="background:#8a94a6"></i>Hata değil: {hata_degil}</span>
      <span><i style="background:#e8eef7;border:1px solid #c9d3e2"></i>İncelenmedi: {toplam - incelenen}</span>
    </div>
  </div>
  <div class="inceleme-cubuk"><div style="width:{h:.2f}%;background:#2e7d32"></div>
    <div style="width:{d:.2f}%;background:#8a94a6"></div></div>
</div>"""


def acilis_ekrani() -> str:
    return f"""
<div class="acilis"><div class="acilis-kutu">
  <div class="acilis-bant"><img src="data:image/png;base64,{SIMGE_BASE64}" alt="">
    <h2>{escape(UYGULAMA_ADI)}</h2><p>{escape(UZUN_AD)}</p></div>
  <div class="acilis-govde"><div class="cark"></div>Türkçe dil ve PDF bileşenleri yükleniyor…</div>
  <div class="acilis-alt">🔒 Program internete bağlanmaz; bütün işlemler bu bilgisayarda yapılır.</div>
</div></div>"""


def yukleme_karti(kitap: str, adimlar, aktif: int, oran: float, ayrinti: str) -> str:
    """Denetim sürerken gösterilen ekran: ilerleme çubuğu ve adım listesi."""
    satirlar = []
    for i, adim in enumerate(adimlar):
        if i < aktif:
            sinif, im, ek = "bitti", "✓", ""
        elif i == aktif:
            sinif, im, ek = "aktif", "", escape(ayrinti)
        else:
            sinif, im, ek = "", "", ""
        satirlar.append(f'<li class="{sinif}"><span class="im">{im}</span>{escape(adim)}'
                        f'<span class="ayr">{ek}</span></li>')
    yuzde = round(oran * 100)
    return f"""
<div class="yukleme-arka"><div class="yukleme">
  <div class="yukleme-ust">
    <img src="data:image/png;base64,{SIMGE_BASE64}" alt="">
    <div><h3>Kitap denetleniyor</h3><p>{escape(kitap)}</p></div>
    <div class="cark"></div>
  </div>
  <div class="cubuk"><div style="width:{yuzde}%"></div></div>
  <div class="cubuk-alt"><span>Adım {min(aktif + 1, len(adimlar))} / {len(adimlar)}</span><b>%{yuzde}</b></div>
  <ul class="adimlar">{''.join(satirlar)}</ul>
  <div class="yukleme-not">🔒 Bütün işlemler bu bilgisayarda yapılıyor. Taranmış (resim) sayfalar varsa OCR
  nedeniyle ilk denetim birkaç dakika sürebilir; aynı kitabın sonraki denetimleri hızlıdır.</div>
</div></div>"""


def ayrinti_karti(baslik: str, metin: str, renk: str) -> str:
    return f'<div class="ayrinti" style="--renk:{renk}"><b>{escape(baslik)}</b><br>{escape(metin)}</div>'
