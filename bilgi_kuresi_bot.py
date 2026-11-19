#!/usr/bin/env python3
"""Bilgi Küresi Telegram channel publisher.

One curated post is sent for each scheduled slot. This module is intentionally
separate from the existing social-media and Telegram-control workflows.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Istanbul")
SCHEDULE_TO_SLOT = {
    "0 6 * * *": "genel_kultur",
    "0 9 * * *": "network",
    "0 12 * * *": "yapay_zeka",
    "0 15 * * *": "karakter",
    "0 18 * * *": "iman_ahlak",
}

POSTS = {
    "genel_kultur": [
        ("🌍 BİLGİ KÜRESİ | EVREN", "Venüs'te bir gün, Venüs'ün Güneş etrafındaki bir yılından daha uzundur. Kendi ekseni etrafındaki dönüşü yaklaşık 243 Dünya günü, Güneş çevresindeki turu yaklaşık 225 Dünya günüdür.\n\nEvren, alıştığımız zaman ölçülerini bile şaşırtabiliyor.\n\nKaynak: NASA — https://science.nasa.gov/venus/"),
        ("⚡ BİLGİ KÜRESİ | BİLİM", "Yıldırımın içindeki havanın sıcaklığı yaklaşık 30.000 kelvine ulaşabilir. Bu, Güneş'in görünür yüzey sıcaklığının yaklaşık 5.500 kelvin olmasından çok daha yüksektir.\n\nDoğadaki enerji, bazen en güçlü laboratuvarları bile geride bırakır.\n\nKaynak: NOAA — https://www.noaa.gov/"),
        ("🐙 BİLGİ KÜRESİ | DOĞA", "Ahtapotların üç kalbi vardır: İkisi solungaçlara kan pompalar, üçüncüsü kanı vücudun geri kalanına gönderir.\n\nDoğayı tanıdıkça, canlılığın ne kadar farklı çözümler geliştirdiğini görürüz.\n\nKaynak: Smithsonian Ocean — https://ocean.si.edu/"),
        ("🏜️ BİLGİ KÜRESİ | COĞRAFYA", "Antarktika, dünyanın en büyük çölüdür. Çöl olmak için sıcak olmak gerekmez; temel ölçüt, bölgenin çok az yağış almasıdır.\n\nBazen bir kavramı doğru anlamak, ezberlediğimiz görüntüyü değiştirmeye yeter.\n\nKaynak: British Antarctic Survey — https://www.bas.ac.uk/"),
        ("🌌 BİLGİ KÜRESİ | ASTRONOMİ", "Işık yılı bir zaman değil, mesafe birimidir: Işığın boşlukta bir yılda aldığı yol yaklaşık 9,46 trilyon kilometredir.\n\nGökyüzüne baktığımızda yalnızca uzaklığı değil, geçmişten gelen ışığı da görürüz.\n\nKaynak: NASA — https://science.nasa.gov/"),
        ("🏛️ BİLGİ KÜRESİ | TARİH", "Rosetta Taşı, aynı metnin üç farklı yazı sistemiyle yazılması sayesinde Eski Mısır hiyerogliflerinin çözülmesinde kilit rol oynadı. Taş 1799'da bulundu.\n\nTarihte bazen tek bir belge, koca bir uygarlığın sesini yeniden duyurur.\n\nKaynak: British Museum — https://www.britishmuseum.org/collection"),
        ("🌊 BİLGİ KÜRESİ | YERYÜZÜ", "Dünya yüzeyinin yaklaşık yüzde 71'i okyanuslarla kaplıdır. Okyanuslar iklimi düzenler, su döngüsünü besler ve sayısız canlıya yaşam alanı sağlar.\n\nGezegenimizi anlamak, onu korumakla başlar.\n\nKaynak: NOAA — https://oceanservice.noaa.gov/"),
    ],
    "network": [
        ("🖧 BİLGİ KÜRESİ | NETWORK", "Switch, aynı yerel ağdaki cihazları MAC adreslerine bakarak birbirine ulaştırır. Router ise farklı IP ağları arasında paketleri yönlendirir.\n\nKısa soru: Bir paket şu anda aynı VLAN içinde mi, yoksa varsayılan ağ geçidine mi gitmeli?\n\nTemel kaynak: Cisco Networking Basics — https://www.cisco.com/"),
        ("📡 BİLGİ KÜRESİ | ARP", "IPv4 ağlarında ARP, bilinen bir IP adresinin yerel ağdaki MAC adresini bulmaya yarar. Cihaz önce ARP önbelleğine bakar; kayıt yoksa yerel ağa sorgu gönderir.\n\nPaketin yolunu anlamak için şu soruyu sor: Hedef aynı subnet'te mi?\n\nKaynak: RFC 826 — https://www.rfc-editor.org/rfc/rfc826"),
        ("🌐 BİLGİ KÜRESİ | DNS", "DNS, alan adlarını IP adresleri gibi ağ kayıtlarına çözümleyen dağıtık isim sistemidir. Tarayıcı bir alan adına bağlanmadan önce çoğu durumda DNS çözümlemesi yapar.\n\nSorun giderirken: Önce DNS cevabını, sonra hedef IP'ye erişimi kontrol et.\n\nKaynak: RFC 1034 — https://www.rfc-editor.org/rfc/rfc1034"),
        ("🤝 BİLGİ KÜRESİ | TCP", "TCP bağlantısı klasik olarak üç aşamalı el sıkışmayla kurulur: SYN, SYN-ACK, ACK. Bu adımlar iki ucun bağlantı parametrelerini eşleştirmesine yardımcı olur.\n\nWireshark'ta bu üç paketi bulabilir misin?\n\nKaynak: RFC 9293 — https://www.rfc-editor.org/rfc/rfc9293"),
        ("🏷️ BİLGİ KÜRESİ | VLAN", "VLAN, aynı fiziksel switch altyapısını mantıksal yayın alanlarına ayırır. Böylece kullanıcı, sunucu ve misafir ağları uygun tasarımla birbirinden ayrılabilir.\n\nUnutma: VLAN tek başına güvenlik duvarı değildir; katman-3 erişim politikaları da gerekir."),
        ("🧭 BİLGİ KÜRESİ | ROUTING", "Bir IP paketi hedef ağı kendi yerel ağında bulamıyorsa, yönlendirme tablosundaki uygun rotaya bakılır. Çoğu istemcide bilinmeyen ağlar için varsayılan ağ geçidi kullanılır.\n\nKomut pratiği: Windows'ta 'route print', Linux'ta 'ip route' çıktısını incele."),
        ("🚨 BİLGİ KÜRESİ | SNMP", "SNMP polling, izleme sisteminin belirli aralıklarla cihazdan bilgi istemesidir. Trap ise cihazın bir olayı beklemeden izleme sistemine bildirmesidir.\n\nÖrnek: Port linkDown olduğunda trap, aralıklı sorguya göre daha hızlı haber verebilir.\n\nKaynak: RFC 3416 — https://www.rfc-editor.org/rfc/rfc3416"),
    ],
    "yapay_zeka": [
        ("🤖 BİLGİ KÜRESİ | YAPAY ZEKÂ", "Büyük dil modelleri, metni token adı verilen parçalara ayırır ve bağlama göre sıradaki token'ı tahmin ederek yanıt üretir. Token her zaman tek bir kelime değildir.\n\nBu yüzden uzun metinler bağlam penceresi ve token maliyeti açısından önemlidir.\n\nKaynak: OpenAI Tokenizer — https://platform.openai.com/tokenizer"),
        ("🧠 BİLGİ KÜRESİ | HÂLÜSİNASYON", "Yapay zekâ akıcı ve kendinden emin görünen ama yanlış bilgiler üretebilir. Buna çoğu zaman 'halüsinasyon' denir.\n\nÖnemli kararlar, teknik komutlar, tarih ve dinî bilgiler için güvenilir kaynakla doğrulama yap."),
        ("🔎 BİLGİ KÜRESİ | RAG", "RAG yaklaşımında model, yanıt üretmeden önce harici bir bilgi kaynağından ilgili içerikleri getirir. Böylece cevap, yalnızca modelin eğitim sırasında öğrendiklerine dayanmak zorunda kalmaz.\n\nBasit akış: Soru → arama → ilgili belge → yanıt."),
        ("🧩 BİLGİ KÜRESİ | EMBEDDING", "Embedding, metin veya başka verileri sayısal vektörlerle temsil eder. Benzer anlamdaki içerikler, uygun bir embedding modelinde vektör uzayında birbirine yakın konumlanabilir.\n\nBu yöntem semantik arama ve öneri sistemlerinde kullanılır."),
        ("🌡️ BİLGİ KÜRESİ | MODEL AYARI", "Temperature, birçok üretim sisteminde model çıktısının rastlantısallığını etkileyen ayarlardan biridir. Daha düşük değerler genellikle daha tutarlı; daha yüksek değerler daha çeşitli yanıtlar üretebilir.\n\nTek başına doğruluk garantisi değildir."),
        ("🛡️ BİLGİ KÜRESİ | AI GÜVENLİĞİ", "Prompt injection, modele verilen güvenilmeyen içeriğin talimat gibi algılanıp sistemi istenmeyen davranışlara yönlendirmeye çalışmasıdır.\n\nKural: Kullanıcıdan, web sayfasından veya belgeden gelen metni otomatik olarak güvenilir talimat kabul etme."),
        ("🧪 BİLGİ KÜRESİ | AI TESTİ", "Bir yapay zekâ sistemini değerlendirmek için yalnızca birkaç etkileyici örneğe bakmak yetmez. Gerçek kullanım senaryolarını temsil eden test kümesi, hata analizi ve düzenli ölçüm gerekir.\n\nİyi sistem, ölçülebilen ve geliştirilebilen sistemdir."),
    ],
    "karakter": [
        ("🧭 BİLGİ KÜRESİ | DURUŞ", "Güçlü duruş, herkese sert davranmak değildir. Sözünün arkasında durmak, sınırlarını sakin biçimde korumak ve hata yaptığında sorumluluk almaktır.\n\nBugünün pratiği: Verdiğin küçük bir sözü mutlaka yerine getir."),
        ("⏳ BİLGİ KÜRESİ | DİSİPLİN", "Motivasyon değişir; düzen ise seni hedefe taşır. Her gün kısa da olsa tekrar edilen doğru bir alışkanlık, ara sıra yapılan büyük çıkışlardan daha kalıcı olabilir.\n\nBugün 20 dakika ayıracağın tek bir beceri seç."),
        ("🗣️ BİLGİ KÜRESİ | İLETİŞİM", "Karizma, sürekli konuşmak değil; doğru zamanda dinlemek, açık konuşmak ve gereksiz gösterişe ihtiyaç duymamaktır.\n\nBugünün pratiği: Bir konuşmada söz kesmeden sonuna kadar dinle."),
        ("🧱 BİLGİ KÜRESİ | ÖZDENETİM", "Öfke anında hemen cevap vermemek zayıflık değildir. Kısa bir duraklama, sonradan pişman olacağın bir sözü söylemeni engelleyebilir.\n\nTepki vermeden önce nefes al ve amacını hatırla."),
        ("📚 BİLGİ KÜRESİ | GELİŞİM", "Bilmediğini kabul etmek öğrenmenin başlangıcıdır. Soru sormaktan çekinmeyen insan, yanlış bildiğini savunmak zorunda kalmaz.\n\nBugün anlamadığın bir konuyu not al ve kaynağından araştır."),
        ("🤝 BİLGİ KÜRESİ | AHLAK", "İnsanın karakteri, kendisine fayda sağlayanlara nasıl davrandığı kadar, kendisinden fayda beklemeyenlere nasıl davrandığında da görünür.\n\nBugünün pratiği: Karşılık beklemeden bir iyilik yap."),
        ("🎯 BİLGİ KÜRESİ | ODAK", "Her şeye yetişmeye çalışmak, önemli olana yetişememekle sonuçlanabilir. Önceliklerini belirle; aynı anda tek bir işi dikkatle tamamla.\n\nBugün bitirmeden başka işe geçmeyeceğin bir görev seç."),
    ],
    "iman_ahlak": [
        ("🤲 BİLGİ KÜRESİ | ZİKİR", "“Kalpler ancak Allah'ı anmakla huzur bulur.”\n\n— Kur'an-ı Kerim, Ra'd Suresi 13:28\n\nBugün kısa bir an ayır: Kalbini toparlayarak Allah'ı zikret; anlamını düşünerek dua et."),
        ("🌿 BİLGİ KÜRESİ | ÜMİT", "“Şüphesiz güçlükle beraber bir kolaylık vardır.”\n\n— Kur'an-ı Kerim, İnşirah Suresi 94:5-6\n\nZorluk yaşarken ümitsizliğe kapılma. Sabır, gayret ve dua ile doğru adımı atmaya devam et."),
        ("⚖️ BİLGİ KÜRESİ | ADALET", "“Şüphesiz Allah adaleti, iyilik yapmayı ve yakınlara yardım etmeyi emreder.”\n\n— Kur'an-ı Kerim, Nahl Suresi 16:90\n\nGüzel ahlak, yalnızca sözde değil; adil davranışta ve iyilikte görünür."),
        ("🕊️ BİLGİ KÜRESİ | DİLİNİ KORU", "Kur'an, zanların çoğundan sakınmayı, kusur araştırmamayı ve gıybet etmemeyi öğütler.\n\n— Hucurât Suresi 49:12\n\nBugünün muhasebesi: Birini konuşmadan önce, bu sözüm doğru mu ve gerekli mi diye düşün."),
        ("❤️ BİLGİ KÜRESİ | ANNE-BABA", "Kur'an, anne ve babaya güzel davranmayı ve onlara incitici söz söylememeyi emreder.\n\n— İsrâ Suresi 17:23\n\nBugün anne-babanı ara, hâllerini sor veya onlar için içtenlikle dua et."),
        ("🧎 BİLGİ KÜRESİ | TEVEKKÜL", "Bir işte karar verip azmettikten sonra Allah'a tevekkül etmeyi öğütleyen ayet: Âl-i İmrân Suresi 3:159.\n\nTevekkül, tedbiri bırakmak değil; elinden geleni yaptıktan sonra sonucu Allah'a bırakmaktır."),
        ("🌙 BİLGİ KÜRESİ | KAPASİTE", "“Allah hiçbir kimseyi gücünün yetmediği bir şeyle yükümlü kılmaz.”\n\n— Kur'an-ı Kerim, Bakara Suresi 2:286\n\nKendini tüketmeden sorumluluğunu yerine getir. Gayret et, yardım iste ve Allah'tan kolaylık dile."),
    ],
}

def choose_post(slot: str, now: datetime) -> str:
    """Select one deterministic, rotating post for the Istanbul calendar day."""
    posts = POSTS.get(slot)
    if not posts:
        raise ValueError(f"Unknown content slot: {slot}")
    index = now.timetuple().tm_yday % len(posts)
    heading, body = posts[index]
    date_label = now.strftime("%d.%m.%Y")
    return f"{heading}\n\n{body}\n\n📅 {date_label} | @BilgiKuresi"

def get_slot() -> str:
    event_name = os.getenv("GITHUB_EVENT_NAME", "")
    if event_name == "schedule":
        event_path = os.getenv("GITHUB_EVENT_PATH")
        if not event_path:
            raise RuntimeError("GITHUB_EVENT_PATH is missing for scheduled run")
        with open(event_path, "r", encoding="utf-8") as handle:
            event = json.load(handle)
        cron = event.get("schedule")
        if cron not in SCHEDULE_TO_SLOT:
            raise RuntimeError(f"Unrecognized scheduled cron: {cron!r}")
        return SCHEDULE_TO_SLOT[cron]
    slot = os.getenv("BILGI_KURESI_SLOT", "").strip()
    if slot not in POSTS:
        raise RuntimeError("Manual run requires BILGI_KURESI_SLOT to be one of: " + ", ".join(POSTS))
    return slot

def send_message(token: str, chat_id: str, message: str) -> dict:
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = urllib.parse.urlencode({
        "chat_id": chat_id,
        "text": message,
        "disable_web_page_preview": "true",
    }).encode("utf-8")
    request = urllib.request.Request(url, data=payload, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Telegram API HTTP {exc.code}: {details}") from exc
    if not result.get("ok"):
        raise RuntimeError(f"Telegram API rejected message: {result}")
    return result

def main() -> int:
    now = datetime.now(TZ)
    slot = get_slot()
    message = choose_post(slot, now)
    is_schedule = os.getenv("GITHUB_EVENT_NAME") == "schedule"
    publish_live = is_schedule or os.getenv("PUBLISH_LIVE", "").lower() == "true"
    if not publish_live:
        print(f"[DRY RUN] slot={slot}\n{message}")
        print("Manual publishing is disabled. Set publish_live=true only for a deliberate live test.")
        return 0

    token = os.getenv("BILGI_KURESI_BOT_TOKEN", "").strip()
    chat_id = os.getenv("BILGI_KURESI_CHAT_ID", "@BilgiKuresi").strip()
    if not token:
        raise RuntimeError("Missing BILGI_KURESI_BOT_TOKEN GitHub Secret")
    result = send_message(token, chat_id, message)
    message_id = result.get("result", {}).get("message_id")
    print(f"Published slot={slot}, message_id={message_id}, chat={chat_id}")
    return 0

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
