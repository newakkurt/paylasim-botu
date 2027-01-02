#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""İslami Bilgi X yayıncısı — Buffer API üzerinden günde 6 gönderi.

Her gün (Europe/Istanbul):
  07:00  Günün Ayeti      (Türkçe → İngilizce → Arapça thread)
  10:00  Günün Hadisi     (Türkçe → İngilizce → Arapça thread)
  13:00  Günün Duası      (Türkçe → İngilizce → Arapça thread)
  16:00  Günün Suresi     (Türkçe → İngilizce → Arapça thread)
  19:00  Siyerden Yaprak  (Türkçe → İngilizce thread)
  22:00  Günün Dini Bilgisi (Türkçe → İngilizce thread)

Çalışma biçimi:
  - Varsayılan (argümansız) = KURU ÇALIŞMA: hiçbir şey göndermez, sıradaki günün
    gönderilerini ekrana yazar.
  - --canli : sıradaki uygun günün 6 gönderisini Buffer'a ileri tarihli planlar.
  - --tarih YYYY-MM-DD : belirtilen günü önizler / (--canli ile) planlar.
  - --simdi --slot ayet|hadis|dua|sure|siyer|bilgi : seçilen gönderiyi hemen paylaşır
    (Buffer shareNow; elle test için, durum dosyasına yazılmaz).

Zamanlama notu: GitHub Actions zamanlanmış işleri saatlerce gecikebildiği için
gönderiler tek tek tetiklenmez; bir gün önceden Buffer'a customScheduled olarak
planlanır. Buffer kotası (ücretsiz planda kanal başına 10 bekleyen gönderi) gözetilir.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

KOK = Path(__file__).resolve().parent
ICERIK = KOK / "islami_icerik"
DURUM_DOSYASI = os.getenv("ISLAMI_X_STATE") or str(KOK / "islami_x_state.json")

TZ = ZoneInfo("Europe/Istanbul")
BASLANGIC = date(2027, 1, 3)  # içerik döngüsünün ilk günü

BUFFER_URL = "https://api.buffer.com"
X_SINIR = 278  # 280 karakterlik X sınırına küçük bir güvenlik payı

# (slot, saat, Türkçe başlık)
SLOTLAR = [
    ("ayet", "07:00", "Günün Ayeti"),
    ("hadis", "10:00", "Günün Hadisi"),
    ("dua", "13:00", "Günün Duası"),
    ("sure", "16:00", "Günün Suresi"),
    ("siyer", "19:00", "Siyerden Bir Yaprak"),
    ("bilgi", "22:00", "Günün Dini Bilgisi"),
]
SAAT = {s: t for s, t, _ in SLOTLAR}
BASLIK = {s: b for s, _, b in SLOTLAR}
SLOT_ADLARI = [s for s, _, _ in SLOTLAR]

DOSYALAR = {
    "ayet": "ayetler.json",
    "hadis": "hadisler.json",
    "dua": "dualar.json",
    "sure": "sureler.json",
    "siyer": "siyer.json",
    "bilgi": "dini_bilgiler.json",
}

_ONBELLEK: dict[str, list] = {}


# ---------------------------------------------------------------------------
# Yardımcılar
# ---------------------------------------------------------------------------
def veri(slot: str) -> list:
    if slot not in _ONBELLEK:
        yol = ICERIK / DOSYALAR[slot]
        _ONBELLEK[slot] = json.loads(yol.read_text(encoding="utf-8"))
    return _ONBELLEK[slot]


def x_uzunluk(metin: str) -> int:
    """X'in ağırlıklı karakter sayımına yakın tahmin (emoji = 2, diğerleri = 1)."""
    uzunluk = len(metin)
    for ch in metin:
        if ord(ch) >= 0x1F000:
            uzunluk += 1
    return uzunluk


def x_sigiyor(metin: str, sinir: int = X_SINIR) -> bool:
    return x_uzunluk(metin) <= sinir


def _birlestir(parcalar: list[str], ayrac: str = "\n\n") -> str:
    return ayrac.join(p for p in parcalar if p)


def _not_ekle(temel: str, notlar: list[tuple[str, str]]) -> str:
    """(etiket, metin) adaylarını sırayla dener; sığan ilkini ekler."""
    for etiket, metin in notlar:
        if not metin:
            continue
        satir = f"{etiket} {metin}" if etiket else metin
        aday = temel + "\n\n" + satir
        if x_sigiyor(aday):
            return aday
    return temel


# ---------------------------------------------------------------------------
# Gönderi metinlerini oluşturma (saf fonksiyonlar — testlerde doğrudan kullanılır)
# ---------------------------------------------------------------------------
def ayet_tweetleri(a: dict) -> list[str]:
    ar = f"﴿{a['ar']}﴾\n\n— {a['sure_ar']} {a['sure_no']}:{a['ayet_no']}"

    tr_temel = _birlestir([
        "📖 GÜNÜN AYETİ",
        a["tr"],
        f"— {a['sure_tr']} Suresi, {a['ayet_no']}. ayet",
    ])
    tr = _not_ekle(tr_temel, [("💡", a.get("tr_not", ""))])
    if x_sigiyor(tr + "\n\n#GününAyeti #Kurân"):
        tr += "\n\n#GününAyeti #Kurân"
    else:
        tr += "\n\n#GününAyeti"

    en_temel = _birlestir([
        "📖 VERSE OF THE DAY",
        a["en"],
        f"— {a['sure_en']} {a['sure_no']}:{a['ayet_no']}",
    ])
    en = _not_ekle(en_temel, [("💡", a.get("en_not", ""))])
    if x_sigiyor(en + "\n\n#VerseOfTheDay #Quran"):
        en += "\n\n#VerseOfTheDay #Quran"
    else:
        en += "\n\n#VerseOfTheDay"

    return [tr, en, ar]


