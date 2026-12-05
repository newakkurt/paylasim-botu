#!/usr/bin/env python3
"""Bilgi Küresi bilingual X publisher via Buffer.

Publishes a Turkish/English two-post thread with an optional Pexels video.
Scheduled runs publish automatically; manual runs are dry-run unless explicitly enabled.
"""
from __future__ import annotations

import json
import os
import random
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Istanbul")
BUFFER_URL = "https://api.buffer.com"
BUFFER_API_KEY = os.getenv("BUFFER_API_KEY", "").strip()
BUFFER_CHANNEL_ID = os.getenv("BUFFER_CHANNEL_ID", "").strip()
PEXELS_API_KEY = os.getenv("PEXELS_API_KEY", "").strip()

# Each item is a verified, concise TR/EN pair with a visual search phrase.
POSTS = [
    {
        "category": "SCIENCE",
        "tr": "Işık yılı zaman değil, mesafe birimidir: Işığın bir yılda aldığı yol yaklaşık 9,46 trilyon kilometredir. 🌌",
        "en": "A light-year measures distance, not time: it is about 9.46 trillion kilometres—the distance light travels in one year. 🌌",
        "source": "https://science.nasa.gov/",
        "query": "deep space stars galaxy",
    },
    {
        "category": "NETWORK",
        "tr": "Switch, aynı yerel ağda MAC adresleriyle; router ise farklı IP ağları arasında paketleri yönlendirir. Paketin nerede olduğunu takip et. 🖧",
        "en": "A switch forwards frames using MAC addresses within a LAN; a router moves packets between IP networks. Always follow the packet. 🖧",
        "source": "https://www.cisco.com/",
        "query": "data center network server lights",
    },
    {
        "category": "AI",
        "tr": "Yapay zekâ akıcı konuşabilir ama yanılabilir. Önemli bir bilgiyi, özellikle teknik ve dinî konuları, güvenilir kaynaktan doğrula. 🤖",
        "en": "AI can sound confident and still be wrong. Verify important claims—especially technical and religious information—with trusted sources. 🤖",
        "source": "https://www.nist.gov/itl/ai-risk-management-framework",
        "query": "artificial intelligence technology abstract",
    },
    {
        "category": "CHARACTER",
        "tr": "Güçlü duruş, yüksek ses değil; sözünün arkasında durmak, sakin kalmak ve hata yaptığında sorumluluk almaktır. 🧭",
        "en": "Strength is not a loud voice. It is keeping your word, staying calm, and taking responsibility when you make a mistake. 🧭",
        "source": "https://www.apa.org/topics/behavioral-health/healthy-habits",
        "query": "mountain sunrise silhouette",
    },
    {
        "category": "FAITH",
        "tr": "“Kalpler ancak Allah’ı anmakla huzur bulur.” — Ra'd 13:28. Bugün zikre ve anlamını düşünerek dua etmeye vakit ayır. 🤲",
        "en": "“Surely in the remembrance of Allah do hearts find comfort.” — Qur’an 13:28. Make time today for remembrance and mindful prayer. 🤲",
        "source": "https://quran.com/13/28",
        "query": "sunrise peaceful nature landscape",
    },
    {
        "category": "SCIENCE",
        "tr": "Dünya yüzeyinin yaklaşık %71’i okyanuslarla kaplıdır. Okyanuslar iklimi, su döngüsünü ve yaşamı şekillendirir. 🌊",
        "en": "About 71% of Earth's surface is covered by ocean. Oceans shape climate, the water cycle, and life on our planet. 🌊",
        "source": "https://oceanservice.noaa.gov/facts/oceanwater.html",
        "query": "ocean aerial waves",
    },
    {
        "category": "NETWORK",
        "tr": "DNS, alan adlarını IP adreslerine çözümler. Sorun giderirken önce DNS yanıtını, ardından hedef IP’ye erişimi kontrol et. 🌐",
        "en": "DNS resolves domain names to IP addresses. When troubleshooting, check the DNS response first, then connectivity to the destination IP. 🌐",
        "source": "https://www.rfc-editor.org/rfc/rfc1034",
        "query": "network data center cables",
    },
    {
        "category": "AI",
        "tr": "RAG akışı: soruyu al, ilgili belgeyi bul, sonra yanıt üret. Böylece cevap güncel ve kurum içi kaynaklara dayandırılabilir. 🔎",
        "en": "RAG workflow: receive a question, retrieve relevant documents, then generate an answer grounded in those sources. 🔎",
        "source": "https://cloud.google.com/use-cases/retrieval-augmented-generation",
        "query": "computer code digital data",
    },
    {
        "category": "CHARACTER",
        "tr": "Disiplin, her gün büyük işler yapmak değil; küçük ama doğru adımları aksatmadan tekrarlamaktır. Bugün 20 dakika öğrenmeye ayır. ⏳",
        "en": "Discipline is not doing something huge every day. It is repeating small, meaningful actions consistently. Spend 20 minutes learning today. ⏳",
        "source": "https://www.apa.org/topics/behavioral-health/healthy-habits",
        "query": "person reading book desk",
    },
    {
        "category": "FAITH",
        "tr": "Güzel söz ve güzel davranış, imanın hayata yansıyan yönlerindendir. Bugün birine karşılıksız iyilik yap. 🌿",
        "en": "Kind words and good deeds are ways faith is reflected in daily life. Do one act of kindness today without expecting anything back. 🌿",
        "source": "https://quran.com/2/83",
        "query": "green nature peaceful sunlight",
    },
]

def request_json(url: str, *, method: str = "GET", headers=None, data=None, timeout=30) -> dict:
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code}: {detail[:500]}") from exc

