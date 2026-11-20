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
    "17 6 * * *": "genel_kultur",
    "17 9 * * *": "network",
    "17 12 * * *": "yapay_zeka",
    "17 15 * * *": "karakter",
    "17 18 * * *": "iman_ahlak",
}

POSTS = {
    "genel_kultur": [
        ("🌍 BİLGİ KÜRESİ | EVREN", "Venüs'te bir gün, Venüs'ün Güneş etrafındaki bir yılından daha uzundur. Kendi ekseni etrafındaki dönüşü yaklaşık 243 Dünya günü, Güneş çevresindeki turu yaklaşık 225 Dünya günüdür.\n\nEvren, alıştığımız zaman ölçülerini bile şaşırtabiliyor.\n\nKaynak: NASA — https://science.nasa.gov/venus/"),
        ("⚡ BİLGİ KÜRESİ | BİLİM", "Yıldırım kanalının çevresindeki hava yaklaşık 30.000 °C'ye kadar ısınabilir. Bu, Güneş'in görünür yüzey sıcaklığının yaklaşık 5.500 °C'lik sıcaklığından çok daha yüksektir.\n\nDoğadaki enerji, bazen en güçlü laboratuvarları bile geride bırakır.\n\nKaynak: NOAA — https://www.noaa.gov/"),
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


EN_POSTS = {
    "genel_kultur": [
        "A day on Venus is longer than its year. Venus takes about 243 Earth days to rotate once, but only about 225 days to orbit the Sun.\n\nThe universe can challenge even our everyday sense of time.",
        "Air around a lightning channel can reach about 30,000°C—far hotter than the Sun's visible surface, which is about 5,500°C.\n\nNature can produce astonishing amounts of energy.",
        "Octopuses have three hearts: two pump blood to the gills, while the third pumps it to the rest of the body.\n\nThe natural world is full of remarkable adaptations.",
        "Antarctica is the world's largest desert. A desert is defined by very low precipitation, not by high temperatures.\n\nUnderstanding a concept can change the picture we have in mind.",
        "A light-year is a unit of distance, not time. It is about 9.46 trillion kilometres—the distance light travels in a year.\n\nWhen we look at the sky, we also see light from the past.",
        "The Rosetta Stone helped scholars decipher ancient Egyptian hieroglyphs because the same decree was written in three scripts. It was discovered in 1799.\n\nSometimes one artefact can help recover the voice of an entire civilisation.",
        "About 71% of Earth's surface is covered by ocean. Oceans influence climate, drive the water cycle and support countless forms of life.\n\nUnderstanding our planet begins with protecting it."
    ],
    "network": [
        "A switch forwards traffic within a local network using MAC addresses. A router forwards IP packets between different networks.\n\nThink: Is the destination in the same VLAN, or should the packet go to the default gateway?",
        "In IPv4 networks, ARP finds the local MAC address associated with a known IP address. A device checks its ARP cache first and sends a local query if no entry exists.\n\nAsk yourself: Is the destination in the same subnet?",
        "DNS is a distributed naming system that resolves domain names into records such as IP addresses. Browsers usually perform DNS resolution before connecting to a domain.\n\nTroubleshooting tip: check the DNS response, then test connectivity to the destination IP.",
        "A TCP connection is traditionally established with a three-way handshake: SYN, SYN-ACK and ACK.\n\nCan you find these three packets in Wireshark?",
        "A VLAN divides one physical switching infrastructure into logical broadcast domains. This can separate user, server and guest networks when designed properly.\n\nRemember: a VLAN alone is not a firewall; Layer 3 access policies also matter.",
        "If an IP packet is not destined for the local network, the device checks its routing table for the best route. Most clients use a default gateway for destinations without a more specific route.\n\nPractice: inspect 'route print' on Windows or 'ip route' on Linux.",
        "SNMP polling is when a monitoring system periodically requests information from a device. A trap is an event notification sent by the device without waiting for the next poll.\n\nFor example, a linkDown trap can report a port failure sooner than periodic polling."
    ],
    "yapay_zeka": [
        "Large language models split text into pieces called tokens and generate responses by predicting the next token from context. A token is not always a whole word.\n\nThat is why context windows and token costs matter for long prompts.",
        "AI can produce fluent, confident-sounding answers that are still incorrect. This is often called a hallucination.\n\nVerify important decisions, technical commands, historical claims and religious information with trusted sources.",
        "With retrieval-augmented generation (RAG), a model retrieves relevant information from an external source before generating an answer.\n\nSimple flow: question → search → relevant document → answer.",
        "An embedding represents text or other data as a numerical vector. Items with similar meanings can be placed near one another in vector space.\n\nEmbeddings are widely used in semantic search and recommendation systems.",
        "Temperature is a setting that can affect the randomness of model outputs. Lower values often produce more consistent responses; higher values can produce more varied ones.\n\nIt does not guarantee accuracy.",
        "Prompt injection is an attempt to make a system treat untrusted content as instructions and behave in an unintended way.\n\nRule: never automatically trust text from a user, webpage or document as a system instruction.",
        "A few impressive examples are not enough to evaluate an AI system. Use representative test cases, error analysis and regular measurement.\n\nA good system is one that can be measured and improved."
    ],
    "karakter": [
        "A strong character does not mean being harsh to everyone. It means keeping your word, calmly maintaining boundaries and taking responsibility for mistakes.\n\nToday's practice: keep one small promise you have made.",
        "Motivation changes; routine carries you toward your goals. A small good habit repeated daily can be more lasting than occasional bursts of effort.\n\nChoose one skill and give it 20 minutes today.",
        "Charisma is not about talking constantly. It is about listening at the right time, speaking clearly and avoiding unnecessary showmanship.\n\nToday's practice: listen without interrupting.",
        "Pausing before responding in anger is not weakness. A brief pause can prevent words you may later regret.\n\nTake a breath and remember your purpose before reacting.",
        "Admitting what you do not know is the beginning of learning. People who are willing to ask questions do not have to defend what they mistakenly believe.\n\nWrite down one thing you do not understand and research it.",
        "Character is revealed not only by how we treat people who benefit us, but also by how we treat those who expect nothing from us.\n\nDo one good deed today without expecting anything in return.",
        "Trying to do everything can leave you unable to do what matters. Set priorities and complete one task with focus.\n\nChoose one task you will finish before moving on."
    ],
    "iman_ahlak": [
        "“Surely in the remembrance of Allah do hearts find comfort.”\n\n— Qur'an, Ar-Ra'd 13:28\n\nTake a quiet moment today to remember Allah and make du'a with reflection.",
        "“Indeed, with hardship comes ease.”\n\n— Qur'an, Ash-Sharh 94:5–6\n\nDo not lose hope in difficult times. Keep taking the right steps with patience, effort and prayer.",
        "“Indeed, Allah commands justice, good conduct and giving to relatives.”\n\n— Qur'an, An-Nahl 16:90\n\nGood character is shown not only in words, but through fairness and kindness.",
        "The Qur'an teaches us to avoid much suspicion, not to spy and not to backbite.\n\n— Qur'an, Al-Hujurat 49:12\n\nBefore speaking about someone, ask: Is what I am saying true and necessary?",
        "The Qur'an teaches kindness to parents and forbids speaking to them with disrespect.\n\n— Qur'an, Al-Isra 17:23\n\nCall your parents today, ask how they are, or make a sincere prayer for them.",
        "The Qur'an teaches that after making a decision and striving, we should place our trust in Allah.\n\n— Qur'an, Ali 'Imran 3:159\n\nTawakkul does not mean abandoning precautions; do your best and leave the outcome to Allah.",
        "“Allah does not burden a soul beyond what it can bear.”\n\n— Qur'an, Al-Baqarah 2:286\n\nFulfil your responsibilities without exhausting yourself. Make an effort, seek help and ask Allah for ease."
    ]
}

VIDEO_QUERIES = {
    "genel_kultur": "nature science space ocean history",
    "network": "data center server network technology",
    "yapay_zeka": "artificial intelligence technology computer",
    "karakter": "mountain sunrise calm person discipline",
    "iman_ahlak": "peaceful nature sunrise mosque landscape"
}

# Direct references are kept separately from post copy so every item has
# an explicit, auditable source footer. Advice/editorial posts cite a relevant
# primary or institutional reference where available.
SOURCE_REFERENCES = {
    "genel_kultur": [
        ("NASA — Venus facts", "https://science.nasa.gov/venus/venus-facts/"),
        ("NOAA — Lightning temperature", "https://www.weather.gov/safety/lightning-science-thunder"),
        ("Smithsonian Ocean — Cephalopods", "https://ocean.si.edu/ocean-life/invertebrates/octopuses-squids-and-relatives"),
        ("British Antarctic Survey — Antarctic factsheet", "https://www.bas.ac.uk/about/education-and-schools/antarctic-factsheet/"),
        ("NASA Space Place — Light-year", "https://spaceplace.nasa.gov/light-year/en/"),
        ("British Museum — Rosetta Stone", "https://www.britishmuseum.org/collection/object/Y_EA24"),
        ("NOAA Ocean Service — Ocean facts", "https://oceanservice.noaa.gov/facts/ocean.html"),
    ],
    "network": [
        ("Cisco — Networking basics", "https://www.cisco.com/site/us/en/learn/topics/networking/what-is-computer-networking.html"),
        ("IETF — RFC 826 (ARP)", "https://www.rfc-editor.org/rfc/rfc826"),
        ("IETF — RFC 1034 (DNS concepts)", "https://www.rfc-editor.org/rfc/rfc1034"),
        ("IETF — RFC 9293 (TCP)", "https://www.rfc-editor.org/rfc/rfc9293"),
        ("Cisco — VLAN configuration concepts", "https://www.cisco.com/c/en/us/support/docs/lan-switching/virtual-lans-vlan/10023-3.html"),
        ("Cisco — IP routing basics", "https://www.cisco.com/site/us/en/learn/topics/networking/what-is-ip-routing.html"),
        ("IETF — RFC 3416 (SNMP)", "https://www.rfc-editor.org/rfc/rfc3416"),
    ],
    "yapay_zeka": [
        ("OpenAI — Tokenizer", "https://platform.openai.com/tokenizer"),
        ("NIST — AI Risk Management Framework", "https://www.nist.gov/itl/ai-risk-management-framework"),
        ("Google Cloud — Retrieval-augmented generation", "https://cloud.google.com/use-cases/retrieval-augmented-generation"),
        ("OpenAI — Embeddings guide", "https://platform.openai.com/docs/guides/embeddings"),
        ("OpenAI — API parameters", "https://platform.openai.com/docs/api-reference/chat/create"),
        ("OWASP — LLM Prompt Injection", "https://genai.owasp.org/llmrisk/llm01-prompt-injection/"),
        ("NIST — AI Risk Management Framework", "https://www.nist.gov/itl/ai-risk-management-framework"),
    ],
    "karakter": [
        ("APA — Building healthy habits", "https://www.apa.org/topics/behavioral-health/healthy-habits"),
        ("Harvard Health — The art of listening", "https://www.health.harvard.edu/healthbeat/the-art-of-listening"),
        ("Greater Good — Active listening", "https://greatergood.berkeley.edu/article/item/how_to_be_a_better_listener"),
        ("APA — Anger and emotional regulation", "https://www.apa.org/topics/anger"),
        ("Harvard Business Review — Learning mindset", "https://hbr.org/topic/learning"),
        ("Greater Good — Kindness", "https://greatergood.berkeley.edu/topic/kindness"),
        ("APA — Stress management", "https://www.apa.org/topics/stress"),
    ],
    "iman_ahlak": [
        ("Kur'an — Ra'd 13:28", "https://quran.com/13/28"),
        ("Kur'an — İnşirah 94:5–6", "https://quran.com/94/5-6"),
        ("Kur'an — Nahl 16:90", "https://quran.com/16/90"),
        ("Kur'an — Hucurât 49:12", "https://quran.com/49/12"),
        ("Kur'an — İsrâ 17:23", "https://quran.com/17/23"),
        ("Kur'an — Âl-i İmrân 3:159", "https://quran.com/3/159"),
        ("Kur'an — Bakara 2:286", "https://quran.com/2/286"),
    ],
}

STATE_FILE = Path(".state/content_history.json")
HISTORY_DAYS = 7
SELECTED_POST: dict = {}

def validate_catalog() -> None:
    """Fail before publishing if any post is missing a translation or source."""
    for slot, posts in POSTS.items():
        translations = EN_POSTS.get(slot, [])
        sources = SOURCE_REFERENCES.get(slot, [])
        if not posts or len(posts) != len(translations) or len(posts) != len(sources):
            raise ValueError(f"Catalog mismatch for {slot}: TR={len(posts)}, EN={len(translations)}, sources={len(sources)}")
        for index, ((heading, body_tr), body_en) in enumerate(zip(posts, translations)):
            if not heading.strip() or not body_tr.strip() or not body_en.strip():
                raise ValueError(f"Empty content in {slot}[{index}]")
            label, url = sources[index]
            parsed = urllib.parse.urlparse(url)
            if not label.strip() or parsed.scheme != "https" or not parsed.netloc:
                raise ValueError(f"Invalid source in {slot}[{index}]: {url}")
            if len(body_tr) > 3000 or len(body_en) > 3000:
                raise ValueError(f"Post too long for Telegram in {slot}[{index}]")
    print(f"Catalog validation passed: {sum(map(len, POSTS.values()))} bilingual posts with source references.")

def content_fingerprint(heading: str, body_tr: str) -> str:
    import hashlib
    normalized = " ".join((heading + " " + body_tr).lower().split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()

def choose_post(slot: str, now: datetime) -> str:
    """Choose a bilingual post while avoiding repeats inside the cooldown window."""
    validate_catalog()
    posts = POSTS.get(slot)
    translations = EN_POSTS.get(slot)
    sources = SOURCE_REFERENCES.get(slot)
    if not posts or not translations or not sources:
        raise ValueError(f"Missing bilingual content or sources for slot: {slot}")

    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    try:
        history = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        history = []
        STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        STATE_FILE.write_text("[]\n", encoding="utf-8")
    cutoff = now.timestamp() - HISTORY_DAYS * 86400
    recent = [entry for entry in history if entry.get("timestamp", 0) >= cutoff and entry.get("slot") == slot]
    used = {entry.get("fingerprint") for entry in recent}
    base = now.timetuple().tm_yday % len(posts)
    index = base
    for offset in range(len(posts)):
        candidate = (base + offset) % len(posts)
        if content_fingerprint(*posts[candidate]) not in used:
            index = candidate
            break
    heading, body_tr = posts[index]
    body_en = translations[index]
    import re
    body_tr = re.sub(r"(?m)^ *(?:Temel )?Kaynak: .+$", "", body_tr).rstrip()
    source_label, source_url = sources[index]
    bibliography = f"\n\n📚 KAYNAKÇA\n{source_label} — {source_url}"
    message = (
        f"{heading}\n\n🇹🇷 TR\n{body_tr.rstrip()}"
        f"\n\n🇬🇧 EN\n{body_en.rstrip()}"
        f"{bibliography}"
    )
    if len(message) > 3900:
        raise ValueError(f"Telegram message too long ({len(message)} characters)")
    SELECTED_POST.clear()
    SELECTED_POST.update({"slot": slot, "fingerprint": content_fingerprint(heading, body_tr),
                          "index": index})
    print(f"Selected content slot={slot}, item={index + 1}/{len(posts)}, cooldown={HISTORY_DAYS}d")
    return message

def record_published_post(now: datetime) -> None:
    """Persist history only after Telegram confirms the text message was sent."""
    if not SELECTED_POST:
        return
    try:
        history = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        history = []
    cutoff = now.timestamp() - HISTORY_DAYS * 86400
    history = [entry for entry in history if entry.get("timestamp", 0) >= cutoff]
    history.append({**SELECTED_POST, "timestamp": now.timestamp()})
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(history, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def find_video_url(query: str) -> str | None:
    """Find a short landscape MP4 on Pexels; return None when unavailable."""
    api_key = os.getenv("PEXELS_API_KEY", "").strip()
    if not api_key:
        print("PEXELS_API_KEY missing; video step will be skipped.")
        return None
    url = "https://api.pexels.com/videos/search?" + urllib.parse.urlencode({
        "query": query, "per_page": 12, "orientation": "landscape"
    })
    request = urllib.request.Request(url, headers={"Authorization": api_key})
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:300]
        if exc.code == 403:
            print("Pexels returned 403: API key/account authorization rejected. Check PEXELS_API_KEY in GitHub Secrets; text publishing will continue.")
        else:
            print(f"Pexels HTTP {exc.code}; text publishing will continue: {detail}")
        return None
    except Exception as exc:
        print(f"Pexels search failed; continuing without video: {exc}")
        return None
    videos = [v for v in data.get("videos", []) if 5 <= (v.get("duration") or 0) <= 45]
    for video in videos:
        files = sorted(
            video.get("video_files", []),
            key=lambda item: (item.get("file_type") == "video/mp4", item.get("quality") == "hd", item.get("width") or 0),
            reverse=True,
        )
        for item in files:
            if item.get("file_type") == "video/mp4" and item.get("link"):
                return item["link"]
    return None

def send_video(token: str, chat_id: str, video_url: str, caption: str) -> dict:
    """Ask Telegram to fetch and publish the public MP4 URL."""
    url = f"https://api.telegram.org/bot{token}/sendVideo"
    payload = urllib.parse.urlencode({
        "chat_id": chat_id,
        "video": video_url,
        "caption": caption[:900],
        "supports_streaming": "true",
    }).encode("utf-8")
    request = urllib.request.Request(url, data=payload, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Telegram sendVideo HTTP {exc.code}: {details}") from exc
    if not result.get("ok"):
        raise RuntimeError(f"Telegram rejected video: {result}")
    return result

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
    """Send the text post with bounded retries for temporary Telegram/network failures."""
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = urllib.parse.urlencode({
        "chat_id": chat_id,
        "text": message,
        "disable_web_page_preview": "true",
    }).encode("utf-8")
    last_error = None
    for attempt in range(1, 4):
        request = urllib.request.Request(url, data=payload, method="POST")
        try:
            with urllib.request.urlopen(request, timeout=25) as response:
                result = json.loads(response.read().decode("utf-8"))
            if not result.get("ok"):
                raise RuntimeError(f"Telegram API rejected message: {result}")
            return result
        except urllib.error.HTTPError as exc:
            details = exc.read().decode("utf-8", errors="replace")
            last_error = RuntimeError(f"Telegram API HTTP {exc.code}: {details}")
            # Retry only rate limits and temporary server-side failures.
            if exc.code != 429 and exc.code not in (500, 502, 503, 504):
                raise last_error from exc
            retry_after = 0
            try:
                retry_after = int(json.loads(details).get("parameters", {}).get("retry_after", 0))
            except (ValueError, TypeError, json.JSONDecodeError):
                pass
        except (urllib.error.URLError, TimeoutError) as exc:
            last_error = exc
            retry_after = 0
        if attempt < 3:
            import time
            delay = max(retry_after, 2 ** attempt)
            print(f"Telegram temporary send failure; retry {attempt + 1}/3 in {delay}s: {last_error}")
            time.sleep(min(delay, 30))
    raise RuntimeError(f"Telegram text delivery failed after 3 attempts: {last_error}")

def main() -> int:
    now = datetime.now(TZ)
    slot = get_slot()
    message = choose_post(slot, now)
    is_schedule = os.getenv("GITHUB_EVENT_NAME") == "schedule"
    publish_live = is_schedule or os.getenv("PUBLISH_LIVE", "").lower() == "true"
    if not publish_live:
        print(f"[DRY RUN] slot={slot}\n{message}")
        print("Live publishing is disabled. Set publish_live=true only for a deliberate test.")
        return 0

    token = os.getenv("BILGI_KURESI_BOT_TOKEN", "").strip()
    chat_id = os.getenv("BILGI_KURESI_CHAT_ID", "@BilgiKuresi").strip()
    if not token:
        raise RuntimeError("Missing BILGI_KURESI_BOT_TOKEN GitHub Secret")

    query = VIDEO_QUERIES.get(slot, "nature technology")
    video_url = find_video_url(query)
    if video_url:
        video_caption = f"🌍 BİLGİ KÜRESİ | {slot.replace('_', ' ').upper()}\n🇹🇷 TR • 🇬🇧 EN"
        try:
            video_result = send_video(token, chat_id, video_url, video_caption)
            print(f"Published video message_id={video_result.get('result', {}).get('message_id')}")
        except Exception as exc:
            # A video delivery problem must never block the main bilingual text post.
            print(f"Video delivery failed; continuing with text post: {type(exc).__name__}: {exc}")
    else:
        print("No suitable video found; publishing bilingual text only.")

    text_result = send_message(token, chat_id, message)
    message_id = text_result.get("result", {}).get("message_id")
    record_published_post(now)
    print(f"Published bilingual text slot={slot}, message_id={message_id}, chat={chat_id}")
    return 0

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