def _tirnak_kapat(metin: str) -> str:
    """Açılan « kapanmamışsa kapat (kaynak metinlerdeki eksik kapanış tırnakları için)."""
    metin = (metin or "").strip()
    if metin.count("«") > metin.count("»"):
        metin += "»"
    return metin


def _hadis_benzeri_tweetler(ust_baslik_tr: str, ust_baslik_en: str, ust_baslik_ar: str,
                            kayit: dict, hashtag_tr: str, hashtag_en: str, hashtag_ar: str) -> list[str]:
    ar_metin = kayit["ar"] if kayit["ar"].startswith("«") else f"«{_tirnak_kapat(kayit['ar'])}»"
    tr_metin = _tirnak_kapat(kayit["tr"])
    en_metin = _tirnak_kapat(kayit["en"])

    ar = _birlestir([
        ust_baslik_ar,
        ar_metin,
        f"— {kayit.get('kaynak_ar', '')} ({kayit.get('derece_ar', '')})",
    ])
    if not x_sigiyor(ar):
        ar = _birlestir([ust_baslik_ar, ar_metin, f"— {kayit.get('kaynak_ar', '')}"])

    tr = _birlestir([
        ust_baslik_tr,
        tr_metin,
        f"— {kayit.get('kaynak_tr', '')} ({kayit.get('derece_tr', '')})",
    ])
    if not x_sigiyor(tr + "\n\n" + hashtag_tr):
        tr = _birlestir([ust_baslik_tr, tr_metin, f"— {kayit.get('kaynak_tr', '')}"])
    if x_sigiyor(tr + "\n\n" + hashtag_tr):
        tr += "\n\n" + hashtag_tr

    en = _birlestir([
        ust_baslik_en,
        en_metin,
        f"— {kayit.get('kaynak_en', '')} ({kayit.get('derece_en', '')})",
    ])
    if not x_sigiyor(en + "\n\n" + hashtag_en):
        en = _birlestir([ust_baslik_en, en_metin, f"— {kayit.get('kaynak_en', '')}"])
    if x_sigiyor(en + "\n\n" + hashtag_en):
        en += "\n\n" + hashtag_en

    return [tr, en, ar]


def hadis_tweetleri(h: dict) -> list[str]:
    return _hadis_benzeri_tweetler(
        "📜 GÜNÜN HADİSİ", "📜 HADITH OF THE DAY", "📜 حَدِيثُ الْيَوْمِ",
        h, "#GününHadisi #Hadis", "#HadithOfTheDay #Hadith", "#حديث_اليوم",
    )


def dua_tweetleri(d: dict) -> list[str]:
    if d.get("tur") == "kuran":
        ar = f"﴿{d['ar']}﴾\n\n— {d['sure_ar']} {d['sure_no']}:{d['ayet_no']}"

        tr_temel = _birlestir([
            "🤲 GÜNÜN DUASI",
            d["tr"],
            f"— {d['sure_tr']} Suresi, {d['ayet_no']}. ayet",
        ])
        tr = tr_temel + "\n\n#GününDuası #Dua" if x_sigiyor(tr_temel + "\n\n#GününDuası #Dua") else tr_temel

        en_temel = _birlestir([
            "🤲 DUA OF THE DAY",
            d["en"],
            f"— {d['sure_en']} {d['sure_no']}:{d['ayet_no']}",
        ])
        en = en_temel + "\n\n#DuaOfTheDay #Dua" if x_sigiyor(en_temel + "\n\n#DuaOfTheDay #Dua") else en_temel
        return [tr, en, ar]

    return _hadis_benzeri_tweetler(
        "🤲 GÜNÜN DUASI", "🤲 DUA OF THE DAY", "🤲 دُعَاءُ الْيَوْمِ",
        d, "#GününDuası #Dua", "#DuaOfTheDay #Dua", "#دعاء_اليوم",
    )


def sure_tweetleri(s: dict) -> list[str]:
    inis_ar = "مكية" if s.get("inis_tr") == "Mekke" else "مدنية"
    ar = _birlestir([
        "🕌 سُورَةُ الْيَوْمِ",
        s["ad_ar"],
        f"عدد الآيات: {s['ayet']} · {inis_ar}",
    ])

    tr_temel = _birlestir([
        "🕌 GÜNÜN SURESİ",
        f"{s['ad_tr']} Suresi — {s['anlam_tr']}",
        f"{s['inis_tr']} dönemi · {s['ayet']} ayet",
    ])
    tr = tr_temel + "\n\n" + s["tema_tr"]
    if x_sigiyor(tr + "\n\n#GününSuresi #Kurân"):
        tr += "\n\n#GününSuresi #Kurân"
    else:
        tr = tr_temel + "\n\n#GününSuresi"

    en_temel = _birlestir([
        "🕌 SURAH OF THE DAY",
        f"{s['ad_en']} — {s['anlam_en']}",
        f"{s['inis_en']} · {s['ayet']} verses",
    ])
    en = en_temel + "\n\n" + s["tema_en"]
    if x_sigiyor(en + "\n\n#SurahOfTheDay #Quran"):
        en += "\n\n#SurahOfTheDay #Quran"
    else:
        en = en_temel + "\n\n#SurahOfTheDay"

    return [tr, en, ar]


