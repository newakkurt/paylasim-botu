# -*- coding: utf-8 -*-
"""İslami X gönderileri için üç dilli görsel kart üretici.

Her günlük içerik (ayet, hadis, dua, sure, siyer, dinî bilgi) için 1080×1350 px
bir kart HTML'i üretir; Playwright + Chromium ile PNG'ye çevirir. Kartta içerik
Arapça, Türkçe ve İngilizce olarak birlikte yer alır; X gönderisinin metni ise
kısa Türkçe açıklamadır (islami_x.py tarafından aynen kullanılır).

Komut satırı:
  python islami_kart.py --tarih 2027-01-03 --slot ayet --html kart.html   # HTML üret (önizleme)
  python islami_kart.py --tarih 2027-01-03 --hepsi --png-klasor kartlar   # 6 kartı PNG üret (Playwright gerekir)
"""
from __future__ import annotations

import argparse
import html as _html
import sys
from datetime import date
from pathlib import Path

KOK = Path(__file__).resolve().parent
if str(KOK) not in sys.path:
    sys.path.insert(0, str(KOK))

import islami_x as ix  # noqa: E402

SLOT_BASLIK_EN = {
    "ayet": "Verse of the Day",
    "hadis": "Hadith of the Day",
    "dua": "Dua of the Day",
    "sure": "Surah of the Day",
    "siyer": "From the Seerah",
    "bilgi": "Islamic Knowledge",
}

FONTS_LINK = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
    '<link href="https://fonts.googleapis.com/css2?'
    "family=Amiri:wght@400;700&family=Amiri+Quran&family=Noto+Color+Emoji"
    "&family=Manrope:wght@400;600;700;800&family=Playfair+Display:wght@600;700;800"
    '&display=swap" rel="stylesheet">'
)


def _e(metin) -> str:
    return _html.escape(str(metin or ""), quote=False)


CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { width: 1080px; height: 1350px; overflow: hidden; background: #04231d; }
body { -webkit-font-smoothing: antialiased; text-rendering: optimizeLegibility; }
.card {
  position: relative; width: 1080px; height: 1350px; overflow: hidden;
  background:
    radial-gradient(820px 620px at 84% 12%, rgba(212,175,55,.16), transparent 62%),
    radial-gradient(760px 560px at 8% 88%, rgba(16,185,129,.16), transparent 64%),
    linear-gradient(160deg, #03211b 0%, #063a30 48%, #072b3d 100%);
  color: #f6f1e3; font-family: 'Manrope', 'Segoe UI', sans-serif;
}
.pattern {
  position: absolute; inset: 0; opacity: .085;
  background-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='96' height='96' viewBox='0 0 96 96'><g fill='none' stroke='%23d4af37' stroke-width='1'><path d='M48 3 L59.5 36.5 L93 48 L59.5 59.5 L48 93 L36.5 59.5 L3 48 L36.5 36.5 Z'/><rect x='25' y='25' width='46' height='46' transform='rotate(45 48 48)'/><circle cx='48' cy='48' r='9'/></g></svg>");
}
.glow { position: absolute; inset: 0; background: radial-gradient(1250px 900px at 50% 45%, transparent 55%, rgba(0,0,0,.42) 100%); }
.frame { position: absolute; inset: 30px; border: 1.5px solid rgba(228,197,107,.55); border-radius: 26px; pointer-events: none; }
.frame::before { content: ""; position: absolute; inset: 10px; border: 1px dashed rgba(228,197,107,.22); border-radius: 18px; }
.inner { position: absolute; inset: 62px 74px 52px 74px; display: flex; flex-direction: column; }

header { flex: 0 0 auto; text-align: center; }
.kicker { font-size: 19px; letter-spacing: 7px; font-weight: 700; color: #e4c56b; text-transform: uppercase; }
.slot-tr {
  font-family: 'Playfair Display', Georgia, serif; font-weight: 800; font-size: 66px; line-height: 1.08;
  margin-top: 8px; letter-spacing: .5px; text-transform: uppercase;
  background: linear-gradient(180deg, #fff8e6 10%, #f0d98d 58%, #c89b32 100%);
  -webkit-background-clip: text; background-clip: text; color: transparent;
  filter: drop-shadow(0 3px 12px rgba(0,0,0,.35));
}
.slot-en { margin-top: 2px; font-size: 18px; letter-spacing: 4px; text-transform: uppercase; color: rgba(246,241,227,.62); font-weight: 600; }
.ornament { display: flex; align-items: center; justify-content: center; gap: 14px; margin: 16px 0 10px; }
.ornament .line { height: 1px; width: 150px; background: linear-gradient(90deg, transparent, rgba(228,197,107,.75)); }
.ornament .line.r { background: linear-gradient(90deg, rgba(228,197,107,.75), transparent); }
.ornament .star { color: #e4c56b; font-size: 17px; }

main.content {
  flex: 1 1 auto; min-height: 0; overflow: hidden;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  text-align: center; gap: 1.05em; padding: 0.35em 0;
  font-size: 34px;
}
.arabic { font-family: 'Amiri', 'Amiri Quran', 'Segoe UI', serif; direction: rtl; }
.ayah-wrap { display: flex; flex-direction: column; align-items: center; gap: .28em; }
.arabic.ayah { font-family: 'Amiri Quran', 'Amiri', 'Segoe UI', serif; font-size: 1.72em; line-height: 1.75; color: #f4dc90; text-shadow: 0 3px 16px rgba(0,0,0,.45); }
.arabic.ref-ar { font-size: .62em; color: rgba(228,197,107,.78); letter-spacing: 0; }
.arabic.soz { font-size: 1.5em; line-height: 1.8; color: #f4dc90; text-shadow: 0 3px 16px rgba(0,0,0,.45); }
.arabic.etiket { font-size: 1.05em; color: #e4c56b; padding-bottom: .25em; border-bottom: 1px solid rgba(228,197,107,.28); }
.arabic.sure-name { font-size: 1.95em; line-height: 1.55; color: #f4dc90; text-shadow: 0 3px 16px rgba(0,0,0,.45); }
.arabic.sure-meta { font-size: .68em; color: rgba(228,197,107,.8); }

.lang { display: flex; flex-direction: column; align-items: center; gap: .28em; }
.lang-label { font-size: .46em; letter-spacing: 4px; font-weight: 800; color: #e4c56b; text-transform: uppercase; }
.lang-title { font-family: 'Playfair Display', Georgia, serif; font-weight: 700; font-size: .98em; line-height: 1.28; color: #fbf5e4; }
.lang-title.en { font-style: italic; font-weight: 600; }
.lang-text { line-height: 1.5; color: #f6f1e3; font-weight: 600; font-size: .96em; max-width: 900px; }
.lang-text.en { color: rgba(246,241,227,.82); font-weight: 500; font-size: .84em; line-height: 1.48; }
.mini { font-size: .5em; color: rgba(246,241,227,.55); letter-spacing: .5px; }
.chip {
  margin-top: .1em; display: inline-block; border: 1px solid rgba(228,197,107,.5); background: rgba(212,175,55,.10);
  color: #f1e3b5; border-radius: 999px; padding: .34em 1.15em; font-size: .5em; font-weight: 700; letter-spacing: .6px; text-align: center;
  max-width: 900px;
}
.chip .gold { color: #f0d98d; }

footer { flex: 0 0 auto; display: flex; align-items: center; justify-content: space-between; padding-top: 16px; border-top: 1px solid rgba(228,197,107,.25); font-size: 18px; color: rgba(246,241,227,.62); letter-spacing: 1px; font-weight: 600; }
footer .marka { color: #e4c56b; font-weight: 800; letter-spacing: 3px; text-transform: uppercase; font-size: 16px; }
"""

JS_FIT = """
<script>
(async () => {
  try { await document.fonts.ready; } catch (e) {}
  const content = document.querySelector('main.content');
  const sigar = () => {
    const kids = [...content.children];
    if (!kids.length) return true;
    let ust = Infinity, alt = -Infinity;
    for (const k of kids) {
      const r = k.getBoundingClientRect();
      ust = Math.min(ust, r.top);
      alt = Math.max(alt, r.bottom);
    }
    return (alt - ust) <= (content.clientHeight - 12);
  };
  let fs = 34;
  content.style.fontSize = fs + 'px';
  let guard = 0;
  while (!sigar() && fs > 13 && guard < 80) {
    fs -= 1;
    content.style.fontSize = fs + 'px';
    guard += 1;
  }
  document.body.dataset.hazir = '1';
  document.body.dataset.font = fs + 'px';
  document.body.dataset.sigdi = sigar() ? '1' : '0';
})();
</script>
"""


def _lang(etiket: str, icerik_html: str) -> str:
    return f'<div class="lang"><div class="lang-label">{etiket}</div>{icerik_html}</div>'


def icerik_html(slot: str, kayit: dict) -> str:
    """Slot ve içerik kaydından kartın gövde HTML'ini üretir."""
    if slot == "ayet":
        a = kayit
        return "".join([
            '<div class="ayah-wrap">'
            f'<div class="arabic ayah">﴿{_e(a["ar"])}﴾</div>'
            f'<div class="arabic ref-ar">{_e(a["sure_ar"])} {a["sure_no"]}:{a["ayet_no"]}</div>'
            '</div>',
            _lang("TÜRKÇE", f'<div class="lang-text tr">{_e(a["tr"])}</div>'),
            _lang("ENGLISH", f'<div class="lang-text en">{_e(a["en"])}</div>'),
            f'<div class="chip">{_e(a["sure_tr"])} Suresi · {a["ayet_no"]}. ayet</div>',
        ])

    if slot in ("hadis", "dua"):
        k = kayit
        if k.get("tur") == "kuran":  # Kur'an'dan dua ayeti — ayet gibi göster
            return "".join([
                '<div class="ayah-wrap">'
                f'<div class="arabic ayah">﴿{_e(k["ar"])}﴾</div>'
                f'<div class="arabic ref-ar">{_e(k["sure_ar"])} {k["sure_no"]}:{k["ayet_no"]}</div>'
                '</div>',
                _lang("TÜRKÇE", f'<div class="lang-text tr">{_e(k["tr"])}</div>'),
                _lang("ENGLISH", f'<div class="lang-text en">{_e(k["en"])}</div>'),
                f'<div class="chip">{_e(k["sure_tr"])} Suresi · {k["ayet_no"]}. ayet</div>',
            ])
        kaynak = _e(k.get("kaynak_tr", ""))
        derece = _e(k.get("derece_tr", ""))
        chip = kaynak + (f' · <span class="gold">{derece}</span>' if derece else "")
        return "".join([
            f'<div class="arabic soz">«{_e(k["ar"])}»</div>',
            _lang("TÜRKÇE", f'<div class="lang-text tr">{_e(k["tr"])}</div>'),
            _lang("ENGLISH", f'<div class="lang-text en">{_e(k["en"])}</div>'),
            f'<div class="chip">{chip}</div>',
        ])

    if slot == "sure":
        s = kayit
        inis_ar = "مكية" if s.get("inis_tr") == "Mekke" else "مدنية"
        return "".join([
            f'<div class="arabic sure-name">{_e(s["ad_ar"])}</div>',
            f'<div class="arabic sure-meta">{s["ayet"]} آيات · {inis_ar}</div>',
            _lang("TÜRKÇE",
                  f'<div class="lang-title">{_e(s["ad_tr"])} Suresi — {_e(s["anlam_tr"])}</div>'
                  f'<div class="lang-text tr">{_e(s["tema_tr"])}</div>'
                  f'<div class="mini">{_e(s["inis_tr"])} dönemi · {s["ayet"]} ayet</div>'),
            _lang("ENGLISH",
                  f'<div class="lang-title en">{_e(s["ad_en"])} — {_e(s["anlam_en"])}</div>'
                  f'<div class="lang-text en">{_e(s["tema_en"])}</div>'
                  f'<div class="mini">{_e(s["inis_en"])} · {s["ayet"]} verses</div>'),
        ])

    if slot == "siyer":
        s = kayit
        return "".join([
            '<div class="arabic etiket">السيرة النبوية</div>',
            _lang(f'TÜRKÇE · {_e(s["tarih"])}',
                  f'<div class="lang-title">{_e(s["baslik_tr"])}</div>'
                  f'<div class="lang-text tr">{_e(s["metin_tr"])}</div>'),
            _lang(f'ENGLISH · {_e(s["tarih"])}',
                  f'<div class="lang-title en">{_e(s["baslik_en"])}</div>'
                  f'<div class="lang-text en">{_e(s["metin_en"])}</div>'),
        ])

    if slot == "bilgi":
        b = kayit
        return "".join([
            '<div class="arabic etiket">معلومة دينية</div>',
            _lang("TÜRKÇE",
                  f'<div class="lang-title">{_e(b["baslik_tr"])}</div>'
                  f'<div class="lang-text tr">{_e(b["metin_tr"])}</div>'),
            _lang("ENGLISH",
                  f'<div class="lang-title en">{_e(b["baslik_en"])}</div>'
                  f'<div class="lang-text en">{_e(b["metin_en"])}</div>'),
            '<div class="chip">Diyanet İslam İlmihali</div>',
        ])

    raise ValueError(f"Bilinmeyen slot: {slot}")


def html_uret(slot: str, kayit: dict) -> str:
    # Büyük harfe çevirme CSS'te (lang="tr") yapılır; Python upper() Türkçe i/ı'yı bozar.
    baslik_tr = _e(ix.BASLIK[slot])
    baslik_en = _e(SLOT_BASLIK_EN[slot])
    govde = icerik_html(slot, kayit)
    return f"""<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<title>Bilgi Küresi — {baslik_tr}</title>
{FONTS_LINK}
<style>{CSS}</style>
</head>
<body>
  <div class="card">
    <div class="pattern"></div>
    <div class="glow"></div>
    <div class="frame"></div>
    <div class="inner">
      <header>
        <div class="kicker">Bilgi Küresi</div>
        <h1 class="slot-tr">{baslik_tr}</h1>
        <div class="slot-en">{baslik_en}</div>
        <div class="ornament"><span class="line"></span><span class="star">✦</span><span class="line r"></span></div>
      </header>
      <main class="content">{govde}</main>
      <footer>
        <span class="marka">Bilgi Küresi</span>
        <span>Türkçe · English · العربية</span>
      </footer>
    </div>
  </div>
  {JS_FIT}
</body>
</html>
"""


def gunun_kayitlari(gun: date) -> dict[str, dict]:
    """Günün 6 slotu için ham içerik kayıtlarını döndürür."""
    indeks = ix.gun_indeksi(gun)
    sonuc = {}
    for slot in ix.SLOT_ADLARI:
        liste = ix.veri(slot)
        sonuc[slot] = liste[indeks % len(liste)]
    return sonuc


def kart_png_uret(slot: str, kayit: dict, cikti_yolu: str | Path) -> str:
    """Playwright + Chromium ile kartı 1080×1350 PNG olarak kaydeder."""
    from playwright.sync_api import sync_playwright

    cikti_yolu = Path(cikti_yolu)
    cikti_yolu.parent.mkdir(parents=True, exist_ok=True)
    sayfa_html = html_uret(slot, kayit)
    with sync_playwright() as p:
        tarayici = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
        sayfa = tarayici.new_page(viewport={"width": 1080, "height": 1350}, device_scale_factor=1)
        sayfa.set_content(sayfa_html, wait_until="networkidle", timeout=60000)
        sayfa.wait_for_selector("body[data-hazir='1']", timeout=15000)
        sayfa.locator(".card").screenshot(path=str(cikti_yolu), type="png")
        tarayici.close()
    return str(cikti_yolu)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="İslami X görsel kart üretici")
    p.add_argument("--tarih", help="Gün (YYYY-MM-DD)", default=None)
    p.add_argument("--slot", choices=ix.SLOT_ADLARI, help="Tek slot")
    p.add_argument("--hepsi", action="store_true", help="6 slotun tamamı")
    p.add_argument("--html", help="HTML çıktı dosyası (tek slot için)")
    p.add_argument("--html-klasor", help="HTML çıktı klasörü (hepsi için)")
    p.add_argument("--png-klasor", help="PNG çıktı klasörü (Playwright gerekir)")
    args = p.parse_args(argv)

    gun = date.fromisoformat(args.tarih) if args.tarih else date.today()
    kayitlar = gunun_kayitlari(gun)
    slotlar = ix.SLOT_ADLARI if (args.hepsi or not args.slot) else [args.slot]

    if args.html and len(slotlar) == 1:
        Path(args.html).write_text(html_uret(slotlar[0], kayitlar[slotlar[0]]), encoding="utf-8")
        print("yazıldı:", args.html)
    for slot in slotlar:
        if args.html_klasor:
            klasor = Path(args.html_klasor)
            klasor.mkdir(parents=True, exist_ok=True)
            (klasor / f"{gun.isoformat()}_{slot}.html").write_text(html_uret(slot, kayitlar[slot]), encoding="utf-8")
        if args.png_klasor:
            klasor = Path(args.png_klasor)
            klasor.mkdir(parents=True, exist_ok=True)
            cikti = kart_png_uret(slot, kayitlar[slot], klasor / f"{gun.isoformat()}_{slot}.png")
            print("PNG:", cikti)
    if not (args.html or args.html_klasor or args.png_klasor):
        # argümansız: önizleme için ilk slotun HTML'ini ekrana yaz
        print(html_uret(slotlar[0], kayitlar[slotlar[0]]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