def gql(query: str) -> dict:
    if not BUFFER_API_KEY:
        raise RuntimeError("Missing BUFFER_API_KEY GitHub Secret")
    result = request_json(
        BUFFER_URL,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {BUFFER_API_KEY}",
            "User-Agent": "BilgiKuresiBot/1.0 (+https://github.com/newakkurt/paylasim-botu)",
        },
        data=json.dumps({"query": query}).encode("utf-8"),
    )
    if result.get("errors"):
        raise RuntimeError(f"Buffer GraphQL error: {result['errors']}")
    return result["data"]

def get_x_channel_id() -> str:
    if BUFFER_CHANNEL_ID:
        return BUFFER_CHANNEL_ID
    orgs = gql("query { account { organizations { id name } } }")["account"]["organizations"]
    found = []
    for org in orgs:
        query = "query { channels(input: {organizationId: %s}) { id name service } }" % json.dumps(org["id"])
        for channel in gql(query)["channels"]:
            service = str(channel.get("service", "")).lower()
            if service in ("twitter", "x"):
                found.append(channel)
    if len(found) != 1:
        raise RuntimeError("Set BUFFER_CHANNEL_ID to the exact X channel ID; discovered X channels: " +
                           ", ".join(c.get("name", "?") for c in found))
    return found[0]["id"]

def fetch_video(query: str) -> str | None:
    if not PEXELS_API_KEY:
        print("PEXELS_API_KEY missing; publishing text-only thread.")
        return None
    url = "https://api.pexels.com/videos/search?" + urllib.parse.urlencode(
        {"query": query, "per_page": 10, "orientation": "landscape"}
    )
    try:
        data = request_json(url, headers={"Authorization": PEXELS_API_KEY}, timeout=25)
    except (RuntimeError, OSError, ValueError) as exc:
        # Video is optional: an upstream Pexels quota/auth failure must not
        # block the text thread from being queued to Buffer.
        print(f"Pexels unavailable ({exc}); continuing with text-only thread.")
        return None
    videos = [v for v in data.get("videos", []) if (v.get("duration") or 0) <= 45]
    if not videos:
        return None
    random.shuffle(videos)
    for video in videos:
        files = video.get("video_files", [])
        files.sort(key=lambda f: (f.get("quality") == "hd", f.get("width") or 0), reverse=True)
        for item in files:
            link = item.get("link")
            if link and item.get("file_type") == "video/mp4":
                return link
    return None

def publish_thread(channel_id: str, first: str, second: str, media_url: str | None, due_at: str) -> str:
    asset = ""
    if media_url:
        asset = " assets: [{ video: { url: %s } }]" % json.dumps(media_url)
    thread = (
        "metadata: { twitter: { thread: [ "
        "{ text: %s%s } { text: %s } ] } }"
        % (json.dumps(first, ensure_ascii=False), asset, json.dumps(second, ensure_ascii=False))
    )
    mutation = """
    mutation {
      createPost(input: {
        text: %s
        channelId: %s
        schedulingType: automatic
        mode: customScheduled
        dueAt: "%s"
        %s
      }) {
        ... on PostActionSuccess { post { id } }
        ... on MutationError { message }
      }
    }
    """ % (json.dumps(first, ensure_ascii=False), json.dumps(channel_id), due_at, thread)
    result = gql(mutation)["createPost"]
    if result.get("post"):
        return result["post"]["id"]
    raise RuntimeError(result.get("message", "Buffer did not return a post ID"))

def send_telegram_backup(text: str, reason: str) -> bool:
    """Buffer gönderimi başarısızsa içeriği Telegram'a taslak olarak iletir."""
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not (token and chat_id):
        print("Telegram yedeği atlandı: TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID eksik.", file=sys.stderr)
        return False
    message = f"⚠️ Bilgi Küresi X/Buffer'a gönderilemedi: {reason[:200]}\n\n{text}"
    try:
        request_json(
            f"https://api.telegram.org/bot{token}/sendMessage",
            method="POST",
            headers={"Content-Type": "application/json"},
            data=json.dumps({"chat_id": chat_id, "text": message[:4096]}).encode("utf-8"),
        )
    except Exception as exc:
        # Hata metni bot token içeren URL'yi taşıyabilir; yalnızca türünü yaz.
        print(f"Telegram yedeği başarısız: {type(exc).__name__}", file=sys.stderr)
        return False
    print("İçerik Telegram'a yedek taslak olarak gönderildi.")
    return True

def main() -> int:
    now = datetime.now(TZ)
    index = now.timetuple().tm_yday % len(POSTS)
    item = POSTS[index]
    source_footer = f"\n\n📚 KAYNAKÇA\n{item['source']}" if item["source"] else ""
    tr = f"🌍 BİLGİ KÜRESİ | {item['category']}\n\n🇹🇷 TR\n{item['tr']}"
    en = f"🌐 KNOWLEDGE SPHERE | {item['category']}\n\n🇬🇧 EN\n{item['en']}{source_footer}"
    event = os.getenv("GITHUB_EVENT_NAME", "")
    live = event == "schedule" or os.getenv("PUBLISH_LIVE", "").lower() == "true"
    if not live:
        print("[DRY RUN] X thread preview")
        print("--- POST 1 ---\n" + tr)
        print("--- POST 2 ---\n" + en)
        print("Live publishing is disabled. Set publish_live=true for a deliberate test.")
        return 0
    try:
        channel_id = get_x_channel_id()
        media = fetch_video(item["query"])
        due = (datetime.now(timezone.utc) + timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        post_id = publish_thread(channel_id, tr, en, media, due)
    except Exception as exc:
        send_telegram_backup(f"{tr}\n\n{en}", str(exc))
        raise
    print(f"Queued bilingual X thread. post_id={post_id}; video={'yes' if media else 'no'}; category={item['category']}")
    return 0

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