def siyer_tweetleri(s: dict) -> list[str]:
    tr_temel = _birlestir([
        "🕌 SİYERDEN BİR YAPRAK",
        f"{s['baslik_tr']} · {s['tarih']}",
        s["metin_tr"],
    ])
    tr = tr_temel + "\n\n#Siyer #Peygamberimiz" if x_sigiyor(tr_temel + "\n\n#Siyer #Peygamberimiz") else tr_temel

    en_temel = _birlestir([
        "🕌 FROM THE SEERAH",
        f"{s['baslik_en']} · {s['tarih']}",
        s["metin_en"],
    ])
    en = en_temel + "\n\n#Seerah #ProphetMuhammad" if x_sigiyor(en_temel + "\n\n#Seerah #ProphetMuhammad") else en_temel
    return [tr, en]


def bilgi_tweetleri(b: dict) -> list[str]:
    tr_temel = _birlestir([
        "💡 GÜNÜN DİNİ BİLGİSİ",
        b["baslik_tr"] + "\n" + b["metin_tr"],
    ])
    tr = tr_temel + "\n\n📚 Diyanet İslam İlmihali\n#DiniBilgi #İslam"
    if not x_sigiyor(tr):
        tr = tr_temel + "\n\n#DiniBilgi #İslam"

    en_temel = _birlestir([
        "💡 ISLAMIC KNOWLEDGE OF THE DAY",
        b["baslik_en"] + "\n" + b["metin_en"],
    ])
    en = en_temel + "\n\n📚 Diyanet Islamic Catechism\n#IslamicKnowledge #Islam"
    if not x_sigiyor(en):
        en = en_temel + "\n\n#IslamicKnowledge #Islam"
    return [tr, en]


TWEETLEYICILER = {
    "ayet": ayet_tweetleri,
    "hadis": hadis_tweetleri,
    "dua": dua_tweetleri,
    "sure": sure_tweetleri,
    "siyer": siyer_tweetleri,
    "bilgi": bilgi_tweetleri,
}


# ---------------------------------------------------------------------------
# Görsel kartlı gönderilerin tweet metinleri (caption) + evrensel etiketler
# ---------------------------------------------------------------------------
# Her gönderide en az 5 evrensel (İngilizce) hashtag bulunur.
ETIKETLER = {
    "ayet": ["#Quran", "#VerseOfTheDay", "#DailyQuran", "#Islam", "#Ayat"],
    "hadis": ["#Hadith", "#HadithOfTheDay", "#Sunnah", "#Islam", "#ProphetMuhammad"],
    "dua": ["#Dua", "#DuaOfTheDay", "#Supplication", "#Islam", "#Muslim"],
    "sure": ["#Quran", "#SurahOfTheDay", "#Surah", "#Islam", "#DailyQuran"],
    "siyer": ["#Seerah", "#ProphetMuhammad", "#Islam", "#IslamicHistory", "#Sunnah"],
    "bilgi": ["#Islam", "#IslamicKnowledge", "#Muslim", "#DailyReminder", "#LearnIslam"],
}
ETIKET_METNI = {k: " ".join(v) for k, v in ETIKETLER.items()}


def _ilk_sigan(adaylar: list[str]) -> str:
    for aday in adaylar:
        if x_sigiyor(aday, X_SINIR):
            return aday
    return adaylar[-1]


def ayet_caption(a: dict) -> str:
    etiket = ETIKET_METNI["ayet"]
    ref = f"— {a['sure_tr']} {a['ayet_no']}. ayet"
    return _ilk_sigan([
        f"📖 GÜNÜN AYETİ\n\n﴿{a['ar']}﴾\n{a['tr']}\n🇬🇧 {a['en']}\n{ref}\n{etiket}",
        f"📖 GÜNÜN AYETİ\n\n{a['tr']}\n🇬🇧 {a['en']}\n{ref}\n{etiket}",
        f"📖 GÜNÜN AYETİ\n\n{a['tr']}\n\n{ref}\n{etiket}",
    ])


def _kaynak_kisa(kaynak: str) -> str:
    """Uzun tahriç metnini kısa kaynak adına indirger (ör. 'Tirmizî ve Ahmed rivayet etmiştir' → 'Tirmizî')."""
    k = (kaynak or "").strip()
    k = k.split(" rivayet")[0]
    k = k.split(",")[0]
    k = k.split(" ve ")[0]
    return k.strip(" .;-")


def _soz_caption(slot: str, k: dict) -> str:
    etiket = ETIKET_METNI[slot]
    baslik = "📜 GÜNÜN HADİSİ" if slot == "hadis" else "🤲 GÜNÜN DUASI"
    if slot == "dua" and k.get("tur") == "kuran":
        ref = f"— {k['sure_tr']} {k['ayet_no']}. ayet"
        return _ilk_sigan([
            f"{baslik}\n\n﴿{k['ar']}﴾\n{k['tr']}\n🇬🇧 {k['en']}\n{ref}\n{etiket}",
            f"{baslik}\n\n{k['tr']}\n🇬🇧 {k['en']}\n{ref}\n{etiket}",
            f"{baslik}\n\n{k['tr']}\n\n{ref}\n{etiket}",
        ])
    ar, tr, en = _tirnak_kapat(k["ar"]), _tirnak_kapat(k["tr"]), _tirnak_kapat(k["en"])
    kaynak = _kaynak_kisa(k.get("kaynak_tr", ""))
    return _ilk_sigan([
        f"{baslik}\n\n«{ar}»\n{tr}\n🇬🇧 {en}\n— {kaynak}\n{etiket}",
        f"{baslik}\n\n{tr}\n🇬🇧 {en}\n— {kaynak}\n{etiket}",
        f"{baslik}\n\n{tr}\n\n— {kaynak}\n{etiket}",
    ])


def hadis_caption(h: dict) -> str:
    return _soz_caption("hadis", h)


def dua_caption(d: dict) -> str:
    return _soz_caption("dua", d)


def sure_caption(s: dict) -> str:
    etiket = ETIKET_METNI["sure"]
    tr_satir = f"{s['ad_tr']} — {s['anlam_tr']} · {s['inis_tr']} · {s['ayet']} ayet · {s['tema_tr']}"
    en_satir = f"{s['ad_en']} — {s['anlam_en']} · {s['ayet']} verses · {s['tema_en']}"
    return _ilk_sigan([
        f"🕌 GÜNÜN SURESİ\n\n{s['ad_ar']}\n{tr_satir}\n🇬🇧 {en_satir}\n{etiket}",
        f"🕌 GÜNÜN SURESİ\n\n{s['ad_ar']}\n{s['ad_tr']} — {s['anlam_tr']} · {s['tema_tr']}\n"
        f"🇬🇧 {s['ad_en']} — {s['anlam_en']} · {s['tema_en']}\n{etiket}",
        f"🕌 GÜNÜN SURESİ\n\n{s['ad_tr']} — {s['anlam_tr']} · {s['tema_tr']}\n"
        f"🇬🇧 {s['ad_en']} — {s['anlam_en']} · {s['tema_en']}\n{etiket}",
        f"🕌 GÜNÜN SURESİ\n\n{s['ad_tr']} — {s['anlam_tr']}\n{s['tema_tr']}\n{etiket}",
        f"🕌 GÜNÜN SURESİ\n\n{s['ad_tr']} — {s['anlam_tr']}\n{etiket}",
    ])


def siyer_caption(s: dict) -> str:
    etiket = ETIKET_METNI["siyer"]
    return _ilk_sigan([
        f"🕌 SİYERDEN BİR YAPRAK\n\n{s['baslik_tr']} · {s['tarih']}\n{s['metin_tr']}\n"
        f"🇬🇧 {s['baslik_en']}\n{s['metin_en']}\n{etiket}",
        f"🕌 SİYERDEN BİR YAPRAK\n\n{s['baslik_tr']} · {s['tarih']}\n{s['metin_tr']}\n"
        f"🇬🇧 {s['metin_en']}\n{etiket}",
        f"🕌 SİYERDEN BİR YAPRAK\n\n{s['baslik_tr']} · {s['tarih']}\n{s['metin_tr']}\n{etiket}",
    ])


def bilgi_caption(b: dict) -> str:
    etiket = ETIKET_METNI["bilgi"]
    return _ilk_sigan([
        f"💡 GÜNÜN DİNİ BİLGİSİ\n\n{b['baslik_tr']}\n{b['metin_tr']}\n"
        f"🇬🇧 {b['baslik_en']}\n{b['metin_en']}\n{etiket}",
        f"💡 GÜNÜN DİNİ BİLGİSİ\n\n{b['baslik_tr']}\n{b['metin_tr']}\n🇬🇧 {b['metin_en']}\n{etiket}",
        f"💡 GÜNÜN DİNİ BİLGİSİ\n\n{b['baslik_tr']}\n{b['metin_tr']}\n{etiket}",
    ])


CAPTIONLAYICILAR = {
    "ayet": ayet_caption,
    "hadis": hadis_caption,
    "dua": dua_caption,
    "sure": sure_caption,
    "siyer": siyer_caption,
    "bilgi": bilgi_caption,
}


def caption_dogrula(caption: str) -> list[str]:
    """Gönderi metnini doğrular: boş olamaz, 280 karakteri aşamaz, en az 5 hashtag içerir."""
    hatalar = []
    if not caption or not caption.strip():
        hatalar.append("boş metin")
    if x_uzunluk(caption) > 280 or len(caption) > 280:
        hatalar.append(f"{x_uzunluk(caption)} ağırlıklı / {len(caption)} ham karakter > 280")
    etiket_sayisi = sum(1 for parca in caption.split() if parca.startswith("#"))
    if etiket_sayisi < 5:
        hatalar.append(f"hashtag sayısı {etiket_sayisi} < 5")
    return hatalar


# ---------------------------------------------------------------------------
# Günlük içerik seçimi
# ---------------------------------------------------------------------------
def gun_indeksi(gun: date) -> int:
    return max(0, (gun - BASLANGIC).days)


def o_gunun_gonderileri(gun: date) -> list[dict]:
    """Belirtilen günün 6 gönderisini (slot, başlık, saat, tweet listesi) döndürür."""
    indeks = gun_indeksi(gun)
    sonuc = []
    for slot, saat, baslik in SLOTLAR:
        liste = veri(slot)
        kayit = liste[indeks % len(liste)]
        tweets = TWEETLEYICILER[slot](kayit)
        sonuc.append({
            "slot": slot,
            "saat": saat,
            "baslik": baslik,
            "tweets": tweets,
        })
    return sonuc


def gonderileri_dogrula(gonderiler: list[dict]) -> list[str]:
    """Her tweet'in X sınırına sığdığını doğrular; hata listesi döndürür."""
    hatalar = []
    for g in gonderiler:
        for i, t in enumerate(g["tweets"], 1):
            if not t or not t.strip():
                hatalar.append(f"{g['slot']}#{i}: boş tweet")
            elif x_uzunluk(t) > 280 or len(t) > 280:
                hatalar.append(f"{g['slot']}#{i}: {x_uzunluk(t)} ağırlıklı / {len(t)} ham karakter > 280")
    return hatalar


# ---------------------------------------------------------------------------
# Buffer API
# ---------------------------------------------------------------------------
def buffer_gql(query: str) -> dict:
    api_key = os.getenv("BUFFER_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("BUFFER_API_KEY eksik.")
    istek = urllib.request.Request(
        BUFFER_URL,
        data=json.dumps({"query": query}).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
            "User-Agent": "IslamiBilgiBot/1.0 (+https://github.com/newakkurt/paylasim-botu)",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(istek, timeout=40) as yanit:
            veri_json = json.loads(yanit.read().decode("utf-8"))
    except urllib.error.HTTPError as hata:
        govde = hata.read().decode("utf-8", errors="replace")[:400]
        raise RuntimeError(f"Buffer HTTP {hata.code}: {govde}") from hata
    except urllib.error.URLError as hata:
        raise RuntimeError(f"Buffer bağlantı hatası: {hata}") from hata
    if veri_json.get("errors"):
        raise RuntimeError(f"Buffer GraphQL hatası: {str(veri_json['errors'])[:400]}")
    return veri_json.get("data", {})


def get_org_id() -> str:
    orgs = buffer_gql("query { account { organizations { id name } } }")["account"]["organizations"]
    if not orgs:
        raise RuntimeError("Buffer organizasyonu bulunamadı.")
    return orgs[0]["id"]


def buffer_asset_yukle(dosya_yolu: str, filename: str | None = None) -> str:
    """Görseli Buffer'a yükler (tus tek istek) ve asset id döndürür (assets:write kapsamı gerekir)."""
    import base64

    api_key = os.getenv("BUFFER_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("BUFFER_API_KEY eksik.")
    with open(dosya_yolu, "rb") as f:
        veri_baytlari = f.read()
    ad = filename or os.path.basename(dosya_yolu)
    meta = "filename %s,organizationId %s" % (
        base64.b64encode(ad.encode("utf-8")).decode("ascii"),
        base64.b64encode(get_org_id().encode("ascii")).decode("ascii"),
    )
    istek = urllib.request.Request(
        "https://uploads.buffer.com/uploads",
        data=veri_baytlari,
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Tus-Resumable": "1.0.0",
            "Content-Type": "application/offset+octet-stream",
            "Upload-Length": str(len(veri_baytlari)),
            "Upload-Metadata": meta,
            "User-Agent": "IslamiBilgiBot/1.0 (+https://github.com/newakkurt/paylasim-botu)",
        },
    )
    try:
        with urllib.request.urlopen(istek, timeout=90) as yanit:
            govde = json.loads(yanit.read().decode("utf-8"))
    except urllib.error.HTTPError as hata:
        detay = hata.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"Buffer yükleme HTTP {hata.code}: {detay}") from hata
    except urllib.error.URLError as hata:
        raise RuntimeError(f"Buffer yükleme bağlantı hatası: {hata}") from hata
    asset_id = govde.get("id")
    if not asset_id:
        raise RuntimeError(f"Buffer yükleme yanıtı beklenmedik: {str(govde)[:300]}")
    print(f"  Buffer asset: {asset_id} | durum: {govde.get('status')} | {govde.get('mimeType', '')}", flush=True)
    return asset_id


def get_x_channel_id() -> str:
    channel = os.getenv("BUFFER_CHANNEL_ID", "").strip()
    if channel:
        return channel
    orgs = buffer_gql("query { account { organizations { id name } } }")["account"]["organizations"]
    bulunan = []
    for org in orgs:
        sorgu = "query { channels(input: {organizationId: %s}) { id name service } }" % json.dumps(org["id"])
        for ch in buffer_gql(sorgu)["channels"]:
            if str(ch.get("service", "")).lower() in ("twitter", "x"):
                bulunan.append(ch)
    if len(bulunan) != 1:
        raise RuntimeError(
            "Buffer hesabında tek bir X kanalı bulunamadı; BUFFER_CHANNEL_ID ayarlayın. Bulunan: "
            + ", ".join(f"{c.get('name', '?')} ({c.get('id')})" for c in bulunan)
        )
    return bulunan[0]["id"]


def post_mutation(channel_id: str, tweets: list[str], *, due_at: str | None = None,
                  share_now: bool = False, asset_id: str | None = None) -> str:
    """Buffer createPost GraphQL mutasyonunu üretir (saf fonksiyon — test edilebilir)."""
    if not tweets:
        raise ValueError("tweets boş olamaz")
    q = [
        "mutation {",
        "  createPost(input: {",
        f"    text: {json.dumps(tweets[0], ensure_ascii=False)}",
        f"    channelId: {json.dumps(channel_id)}",
        "    schedulingType: automatic",
    ]
    if share_now:
        q.append("    mode: shareNow")
    else:
        if not due_at:
            raise ValueError("due_at gerekli")
        q.append("    mode: customScheduled")
        q.append(f"    dueAt: {json.dumps(due_at)}")
    if len(tweets) > 1:
        parcalar = " ".join("{ text: %s }" % json.dumps(t, ensure_ascii=False) for t in tweets)
        q.append(f"    metadata: {{ twitter: {{ thread: [ {parcalar} ] }} }}")
    if asset_id:
        q.append(f"    assets: [{{ image: {{ id: {json.dumps(asset_id)} }} }}]")
    q += [
        "  }) {",
        "    ... on PostActionSuccess { post { id } }",
        "    ... on MutationError { message }",
        "  }",
        "}",
    ]
    return "\n".join(q)


def buffer_gonderi_olustur(channel_id: str, tweets: list[str], *, due_at: str | None = None,
                           share_now: bool = False, asset_id: str | None = None) -> str:
    sonuc = buffer_gql(post_mutation(channel_id, tweets, due_at=due_at, share_now=share_now,
                                     asset_id=asset_id))["createPost"]
    if sonuc.get("post"):
        return sonuc["post"]["id"]
    raise RuntimeError("Buffer gönderiyi reddetti: " + str(sonuc.get("message", sonuc))[:300])


# ---------------------------------------------------------------------------
# Zamanlama / durum
# ---------------------------------------------------------------------------
def slot_zamani(gun: date, slot: str) -> datetime:
    saat, dakika = (int(x) for x in SAAT[slot].split(":"))
    return datetime.combine(gun, time(saat, dakika), tzinfo=TZ)


def durum_yukle(yol: str = DURUM_DOSYASI) -> dict:
    try:
        with open(yol, encoding="utf-8") as f:
            veri_json = json.load(f)
        if isinstance(veri_json, dict) and isinstance(veri_json.get("planlar"), dict):
            return veri_json
    except (OSError, ValueError):
        pass
    return {"planlar": {}}


def durum_kaydet(durum: dict, yol: str = DURUM_DOSYASI) -> None:
    with open(yol, "w", encoding="utf-8") as f:
        json.dump(durum, f, ensure_ascii=False, indent=1)
        f.write("\n")


def _slot_tamam(kayit: dict, slot: str) -> bool:
    return slot in kayit


def ilk_eksik_gun(durum: dict, simdi: datetime, en_fazla_gun: int = 60) -> date | None:
    """Planlanmamış ilk günü döndürür; vakti geçmiş slotları 'atlandi' işaretler."""
    planlar = durum.setdefault("planlar", {})
    gun = BASLANGIC
    for _ in range(en_fazla_gun):
        kayit = planlar.setdefault(gun.isoformat(), {})
        for s in SLOT_ADLARI:
            if not _slot_tamam(kayit, s) and slot_zamani(gun, s) <= simdi + timedelta(minutes=5):
                kayit[s] = {"atlandi": True}
        eksik = [s for s in SLOT_ADLARI if not _slot_tamam(kayit, s)]
        if not eksik:
            gun += timedelta(days=1)
            continue
        return gun
    return None


def planlanacak_gun(durum: dict, simdi: datetime) -> date | None:
    """Buffer'a planlanacak gün: en erken eksik gün, ilk slotu 20 saatten yakınsa."""
    gun = ilk_eksik_gun(durum, simdi)
    if gun is None:
        return None
    kayit = durum["planlar"][gun.isoformat()]
    gelecek = [s for s in SLOT_ADLARI if not _slot_tamam(kayit, s) and slot_zamani(gun, s) > simdi + timedelta(minutes=5)]
    if not gelecek:
        return None
    if min(slot_zamani(gun, s) for s in gelecek) - simdi > timedelta(hours=20):
        return None  # sıradaki gün için henüz erken; gereksiz yere iki gün birden kuyruğa eklenmez
    return gun


def due_at_utc(gun: date, slot: str) -> str:
    return slot_zamani(gun, slot).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


# ---------------------------------------------------------------------------
# Komut satırı
# ---------------------------------------------------------------------------
def _tarih_coz(metin: str) -> date:
    try:
        return date.fromisoformat(metin.strip())
    except ValueError as hata:
        raise SystemExit(f"Geçersiz tarih (YYYY-MM-DD bekleniyor): {metin}") from hata


def kart_gonderileri(gun: date) -> list[dict]:
    """Görsel kartlı günlük gönderiler: her slot için tweet metni + ham içerik kaydı."""
    indeks = gun_indeksi(gun)
    sonuc = []
    for slot, saat, baslik in SLOTLAR:
        liste = veri(slot)
        kayit = liste[indeks % len(liste)]
        caption = CAPTIONLAYICILAR[slot](kayit)
        sonuc.append({"slot": slot, "saat": saat, "baslik": baslik, "caption": caption, "kayit": kayit})
    return sonuc


def _kart_png(slot: str, kayit: dict, hedef: Path) -> str:
    import islami_kart
    return islami_kart.kart_png_uret(slot, kayit, hedef)


def onizleme_yaz(gun: date) -> None:
    print(f"=== {gun.isoformat()} ({gun.strftime('%A')}) — İslami X gönderileri (görsel kart + tweet) ===")
    for g in kart_gonderileri(gun):
        print(f"\n── {g['saat']} TR · {g['baslik']} · 1 tweet + görsel kart (1080×1350, Arapça+Türkçe+İngilizce) ──")
        print(f"[metin] ({x_uzunluk(g['caption'])}/280)")
        print(g["caption"])
        print()


def canli_calistir(durum: dict, simdi: datetime, hedef: date | None = None) -> int:
    import tempfile

    gun = hedef or planlanacak_gun(durum, simdi)
    if gun is None:
        print("Buffer'a planlanacak uygun gün yok (hepsi planlanmış ya da sıradaki gün için henüz erken).")
        return 0
    kayit = durum["planlar"].setdefault(gun.isoformat(), {})
    gonderiler = kart_gonderileri(gun)
    hatalar = []
    for g in gonderiler:
        hatalar += [f"{g['slot']}: {h}" for h in caption_dogrula(g["caption"])]
    if hatalar:
        raise RuntimeError("Gönderi metni geçersiz: " + "; ".join(hatalar))
    kanal = get_x_channel_id()
    print(f"Hedef gün: {gun.isoformat()} | kanal: {kanal}")
    with tempfile.TemporaryDirectory() as gecici:
        for g in gonderiler:
            slot = g["slot"]
            if _slot_tamam(kayit, slot):
                print(f"  atlandı (zaten planlı): {slot}")
                continue
            zaman = slot_zamani(gun, slot)
            if zaman <= simdi + timedelta(minutes=2):
                kayit[slot] = {"atlandi": True}
                print(f"  atlandı (vakti geçmiş): {slot} {SAAT[slot]}")
                durum_kaydet(durum)
                continue
            png = _kart_png(slot, g["kayit"], Path(gecici) / f"{gun.isoformat()}_{slot}.png")
            asset_id = buffer_asset_yukle(png, f"{gun.isoformat()}_{slot}.png")
            due = due_at_utc(gun, slot)
            post_id = buffer_gonderi_olustur(kanal, [g["caption"]], due_at=due, asset_id=asset_id)
            kayit[slot] = {"post_id": post_id, "zaman": due, "baslik": g["baslik"],
                           "asset_id": asset_id, "kart": True}
            durum_kaydet(durum)
            print(f"  planlandı: {slot} {SAAT[slot]} TR → {due} (post {post_id}, görsel {asset_id})")
    print("Bitti.")
    return 0


def simdi_paylas(durum: dict, gun: date, slot: str) -> int:
    import tempfile

    g = next(x for x in kart_gonderileri(gun) if x["slot"] == slot)
    sorun = caption_dogrula(g["caption"])
    if sorun:
        raise RuntimeError("Gönderi metni geçersiz: " + "; ".join(sorun))
    kanal = get_x_channel_id()
    with tempfile.TemporaryDirectory() as gecici:
        png = _kart_png(slot, g["kayit"], Path(gecici) / f"{gun.isoformat()}_{slot}.png")
        asset_id = buffer_asset_yukle(png, f"{gun.isoformat()}_{slot}.png")
        post_id = buffer_gonderi_olustur(kanal, [g["caption"]], share_now=True, asset_id=asset_id)
    durum.setdefault("hemen", []).append({"gun": gun.isoformat(), "slot": slot, "post_id": post_id,
                                           "asset_id": asset_id, "kart": True})
    durum_kaydet(durum)
    print(f"Hemen paylaşıldı: {gun.isoformat()} {slot} → post {post_id} (görsel {asset_id})")
    return 0


def incele(deger: str) -> int:
    """Tanılama: Buffer hesabındaki organizasyon/kanalları ve istenen gönderiyi yazdırır."""
    orgs = buffer_gql("query { account { organizations { id name } } }")["account"]["organizations"]
    org_id = None
    for org in orgs:
        print("ORG:", org.get("id"), "|", org.get("name"))
        org_id = org_id or org.get("id")
        chs = buffer_gql("query { channels(input: {organizationId: %s}) { id name service } }" % json.dumps(org["id"]))["channels"]
        for ch in chs:
            print("  CH:", ch.get("id"), "|", ch.get("service"), "|", ch.get("name"))
    for tip in ("Post", "PostMetadata", "TwitterPostMetadata", "PostPublishingError", "TwitterMetadata", "PostsResults"):
        try:
            t = buffer_gql('query { __type(name: "%s") { fields { name } inputFields { name } } }' % tip)["__type"]
            if t:
                alanlar = t.get("fields") or t.get("inputFields") or []
                print(tip, "=>", ", ".join(a["name"] for a in alanlar))
        except Exception as hata:  # noqa: BLE001
            print(tip, "introspection hatası:", hata)
    if deger == "uzun-test":
        try:
            kanal = get_x_channel_id()
            uzun = "🧪 Uzun gönderi testi (otomatik silinecek)\n\n" + ("Bu bir deneme metnidir. " * 30)
            pid = buffer_gonderi_olustur(kanal, [uzun], due_at="2027-12-31T12:00:00.000Z")
            print("UZUN_TEST_KABUL:", pid, "| karakter:", len(uzun))
            print("silindi mi:", post_sil(pid))
        except Exception as hata:  # noqa: BLE001
            print("UZUN_TEST_RED:", type(hata).__name__, str(hata)[:500])
        return 0
    if deger in ("abonelik", "kanal"):
        try:
            ch_id = os.getenv("BUFFER_CHANNEL_ID", "").strip() or "6ab8b322ea19ca0bde002e01"
            sonuc = buffer_gql(
                'query { channel(input: {id: %s}) { id name service metadata { ... on TwitterMetadata { subscriptionType } } } }'
                % json.dumps(ch_id))
            print("KANAL_META:", json.dumps(sonuc, ensure_ascii=False)[:800])
        except Exception as hata:  # noqa: BLE001
            print("kanal meta hatası:", hata)
        return 0
    if deger == "yukle-test":
        import base64
        import tempfile
        ornek = base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
            f.write(ornek)
            yol = f.name
        try:
            asset = buffer_asset_yukle(yol, "deneme.png")
            print("YUKLE_TEST_OK:", asset)
        except Exception as hata:  # noqa: BLE001
            print("YUKLE_TEST_HATA:", type(hata).__name__, str(hata)[:500])
        return 0
    if deger == "limit" and org_id:
        try:
            sonuc = buffer_gql(
                'query { account { organizations { id name limits { channels scheduledPosts scheduledStoriesPerChannel scheduledThreadsPerChannel members } } } }')
            print("LIMIT:", json.dumps(sonuc, ensure_ascii=False))
        except Exception as hata:  # noqa: BLE001
            print("limit sorgusu hatası:", hata)
        return 0
    if deger == "kuyruk" and org_id:
        try:
            sonuc = buffer_gql(
                'query { posts(first: 60, input: {organizationId: %s, filter: {status: [scheduled], channelIds: [%s]}}) '
                '{ edges { node { id text dueAt status createdAt } } } }'
                % (json.dumps(org_id), json.dumps(os.getenv("BUFFER_CHANNEL_ID", "").strip() or "6ab8b322ea19ca0bde002e01")))
            for kenar in sonuc["posts"]["edges"]:
                n = kenar["node"]
                print("KUYRUK:", n["id"], "|", n.get("dueAt"), "|", (n.get("text") or "")[:90].replace("\n", " / "))
        except Exception as hata:  # noqa: BLE001
            print("kuyruk sorgusu hatası:", hata)
        return 0
    if deger and deger != "kanal":
        try:
            sonuc = buffer_gql(
                'query { post(input: {id: %s}) { id text status createdAt sentAt externalLink channelId error { message rawError } metadata { __typename ... on TwitterPostMetadata { thread { text } } } } }'
                % json.dumps(deger))
            print("POST:", json.dumps(sonuc, ensure_ascii=False)[:9000])
        except Exception as hata:  # noqa: BLE001
            print("post sorgusu hatası:", hata)
    return 0


def post_sil(post_id: str) -> bool:
    sonuc = buffer_gql(
        'mutation { deletePost(input: {id: %s}) { ... on DeletePostSuccess { id } ... on MutationError { message } } }'
        % json.dumps(post_id))["deletePost"]
    if sonuc.get("id"):
        return True
    print("  silinemedi:", post_id, "→", sonuc.get("message", sonuc))
    return False


def yeniden_planla(durum: dict, gun: date) -> int:
    """Belirtilen günün Buffer'daki bekleyen gönderilerini siler ve güncel şablonla yeniden planlar."""
    kayit = durum["planlar"].get(gun.isoformat(), {})
    for slot, deger in list(kayit.items()):
        pid = deger.get("post_id") if isinstance(deger, dict) else None
        if not pid:
            continue
        if post_sil(pid):
            kayit.pop(slot, None)
            print(f"  silindi: {slot} {pid}")
    durum_kaydet(durum)
    return canli_calistir(durum, datetime.now(TZ), gun)


def x_tweet_sil(ids: list[str]) -> int:
    """X API v2 (OAuth1 kullanıcı bağlamı) ile verilen tweet'leri siler. Hata durumunda 402/403 mesajını yazdırır."""
    try:
        import tweepy
    except ImportError as hata:
        raise SystemExit("tweepy kurulu değil (pip install tweepy)") from hata
    ck, cs = os.getenv("X_API_KEY", "").strip(), os.getenv("X_API_SECRET", "").strip()
    at, ats = os.getenv("X_ACCESS_TOKEN", "").strip(), os.getenv("X_ACCESS_SECRET", "").strip()
    if not all([ck, cs, at, ats]):
        raise SystemExit("X_API_KEY / X_API_SECRET / X_ACCESS_TOKEN / X_ACCESS_SECRET eksik")
    istemci = tweepy.Client(consumer_key=ck, consumer_secret=cs, access_token=at, access_token_secret=ats)
    for tid in ids:
        tid = tid.strip()
        if not tid:
            continue
        try:
            yanit = istemci.delete_tweet(tid)
            print(f"X_SIL_OK: {tid} | yanit: {getattr(yanit, 'data', yanit)}", flush=True)
        except Exception as hata:  # noqa: BLE001
            durum = getattr(hata, "response", None)
            print(f"X_SIL_HATA: {tid} | {type(hata).__name__}: {str(hata)[:300]} | HTTP: {getattr(durum, 'status_code', '?')}", flush=True)
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="İslami Bilgi X yayıncısı (Buffer)")
    p.add_argument("--canli", action="store_true", help="Buffer'a gerçekten planla (yoksa kuru çalışma)")
    p.add_argument("--tarih", help="Gün (YYYY-MM-DD); boşsa otomatik seçilir")
    p.add_argument("--simdi", action="store_true", help="Seçilen gönderiyi hemen paylaş (shareNow)")
    p.add_argument("--slot", choices=SLOT_ADLARI, help="--simdi ile kullanılacak slot")
    p.add_argument("--incele", metavar="POST_ID|kanal", help="Tanılama: kanalları ve istenen Buffer gönderisini yazdır")
    p.add_argument("--yenile", metavar="YYYY-MM-DD", help="Günün bekleyen Buffer gönderilerini silip yeni şablonla yeniden planla")
    p.add_argument("--x-sil", metavar="TWEET_IDLERI", help="X'teki tweet'leri sil (virgülle ayrılmış ID listesi)")
    args = p.parse_args(argv)

    if args.incele:
        return incele(args.incele)

    if args.x_sil:
        return x_tweet_sil(args.x_sil.split(","))

    simdi = datetime.now(TZ)
    durum = durum_yukle()

    if args.yenile:
        return yeniden_planla(durum, _tarih_coz(args.yenile))

    if args.simdi:
        slot = args.slot or "ayet"
        gun = _tarih_coz(args.tarih) if args.tarih else simdi.date()
        return simdi_paylas(durum, gun, slot)

    if args.canli:
        hedef = _tarih_coz(args.tarih) if args.tarih else None
        return canli_calistir(durum, simdi, hedef)

    if args.tarih:
        gun = _tarih_coz(args.tarih)
    else:
        gun = ilk_eksik_gun(durum, simdi) or simdi.date()
    onizleme_yaz(gun)
    return 0


if __name__ == "__main__":
    sys.exit(main())
