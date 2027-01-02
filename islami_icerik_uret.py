# -*- coding: utf-8 -*-
"""İslami X sayfası için günlük içerik veri setini üretir.

Kaynaklar:
- Ayetler: Arapça metin ve İngilizce meal api.alquran.cloud (quran-uthmani, en.sahih);
  Türkçe meal Diyanet İşleri Başkanlığı'nın GÜNCEL meali (Diyanet İşleri Meali - Yeni,
  kuranmeali.com üzerinden; erişilemezse api.alquran.cloud tr.diyanet yedeği kullanılır).
- Hadisler ve dualar: hadeethenc.com (Hadis Ansiklopedisi) — Türkçe/İngilizce/Arapça
  metin, tahriç (attribution) ve derece (grade) bilgisiyle.
- Sûre bilgileri: api.alquran.cloud sûre listesi (ayet sayısı, iniş yeri) + bu dosyadaki
  Türkçe/İngilizce anlam ve tema notları.
- Siyer ve dinî bilgi: bu dosyadaki elle hazırlanmış, kaynakları belirtilmiş metinler.

Çıktılar `islami_icerik/` klasörüne JSON olarak yazılır; yayıncı (islami_x.py) çalışma
anında internete ihtiyaç duymaz. Yeniden üretmek için:  python islami_icerik_uret.py
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

KOK = Path(__file__).resolve().parent
CIKTI = KOK / "islami_icerik"

UA = "IslamiBilgiBot/1.0 (+https://github.com/newakkurt/paylasim-botu)"


def _get_json(url: str, timeout: int = 30, deneme: int = 3):
    son_hata = None
    for i in range(deneme):
        try:
            istek = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(istek, timeout=timeout) as yanit:
                return json.loads(yanit.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, ValueError) as hata:
            son_hata = hata
            time.sleep(1 + i)
    raise RuntimeError(f"İstek başarısız: {url} ({son_hata})")


def _yaz(ad: str, veri) -> None:
    CIKTI.mkdir(exist_ok=True)
    (CIKTI / ad).write_text(json.dumps(veri, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"  yazıldı: islami_icerik/{ad} ({len(veri)} kayıt)")


# ---------------------------------------------------------------------------
# Sûre adları (Türkçe) — 114 sûre
# ---------------------------------------------------------------------------
SURE_TR_ADLARI = {
    1: "Fâtiha", 2: "Bakara", 3: "Âl-i İmrân", 4: "Nisâ", 5: "Mâide", 6: "En'âm",
    7: "A'râf", 8: "Enfâl", 9: "Tevbe", 10: "Yûnus", 11: "Hûd", 12: "Yûsuf",
    13: "Ra'd", 14: "İbrâhîm", 15: "Hicr", 16: "Nahl", 17: "İsrâ", 18: "Kehf",
    19: "Meryem", 20: "Tâhâ", 21: "Enbiyâ", 22: "Hac", 23: "Mü'minûn", 24: "Nûr",
    25: "Furkân", 26: "Şuarâ", 27: "Neml", 28: "Kasas", 29: "Ankebût", 30: "Rûm",
    31: "Lokmân", 32: "Secde", 33: "Ahzâb", 34: "Sebe", 35: "Fâtır", 36: "Yâsîn",
    37: "Sâffât", 38: "Sâd", 39: "Zümer", 40: "Mü'min", 41: "Fussilet", 42: "Şûrâ",
    43: "Zuhruf", 44: "Duhân", 45: "Câsiye", 46: "Ahkâf", 47: "Muhammed", 48: "Fetih",
    49: "Hucurât", 50: "Kâf", 51: "Zâriyât", 52: "Tûr", 53: "Necm", 54: "Kamer",
    55: "Rahmân", 56: "Vâkıa", 57: "Hadîd", 58: "Mücâdele", 59: "Haşr", 60: "Mümtehine",
    61: "Saff", 62: "Cum'a", 63: "Münâfikûn", 64: "Teğâbün", 65: "Talâk", 66: "Tahrîm",
    67: "Mülk", 68: "Kalem", 69: "Hâkka", 70: "Meâric", 71: "Nûh", 72: "Cin",
    73: "Müzzemmil", 74: "Müddessir", 75: "Kıyâme", 76: "İnsân", 77: "Mürselât", 78: "Nebe",
    79: "Nâziât", 80: "Abese", 81: "Tekvîr", 82: "İnfitâr", 83: "Mutaffifîn", 84: "İnşikâk",
    85: "Burûc", 86: "Târık", 87: "A'lâ", 88: "Gâşiye", 89: "Fecr", 90: "Beled",
    91: "Şems", 92: "Leyl", 93: "Duhâ", 94: "İnşirâh", 95: "Tîn", 96: "Alak",
    97: "Kadir", 98: "Beyyine", 99: "Zilzâl", 100: "Âdiyât", 101: "Kâria", 102: "Tekâsür",
    103: "Asr", 104: "Hümeze", 105: "Fîl", 106: "Kureyş", 107: "Mâûn", 108: "Kevser",
    109: "Kâfirûn", 110: "Nasr", 111: "Tebbet", 112: "İhlâs", 113: "Felak", 114: "Nâs",
}

# ---------------------------------------------------------------------------
# Sûre kartları: no -> (Türkçe anlam, İngilizce anlam, Türkçe tema, İngilizce tema)
# ---------------------------------------------------------------------------
SURE_KARTLARI = {
    1: ("Açılış", "The Opening", "Kur'an'ın özü; hamd, ibadet ve hidayet duası.", "The essence of the Qur'an: praise, worship and a prayer for guidance."),
    2: ("İnek", "The Cow", "Kur'an'ın en uzun sûresi; iman, hukuk ve toplum düzeni.", "The longest surah: faith, law and community life."),
    3: ("İmrân Ailesi", "Family of Imran", "İman, sabır ve birlik; Uhud sonrası Müslümanlara moral.", "Faith, patience and unity after the Battle of Uhud."),
    4: ("Kadınlar", "Women", "Aile hukuku, kadın hakları, miras ve adalet.", "Family law, women's rights, inheritance and justice."),
    5: ("Sofra", "The Table", "Akidler, helâl-haram ve adaletin önemi.", "Covenants, the lawful and the unlawful, and the call to justice."),
    6: ("Davarlar", "The Cattle", "Tevhidin delilleri; şirk ve hurafelerden arınma.", "Signs of God's oneness; rejection of polytheism and superstition."),
    7: ("Yüksek Yerler", "The Heights", "Peygamber kıssaları ve hak ile bâtılın mücadelesi.", "Stories of the prophets and the struggle between truth and falsehood."),
    9: ("Tevbe", "The Repentance", "Tövbe, samimiyet ve Medine'deki antlaşmalar.", "Repentance, sincerity and the treaties of Medina."),
    10: ("Yûnus", "Jonah", "Allah'ın rahmeti ve peygamberlerin ortak mesajı.", "God's mercy and the shared message of all prophets."),
    11: ("Hûd", "Hud", "Peygamberlerin sabrı ve kavimlerin akıbeti.", "The patience of prophets and the fate of nations."),
    12: ("Yûsuf", "Joseph", "En güzel kıssa: sabır, iffet ve affetme.", "The most beautiful story: patience, chastity and forgiveness."),
    13: ("Gök Gürültüsü", "The Thunder", "Allah'ın kudreti; kalpler ancak zikirle huzur bulur.", "God's power; hearts find rest only in His remembrance."),
    14: ("İbrâhîm", "Abraham", "Şükür, dua ve peygamberlerin daveti.", "Gratitude, prayer and the call of the prophets."),
    15: ("Hicr", "The Rocky Tract", "Kur'an'ın korunması ve inkârcıların tutumu.", "The preservation of the Qur'an and the attitude of the deniers."),
    16: ("Arı", "The Bee", "Allah'ın nimetleri, adalet ve iyilik.", "God's blessings, justice and doing good."),
    17: ("Gece Yolculuğu", "The Night Journey", "İsrâ ve Mi'râc; ahlak emirleri; anne-babaya iyilik.", "The Night Journey; moral commandments; kindness to parents."),
    18: ("Mağara", "The Cave", "İmanın zorluklar karşısındaki direnci; sabır ve tevekkül.", "Steadfast faith amid trials; patience and trust in God."),
    19: ("Meryem", "Mary", "Hz. Meryem ve Hz. İsa; rahmet ve teslimiyet.", "Mary and Jesus; mercy and submission to God."),
    20: ("Tâhâ", "Ta-Ha", "Hz. Musa'nın daveti; sabır ve dua.", "Moses' call to Pharaoh; patience and prayer."),
    21: ("Peygamberler", "The Prophets", "Peygamberlerin ortak mesajı ve Allah'ın birliği.", "The shared message of the prophets and God's oneness."),
    22: ("Hac", "The Pilgrimage", "Hac ibadeti, ihlas ve Allah yolunda çaba.", "The pilgrimage, sincerity and striving in God's cause."),
    23: ("Mü'minler", "The Believers", "Müminlerin nitelikleri ve ahiret bilinci.", "The qualities of believers and consciousness of the Hereafter."),
    24: ("Işık", "The Light", "İffet, aile mahremiyeti ve iftira konusunda uyarılar.", "Chastity, family privacy and warnings against slander."),
    25: ("Furkan", "The Criterion", "Kur'an'ın ölçü oluşu; Rahman'ın kullarının ahlakı.", "The Qur'an as the criterion; the character of the servants of the Merciful."),
    27: ("Karıncalar", "The Ant", "Hz. Süleyman ve Sebe kıssaları; şükür ve ilim.", "Stories of Solomon and Sheba; gratitude and knowledge."),
    28: ("Kıssalar", "The Stories", "Hz. Musa'nın hayatı; güç ve zenginliğin imtihanı.", "The life of Moses; power and wealth as a test."),
    29: ("Örümcek", "The Spider", "İmanın imtihanı ve Allah'a güven.", "The testing of faith and trust in God."),
    30: ("Rum", "The Romans", "Rumların zaferi; tevhidin delilleri ve ahiret.", "The victory of the Romans; signs of God and the Hereafter."),
    31: ("Lokman", "Luqman", "Lokman'ın oğluna öğütleri: şükür, ahlak ve sabır.", "Luqman's advice to his son: gratitude, character and patience."),
    33: ("Birleşik Ordular", "The Combined Forces", "Hendek Savaşı; Peygamber'in ailesi ve ahlakı.", "The Battle of the Trench; the Prophet's household and character."),
    36: ("Yâsîn", "Ya Sin", "Ölümden sonra dirilişin delilleri ve Kur'an'ın mesajı.", "Signs of resurrection and the message of the Qur'an."),
    39: ("Gruplar", "The Groups", "İhlasla kulluk; tövbe ve Allah'ın rahmeti.", "Sincere worship, repentance and God's mercy."),
    40: ("Mü'min", "The Believer", "İmanın gücü; Firavun'a karşı inancın duruşu.", "The strength of faith; a believer's stand against Pharaoh."),
    41: ("Açıklanmış", "Explained in Detail", "Kur'an'ın apaçık oluşu; iyilik ve kötülüğün karşılığı.", "The clarity of the Qur'an; the response to good and evil."),
    47: ("Muhammed", "Muhammad", "Peygamber'e itaat, cihad ve imanın gerekleri.", "Obedience to the Prophet, striving and the demands of faith."),
    48: ("Fetih", "The Victory", "Hudeybiye Antlaşması; sabrın zaferi.", "The Treaty of Hudaybiyyah; victory through patience."),
    49: ("Odalar", "The Rooms", "İslam ahlakı: gıybet, alay ve kardeşlik.", "Islamic manners: backbiting, mockery and brotherhood."),
    55: ("Rahmân", "The Most Merciful", "Allah'ın nimetleri ve rahmetinin tecellileri.", "God's blessings and the signs of His mercy."),
    56: ("Olay", "The Inevitable Event", "Kıyamet ve ahiretteki karşılıklar.", "The Day of Judgment and the rewards of the Hereafter."),
    57: ("Demir", "The Iron", "İnfak, samimiyet ve dünya hayatının gerçeği.", "Charity, sincerity and the reality of worldly life."),
    59: ("Sürgün", "The Exile", "İman, infak ve Allah'ın güzel isimleri.", "Faith, giving and the beautiful names of God."),
    60: ("İmtihan", "The Tested", "Sadakat, dostluk ve adalet ölçüleri.", "Loyalty, friendship and the measures of justice."),
    61: ("Saf", "The Ranks", "İman ile amelin uyumu ve Allah yolunda birlik.", "The unity of word and deed; standing together for God's cause."),
    62: ("Cuma", "The Congregation", "Cuma namazı ve ilmin değeri.", "The Friday prayer and the value of knowledge."),
    63: ("Münafıklar", "The Hypocrites", "İkiyüzlülükten sakınma ve samimiyet.", "Guarding against hypocrisy and striving for sincerity."),
    64: ("Aldanma", "Mutual Disillusion", "İmtihan, sabır ve Allah'a tevekkül.", "Trials, patience and trust in God."),
    65: ("Boşanma", "Divorce", "Aile hukuku ve sıkıntıdan çıkış yolu.", "Family law and the way out of hardship."),
    66: ("Haram Kılma", "The Prohibition", "Aile sorumluluğu, tövbe ve iman.", "Family responsibility, repentance and faith."),
    67: ("Mülk", "The Sovereignty", "Allah'ın mülkü ve ahiret gerçeği.", "God's sovereignty and the reality of the Hereafter."),
    71: ("Nûh", "Noah", "Hz. Nûh'un sabırlı daveti ve inkârcıların sonu.", "Noah's patient call and the end of the deniers."),
    72: ("Cin", "The Jinn", "Cinlerin Kur'an'ı dinleyip iman edişi; tevhid.", "Jinn listening to the Qur'an and embracing faith; God's oneness."),
    73: ("Örtünen", "The Enshrouded", "Gece ibadeti, Kur'an okuma ve sabır.", "Night prayer, reciting the Qur'an and patience."),
    78: ("Haber", "The Tidings", "Kıyamet günü ve Allah'ın kudreti.", "The Day of Judgment and God's power."),
    87: ("Yüce", "The Most High", "Allah'ı tesbih ve ahireti hatırlama.", "Glorifying God and remembering the Hereafter."),
    91: ("Güneş", "The Sun", "Nefsin arınması ve iyilik yolunda çaba.", "Purification of the soul and striving for good."),
    93: ("Kuşluk Vakti", "The Morning Hours", "Ümit, teselli ve Allah'ın lütfu.", "Hope, comfort and God's grace."),
    94: ("Genişletme", "The Relief", "Zorlukla beraber kolaylık vardır.", "With hardship comes ease."),
    97: ("Kadir Gecesi", "The Night of Decree", "Kadir Gecesi'nin değeri ve Kur'an'ın inişi.", "The value of the Night of Decree and the revelation of the Qur'an."),
    103: ("Zaman", "The Declining Day", "Zamanın değeri; iman, amel, hak ve sabır.", "The value of time: faith, good deeds, truth and patience."),
    108: ("Kevser", "The Abundance", "Allah'ın verdiği nimetler ve şükür.", "God's abundant blessings and gratitude."),
    109: ("İnkârcılar", "The Disbelievers", "İnanç özgürlüğü ve tevhidde kararlılık.", "Freedom of belief and firmness in monotheism."),
    110: ("Yardım", "The Divine Support", "Mekke'nin fethi sonrası yardım ve tövbe.", "Divine help and turning to God in repentance."),
    111: ("Alev", "The Palm Fibre", "İnkâr ve zulmün akıbeti.", "The consequence of denial and oppression."),
    112: ("İhlas", "Sincerity", "Tevhidin özü: Allah birdir, eşi ve benzeri yoktur.", "The essence of monotheism: God is One, without equal."),
    113: ("Sabah Aydınlığı", "The Daybreak", "Her türlü kötülükten Allah'a sığınma.", "Seeking God's refuge from every evil."),
    114: ("İnsanlar", "Mankind", "Şeytanın vesvesesinden Allah'a sığınma.", "Seeking God's refuge from the whispers of Satan."),
}


# ---------------------------------------------------------------------------
# 1) Sûreler
# ---------------------------------------------------------------------------
def sureleri_uret() -> list[dict]:
    print("Sûreler getiriliyor...")
    veri = _get_json("https://api.alquran.cloud/v1/surah")["data"]
    sonuc = []
    for s in veri:
        no = s["number"]
        if no not in SURE_KARTLARI:
            continue
        anlam_tr, anlam_en, tema_tr, tema_en = SURE_KARTLARI[no]
        inis = s.get("revelationType", "")
        sonuc.append({
            "no": no,
            "ad_tr": SURE_TR_ADLARI[no],
            "ad_en": s.get("englishName", ""),
            "ad_ar": s.get("name", ""),
            "anlam_tr": anlam_tr,
            "anlam_en": anlam_en,
            "inis_tr": "Mekke" if inis == "Meccan" else "Medine",
            "inis_en": inis or "",
            "ayet": int(s.get("numberOfAyahs", 0)),
            "tema_tr": tema_tr,
            "tema_en": tema_en,
        })
    sonuc.sort(key=lambda x: x["no"])
    _yaz("sureler.json", sonuc)
    return sonuc


# ---------------------------------------------------------------------------
# 2) Ayetler
# ---------------------------------------------------------------------------
# Tek ayetlik, kısa ve öz adaylar (sûre:ayet). Uzun olanlar yayıncı sınırına göre ayıklanır.
AYET_ADAYLARI = [
    "2:152", "2:153", "2:186", "2:197", "2:201", "2:216",
    "3:8", "3:31", "3:139", "3:159", "3:173", "3:185", "3:200",
    "4:59", "4:86", "4:110",
    "5:8", "5:35",
    "6:17", "6:160",
    "7:23", "7:31", "7:55", "7:56", "7:180", "7:199", "7:204",
    "9:51", "9:119",
    "10:57", "10:58",
    "11:90", "11:112",
    "12:87",
    "13:11", "13:28",
    "14:7", "14:41",
    "15:49",
    "16:18", "16:90", "16:97",
    "17:80", "17:110",
    "18:10", "18:46",
    "20:114",
    "21:83", "21:87", "21:89",
    "23:97", "23:98", "23:115",
    "25:63", "25:74",
    "26:83", "26:84",
    "27:19", "27:62",
    "28:24", "28:77",
    "29:45", "29:69",
    "30:21",
    "33:3", "33:41", "33:42", "33:70",
    "35:5", "35:15",
    "36:82",
    "39:10", "39:53",
    "40:60", "40:65",
    "41:30", "41:34",
    "42:11", "42:19",
    "47:7", "47:17",
    "49:10", "49:12", "49:13",
    "51:56",
    "57:4",
    "61:10",
    "64:11",
    "65:3", "65:7",
    "67:2",
    "73:8",
    "87:14",
    "89:27", "89:28",
    "93:5", "93:9", "93:10",
    "94:5", "94:6",
    "95:4",
    "97:1", "97:2", "97:3",
    "99:7", "99:8",
    "103:1", "103:2", "103:3",
    "107:4", "107:5", "107:6",
    "108:1", "108:2", "108:3",
    "109:6",
    "110:1", "110:2", "110:3",
    "112:1", "112:2", "112:3", "112:4",
    "113:1", "113:2", "113:3", "113:4", "113:5",
    "114:1", "114:2", "114:3", "114:4", "114:5", "114:6",
]

# Ayet başına yayıncıdaki sınırlara uyum için üst sınırlar (karakter).
AYET_AR_MAX = 150
AYET_TR_MAX = 165
AYET_EN_MAX = 170

# Kısa yansıma notları (sûre:ayet -> (TR, EN)). Sadece seçilen ayetler için.
AYET_NOTLARI: dict[str, tuple[str, str]] = {
    "2:152": ("Zikir ve şükür, kalbin gıdasıdır.", "Remembrance and gratitude are food for the heart."),
    "2:153": ("Sabır ve namaz, zorlukları aşmanın iki anahtarıdır.", "Patience and prayer are two keys through hardship."),
    "3:8": ("Hidayet, kalbin istikametidir; onu her gün isteyelim.", "Guidance is the heart's steadfastness; ask for it daily."),
    "3:31": ("Peygamber'e uymak, Allah sevgisinin ölçüsüdür.", "Following the Prophet is the measure of loving God."),
    "3:139": ("İman, ümitsizliği yasaklar; güç ve onur verir.", "Faith forbids despair and grants strength and dignity."),
    "3:200": ("Sabır, hazırlık ve Allah'a bağlılık birlikte gerekir.", "Patience, readiness and reliance on God go together."),
    "4:110": ("Tövbe kapısı her zaman açıktır.", "The door of repentance is always open."),
    "5:35": ("Allah'a yakınlaşmanın yolu: takva, vesile ve gayret.", "The path to God: piety, seeking means and striving."),
    "6:17": ("Sıkıntıyı da iyiliği de yalnız Allah verir.", "Only God removes hardship and grants good."),
    "7:23": ("Hata edince hemen Rabbine yönel; O bağışlayandır.", "When you err, turn to your Lord; He is forgiving."),
    "7:31": ("Süslen, ye, iç; ama israf etme.", "Dress well, eat and drink, but do not waste."),
    "7:55": ("Dua, gönülden ve gizlice yapılır.", "Pray to your Lord humbly and privately."),
    "7:199": ("Affet, iyiliği emret, cahili hoş gör.", "Forgive, enjoin what is right, and overlook ignorance."),
    "7:204": ("Kur'an dinlemek, rahmete açılan bir kapıdır.", "Listening to the Qur'an opens the door to mercy."),
    "9:51": ("Teslimiyet: O bizim Mevlamızdır.", "Trust: He is our Protector."),
    "9:119": ("Doğruluk, dostluk; doğrularla beraber ol.", "Be truthful and keep company with the truthful."),
    "10:57": ("Kur'an, kalplerin şifasıdır.", "The Qur'an is a healing for the hearts."),
    "11:90": ("Tövbe ve mağfiret, merhametli Rabbe sığınmaktır.", "Repentance is taking refuge in the Most Merciful."),
    "13:28": ("Kalpler ancak Allah'ı anmakla huzur bulur.", "Hearts find rest only in the remembrance of God."),
    "14:7": ("Şükür, nimeti artırır.", "Gratitude increases blessings."),
    "14:41": ("Anne-baba ve müminler için dua et.", "Pray for your parents and for the believers."),
    "16:18": ("Allah'ın nimetlerini saymakla bitiremeyiz.", "We cannot count the blessings of God."),
    "18:46": ("Kalıcı olan, salih ameldir.", "What endures is righteous deeds."),
    "21:83": ("Hz. Eyyûb gibi: Rabbim, Sana sığındım.", "Like Job: My Lord, I take refuge in You."),
    "21:89": ("Hz. Zekeriyya gibi: Rabbim, beni yalnız bırakma.", "Like Zechariah: My Lord, do not leave me alone."),
    "23:97": ("Şeytanın kışkırtmasından Allah'a sığın.", "Seek refuge in God from Satan's whispers."),
    "25:63": ("Rahman'ın kulları alçakgönüllü yürür.", "The servants of the Merciful walk humbly."),
    "29:69": ("Allah yolunda çaba gösteren, yolu bulur.", "Those who strive for God's sake are guided."),
    "33:3": ("Allah'a güven; O vekil olarak yeter.", "Trust in God; He is sufficient as a Guardian."),
    "33:41": ("Çok zikir, kalbin nurudur.", "Abundant remembrance is the light of the heart."),
    "35:15": ("Biz muhtacız, O müstağnidir.", "We are in need; He is free of all need."),
    "36:82": ("Allah bir işi dileyince 'ol' der, olur.", "When God wills a thing, He says 'Be' and it is."),
    "42:19": ("Rabbin kullarına lütufta bulunandır.", "Your Lord is kind to His servants."),
    "47:7": ("Allah'ın dinine yardım et, O da sana yardım etsin.", "Help God's cause; He will help you."),
    "49:10": ("Müminler kardeştir; aranızı düzeltin.", "Believers are brothers; reconcile between them."),
    "51:56": ("Yaratılışın gayesi kulluktur.", "The purpose of creation is worship."),
    "61:10": ("Kurtuluşun yolu, iman ve gayrettir.", "The path to salvation is faith and striving."),
    "64:11": ("Musibetler Allah'ın izniyledir; iman kalbe huzur verir.", "Trials come by God's leave; faith brings peace."),
    "67:2": ("Hayat, kimin daha güzel amel işleyeceğinin imtihanıdır.", "Life is a test of who does the best deeds."),
    "73:8": ("Rabbinin adını an, yalnız O'na yönel.", "Remember the name of your Lord and turn to Him."),
    "87:14": ("Arınan ve Rabbini anan kurtuluşa erer.", "The purified who remember their Lord succeed."),
    "93:5": ("Rabbin sana verecek, sen de hoşnut olacaksın.", "Your Lord will give you, and you will be pleased."),
    "94:5": ("Zorlukla beraber kolaylık vardır.", "Indeed, with hardship comes ease."),
    "97:3": ("Kadir Gecesi bin aydan hayırlıdır.", "The Night of Decree is better than a thousand months."),
    "99:7": ("Zerre kadar iyilik bile karşılıksız kalmaz.", "Even an atom's weight of good will be seen."),
    "103:3": ("Kurtuluş: iman, salih amel, hak ve sabır.", "Salvation: faith, good deeds, truth and patience."),
    "107:4": ("Namazı gösterişe dönüştürmekten sakın.", "Beware of turning prayer into show."),
    "108:1": ("Kevser, Rabbinden gelen sonsuz hayırdır.", "Al-Kawthar is abundant good from your Lord."),
    "109:6": ("Herkesin inancı kendisine; zorlama yoktur.", "To you your way, to me mine; no compulsion."),
    "112:1": ("O, bir olan Allah'tır.", "He is Allah, the One."),
    "112:4": ("Hiçbir şey O'na denk değildir.", "Nothing is comparable to Him."),
}


def _tum_kuran(edition: str) -> dict[str, tuple[str, dict]]:
    """Kur'an'ın tamamını tek istekle indirir: {sure:ayet -> (metin, sure_bilgisi)}."""
    veri = _get_json(f"https://api.alquran.cloud/v1/quran/{edition}", timeout=120)
    harita: dict[str, tuple[str, dict]] = {}
    for s in veri["data"]["surahs"]:
        for a in s["ayahs"]:
            harita[f'{s["number"]}:{a["numberInSurah"]}'] = (a["text"], s)
    return harita


def yeni_diyanet_meali(sure_no: int, ayet_no: int) -> str | None:
    """Diyanet İşleri Başkanlığı'nın güncel mealini (Diyanet İşleri Meali - Yeni) getirir.

    kuranmeali.com karşılaştırma sayfasındaki `diyanetisleriyeni` bloğundan okunur;
    metin içindeki dipnot işaretleri ([40] gibi) temizlenir. Erişilemezse None döner.
    """
    import html as _html
    import re as _re
    import ssl as _ssl

    url = f"https://www.kuranmeali.com/AyetKarsilastirma.php?sure={sure_no}&ayet={ayet_no}"
    baglam = _ssl.create_default_context()
    baglam.check_hostname = False
    baglam.verify_mode = _ssl.CERT_NONE
    for deneme in range(3):
        try:
            istek = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "tr-TR,tr;q=0.9"})
            with urllib.request.urlopen(istek, timeout=30, context=baglam) as yanit:
                sayfa = yanit.read().decode("utf-8", errors="replace")
            blok = _re.search(r"<div id='diyanetisleriyeni'[^>]*>(.*?)</div></div>", sayfa, _re.S)
            if not blok:
                continue
            span = _re.search(r"<span style='font-size:16px;'>(.*?)</span>", blok.group(1), _re.S)
            if not span:
                continue
            metin = _re.sub(r"<ins[^>]*>.*?</ins>", "", span.group(1), flags=_re.S)
            metin = _re.sub(r"<[^>]+>", "", metin)
            metin = _html.unescape(metin).replace("\r", " ").replace("\n", " ")
            metin = _re.sub(r"\[\d+\]", "", metin)
            metin = _re.sub(r"\s+", " ", metin).strip()
            if metin:
                return metin
        except Exception:  # noqa: BLE001
            time.sleep(1 + deneme)
    return None


def ayetleri_uret() -> list[dict]:
    print("Ayetler getiriliyor (Arapça + İngilizce: alquran.cloud; Türkçe: Diyanet İşleri - Yeni)...")
    ar_harita = _tum_kuran("quran-uthmani")
    tr_yedek = _tum_kuran("tr.diyanet")
    en_harita = _tum_kuran("en.sahih")
    adaylar = []
    for ref in AYET_ADAYLARI:
        if ref not in ar_harita or ref not in en_harita:
            print(f"  bulunamadı: {ref}")
            continue
        sure_no, ayet_no = (int(x) for x in ref.split(":"))
        ar = ar_harita[ref][0].strip()
        tr = yeni_diyanet_meali(sure_no, ayet_no) or tr_yedek.get(ref, ("", {}))[0].strip()
        time.sleep(0.12)
        en = en_harita[ref][0].strip()
        if len(ar) > AYET_AR_MAX or len(tr) > AYET_TR_MAX or len(en) > AYET_EN_MAX:
            continue
        s = ar_harita[ref][1]
        not_tr, not_en = AYET_NOTLARI.get(ref, ("", ""))
        adaylar.append({
            "ref": ref,
            "sure_no": sure_no,
            "ayet_no": ayet_no,
            "sure_tr": SURE_TR_ADLARI[sure_no],
            "sure_en": s.get("englishName", ""),
            "sure_ar": s.get("name", ""),
            "ar": ar,
            "tr": tr,
            "en": en,
            "tr_not": not_tr,
            "en_not": not_en,
        })
    _yaz("ayetler.json", adaylar)
    print(f"  ayet adayı uygun: {len(adaylar)} / {len(AYET_ADAYLARI)}")
    return adaylar


# ---------------------------------------------------------------------------
# 3) Hadisler ve dualar (hadeethenc.com)
# ---------------------------------------------------------------------------
HADEETH_API = "https://hadeethenc.com/api/v1"
IYI_DERECELER = ("sahih", "hasen", "hasan")
IYI_DERECELER_EN = ("authentic", "sahih", "hasan", "good")
KOTU_DERECELER = ("zayıf", "zayif", "mevzu", "münker", "munker", "şaz", "saz", "uydurma", "batıl", "batil")
KOTU_DERECELER_EN = ("weak", "fabricated", "munkar", "da'if", "daif", "rejected", "false")

# hadis: (kategori_id, hedef_adet)
HADIS_KATEGORILERI = [
    (282, 12),  # Övülen Ahlak
    (283, 7),   # Yerilen Ahlak
    (269, 10),  # Rekaik ve Öğütler
    (265, 8),   # Faziletler
    (273, 3),   # Ana-Babaya İyilik
    (278, 4),   # Zikrin Fazileti
    (272, 3),   # Kur'an-ı Kerim'in Faziletleri
    (271, 3),   # Tevhidin Faziletleri
]
HADIS_BASLIK_TR_MAX = 170
HADIS_BASLIK_EN_MAX = 185
HADIS_BASLIK_AR_MAX = 190
DUA_BASLIK_TR_MAX = 172
DUA_BASLIK_EN_MAX = 195
DUA_BASLIK_AR_MAX = 190


def _derece_uygun(metin: str) -> bool:
    k = (metin or "").lower()
    if any(x in k for x in KOTU_DERECELER):
        return False
    return any(x in k for x in IYI_DERECELER)


def _derece_uygun_en(metin: str) -> bool:
    k = (metin or "").lower()
    if any(x in k for x in KOTU_DERECELER_EN):
        return False
    return any(x in k for x in IYI_DERECELER_EN)


def _hadeeth_detay(hid: str, dil: str) -> dict | None:
    try:
        return _get_json(f"{HADEETH_API}/hadeeths/one/?language={dil}&id={hid}", timeout=25)
    except RuntimeError:
        return None


def _hadeeth_listesi(kategori: int, sayfa: int = 1, adet: int = 50) -> list[dict]:
    url = f"{HADEETH_API}/hadeeths/list/?language=tr&category_id={kategori}&page={sayfa}&per_page={adet}"
    try:
        return _get_json(url, timeout=25).get("data", [])
    except RuntimeError as hata:
        print(f"  kategori {kategori} listelenemedi: {hata}")
        return []


def _kayit_topla(hid: str, tr_max: int, en_max: int, ar_max: int) -> dict | None:
    tr = _hadeeth_detay(hid, "tr")
    if not tr or not tr.get("title"):
        return None
    if not _derece_uygun(tr.get("grade", "")):
        return None
    if len(tr["title"]) > tr_max or not (tr.get("attribution") or "").strip():
        return None
    en = _hadeeth_detay(hid, "en")
    ar = _hadeeth_detay(hid, "ar")
    if not en or not ar or not en.get("title") or not ar.get("title"):
        return None
    if not _derece_uygun_en(en.get("grade", "")):
        return None
    if len(en["title"]) > en_max or len(ar["title"]) > ar_max:
        return None
    def temiz(x) -> str:
        return (x or "").replace("\u200c", "").replace("\xad", "").strip()

    return {
        "id": str(hid),
        "tr": temiz(tr["title"]),
        "en": temiz(en["title"]),
        "ar": temiz(ar["title"]),
        "kaynak_tr": temiz(tr.get("attribution")),
        "kaynak_en": temiz(en.get("attribution")),
        "kaynak_ar": temiz(ar.get("attribution")),
        "derece_tr": temiz(tr.get("grade")),
        "derece_en": temiz(en.get("grade")),
        "derece_ar": temiz(ar.get("grade")),
    }


def _serpistir(liste: list[dict], anahtar) -> list[dict]:
    """Aynı gruptan olanları sırayla karıştırır (round-robin) — art arda aynı tema gelmesin."""
    gruplar: dict = {}
    for kayit in liste:
        gruplar.setdefault(anahtar(kayit), []).append(kayit)
    sonuc, sira = [], 0
    while True:
        eklendi = False
        for grup in gruplar.values():
            if sira < len(grup):
                sonuc.append(grup[sira])
                eklendi = True
        if not eklendi:
            return sonuc
        sira += 1


def hadisleri_uret() -> list[dict]:
    print("Hadisler getiriliyor...")
    sonuc, gorulen = [], set()
    for kategori, hedef in HADIS_KATEGORILERI:
        alinan = 0
        for sayfa in (1, 2):
            if alinan >= hedef:
                break
            for h in _hadeeth_listesi(kategori, sayfa=sayfa):
                if alinan >= hedef:
                    break
                hid = str(h.get("id", ""))
                if not hid or hid in gorulen:
                    continue
                baslik = h.get("title") or ""
                if not (45 <= len(baslik) <= HADIS_BASLIK_TR_MAX):
                    continue
                kayit = _kayit_topla(hid, HADIS_BASLIK_TR_MAX, HADIS_BASLIK_EN_MAX, HADIS_BASLIK_AR_MAX)
                if not kayit:
                    continue
                gorulen.add(hid)
                kayit["kategori"] = kategori
                sonuc.append(kayit)
                alinan += 1
                time.sleep(0.05)
            time.sleep(0.2)
        print(f"  kategori {kategori}: {alinan}/{hedef}")
    sonuc = _serpistir(sonuc, lambda x: x.get("kategori"))
    _yaz("hadisler.json", sonuc)
    return sonuc


# Kaynak API'deki metni daha okunur hâliyle değiştirilen kayıtlar (id -> alanlar).
DUA_OZEL = {
    "3596": {
        "tr": "Allahümme innî es'elüke'l-hüdâ ve't-tükâ ve'l-afâfe ve'l-ğınâ. (Allah'ım! Senden hidayet, takva, iffet ve gönül zenginliği dilerim.)",
        "en": "Allahumma inni as'aluka al-huda wa at-tuqa wa al-'afafa wa al-ghina. (O Allah, I ask You for guidance, piety, chastity and self-sufficiency.)",
    },
}

# "Sünnette Gelen Dualar" kategorisinden seçilen, bizzat dua metni olan hadisler.
DUA_HADIS_IDLERI = [
    "2932",  # Dünyada ve ahirette afiyet
    "3142",  # Ey kalpleri evirip çeviren
    "5482",  # Dinimi ıslah eyle
    "5485",  # Dünya ve ahirette afiyet
    "5488",  # Nimetin zevalinden
    "5489",  # Borç ve düşman
    "5329",  # Kötü ahlaktan sana sığınırım
    "5491",  # Ahlakımı güzelleştir
    "6040",  # Dayanılamayacak dertten
    "6072",  # Ateşin fitnesinden
    "6047",  # Alaca hastalığından
    "3596",  # Hidâyet, takvâ, iffet ve gönül zenginliği
]

# Kur'an'dan dua ayetleri (sûre:ayet).
KURAN_DUALARI = [
    "2:127", "2:201", "2:250", "3:53", "3:147", "7:47",
    "17:80", "25:74", "29:30", "37:100", "71:28",
]


def dualari_uret() -> list[dict]:
    print("Dualar getiriliyor...")
    sonuc = []
    istenen = set(DUA_HADIS_IDLERI)
    for h in _hadeeth_listesi(313, sayfa=1, adet=50):  # Sünnette Gelen Dualar
        hid = str(h.get("id", ""))
        if hid not in istenen:
            continue
        kayit = _kayit_topla(hid, DUA_BASLIK_TR_MAX, DUA_BASLIK_EN_MAX, DUA_BASLIK_AR_MAX)
        if not kayit:
            print(f"  dua hadisi uygun değil: {hid}")
            continue
        kayit.update(DUA_OZEL.get(hid, {}))
        kayit["tur"] = "hadis"
        sonuc.append(kayit)
        time.sleep(0.05)
    print("Kur'an duaları getiriliyor...")
    ar_harita = _tum_kuran("quran-uthmani")
    tr_harita = _tum_kuran("tr.diyanet")
    en_harita = _tum_kuran("en.sahih")
    for ref in KURAN_DUALARI:
        if ref not in ar_harita:
            print(f"  bulunamadı: {ref}")
            continue
        sure_no, ayet_no = (int(x) for x in ref.split(":"))
        ar = ar_harita[ref][0].strip()
        tr = yeni_diyanet_meali(sure_no, ayet_no) or tr_harita.get(ref, ("", {}))[0].strip()
        time.sleep(0.12)
        en = en_harita[ref][0].strip()
        s = ar_harita[ref][1]
        sonuc.append({
            "tur": "kuran",
            "id": ref,
            "ref": ref,
            "sure_no": sure_no,
            "ayet_no": ayet_no,
            "sure_tr": SURE_TR_ADLARI[sure_no],
            "sure_en": s.get("englishName", ""),
            "sure_ar": s.get("name", ""),
            "ar": ar,
            "tr": tr,
            "en": en,
        })
    sonuc = _serpistir(sonuc, lambda x: x.get("tur"))
    _yaz("dualar.json", sonuc)
    return sonuc


# ---------------------------------------------------------------------------
# 4) Siyerden bir yaprak (kronolojik, 40 kayıt)
# ---------------------------------------------------------------------------
SIYER = [
    {"tarih": "571", "baslik_tr": "Fil Vakfı ve doğumu", "baslik_en": "The Year of the Elephant and his birth",
     "metin_tr": "Âmine'nin oğlu Muhammed (s.a.v.) 571 yılında Mekke'de dünyaya geldi. Babası Abdullah, o henüz doğmadan vefat etmişti.",
     "metin_en": "Muhammad was born in Mecca in 571 CE. His father Abdullah had passed away before his birth."},
    {"tarih": "571-575", "baslik_tr": "Sütannesi Halîme'nin yanında", "baslik_en": "With his wet nurse Halimah",
     "metin_tr": "Bebekliğinin ilk yıllarını Benî Sa'd yurdunda sütannesi Halîme'nin yanında geçirdi; çocukluğu temiz bir çöl ikliminde geçti.",
     "metin_en": "He spent his early years with his wet nurse Halimah in the desert, growing up in a pure, healthy environment."},
    {"tarih": "577", "baslik_tr": "Annesinin vefatı", "baslik_en": "The passing of his mother",
     "metin_tr": "Annesi Âmine, Medine dönüşünde Ebvâ'da vefat etti. Küçük Muhammed yetim kaldı ve dedesi Abdülmuttalib'in himayesine girdi.",
     "metin_en": "His mother Aminah died at Abwa on the return from Medina. The orphaned boy came under the care of his grandfather Abd al-Muttalib."},
    {"tarih": "579", "baslik_tr": "Dedesinin vefatı, Ebû Tâlib'in himayesi", "baslik_en": "Under the care of Abu Talib",
     "metin_tr": "Dedesi Abdülmuttalib vefat edince amcası Ebû Tâlib onu yanına aldı. Ebû Tâlib, yeğenini ömrü boyunca korudu.",
     "metin_en": "After his grandfather's death, his uncle Abu Talib took him in and protected him for the rest of his life."},
    {"tarih": "Gençlik yılları", "baslik_tr": "Çobanlık ve ticaret", "baslik_en": "Shepherding and trade",
     "metin_tr": "Gençliğinde çobanlık yaptı, amcalarıyla ticaret kervanlarına katıldı. Dürüstlüğü sebebiyle Mekke'de 'el-Emîn' diye anıldı.",
     "metin_en": "He tended sheep and joined trade caravans. His honesty earned him the title al-Amin, the trustworthy, in Mecca."},
    {"tarih": "595", "baslik_tr": "Hz. Hatice ile evliliği", "baslik_en": "His marriage to Khadijah",
     "metin_tr": "Hz. Hatice'nin ticaretini yönetti, sonra onunla evlendi. Yirmi beş yıl süren bu evlilik sadakat ve huzur örneği oldu.",
     "metin_en": "He managed Khadijah's trade and later married her. Their twenty-five-year marriage became a model of loyalty and tranquility."},
    {"tarih": "605", "baslik_tr": "Kâbe'nin onarımı", "baslik_en": "The rebuilding of the Kaaba",
     "metin_tr": "Kâbe onarılırken Hacerülesved'i yerine koyma şerefi onun hakemliğine verildi; anlaşmazlığı adaletle çözdü.",
     "metin_en": "When the Kaaba was rebuilt, he was chosen to place the Black Stone, resolving the dispute with justice."},
    {"tarih": "610", "baslik_tr": "İlk vahiy", "baslik_en": "The first revelation",
     "metin_tr": "Hira Mağarası'nda tefekkür ederken Cebrail (a.s.) 'Oku!' emriyle geldi; Alak Suresi'nin ilk ayetleri indi.",
     "metin_en": "While reflecting in the Cave of Hira, the angel Gabriel came with the command 'Read!' — the first verses of Surah al-Alaq were revealed."},
    {"tarih": "610-613", "baslik_tr": "Gizli davet", "baslik_en": "The secret call",
     "metin_tr": "Üç yıl boyunca yakın çevresini gizlice İslam'a davet etti. Hz. Hatice, Hz. Ebû Bekir, Hz. Ali ve Zeyd bin Hârise ilk iman edenler oldu.",
     "metin_en": "For three years he invited those closest to him privately. Khadijah, Abu Bakr, Ali and Zayd ibn Harithah were among the first believers."},
    {"tarih": "613", "baslik_tr": "Açık davet", "baslik_en": "The public call",
     "metin_tr": "Safa Tepesi'nde Mekkelilere seslendi: Allah'tan başka ilah olmadığını söyledi. Putperestlerin tepkisi sert oldu.",
     "metin_en": "From Mount Safa he called the Meccans to worship the One God. The reaction of the idolaters was harsh."},
    {"tarih": "613-615", "baslik_tr": "İlk Müslümanlara eziyet", "baslik_en": "Persecution of the first Muslims",
     "metin_tr": "İslam'ı kabul eden köleler ve yoksullar ağır işkence gördü. Bilâl-i Habeşî, Sümeyye ve Ammâr bunlardandı.",
     "metin_en": "Enslaved and poor believers faced severe persecution, among them Bilal, Sumayyah and Ammar."},
    {"tarih": "615", "baslik_tr": "Habeşistan'a ilk hicret", "baslik_en": "The first migration to Abyssinia",
     "metin_tr": "Zulüm artınca bir grup Müslüman, adaletli kral Necâşî'nin ülkesi Habeşistan'a hicret etti.",
     "metin_en": "As persecution grew, a group of Muslims migrated to Abyssinia, whose just king Najashi granted them refuge."},
    {"tarih": "616", "baslik_tr": "Habeşistan'a ikinci hicret", "baslik_en": "The second migration to Abyssinia",
     "metin_tr": "Daha kalabalık bir grup Habeşistan'a gitti. Necâşî, Kureyş elçilerinin taleplerini reddedip Müslümanları korudu.",
     "metin_en": "A larger group followed. Najashi rejected the Quraysh envoys and protected the Muslims."},
    {"tarih": "616-619", "baslik_tr": "Boykot yılları", "baslik_en": "The years of boycott",
     "metin_tr": "Müşrikler Müslümanları ve Benî Hâşim'i üç yıl boyunca ekonomik ve sosyal ambargoya tabi tuttu.",
     "metin_en": "The idolaters imposed a three-year social and economic boycott on the Muslims and the Banu Hashim."},
    {"tarih": "619-620", "baslik_tr": "Hüzün Yılı", "baslik_en": "The Year of Sorrow",
     "metin_tr": "Amcası Ebû Tâlib ve eşi Hz. Hatice kısa süre içinde vefat etti. Peygamberimiz bu yıla 'hüzün yılı' dedi.",
     "metin_en": "His uncle Abu Talib and his wife Khadijah passed away in quick succession. The Prophet called it the Year of Sorrow."},
    {"tarih": "620", "baslik_tr": "Tâif yolculuğu", "baslik_en": "The journey to Ta'if",
     "metin_tr": "İslam'ı anlatmak için Tâif'e gitti; taşlandı. Yine de halkı için beddua etmek yerine hidayet diledi.",
     "metin_en": "He went to Ta'if to invite its people to Islam and was stoned. He did not curse them, but prayed for their guidance."},
    {"tarih": "620-621", "baslik_tr": "İsrâ ve Mi'râc", "baslik_en": "The Night Journey and Ascension",
     "metin_tr": "Bir gece Mescid-i Haram'dan Mescid-i Aksâ'ya, oradan göklere yükseltildi. Beş vakit namaz bu gece farz kılındı.",
     "metin_en": "In one night he was taken from Mecca to Jerusalem and then through the heavens. The five daily prayers were made obligatory that night."},
    {"tarih": "621", "baslik_tr": "Birinci Akabe Biatı", "baslik_en": "The first pledge of Aqabah",
     "metin_tr": "Medineli on iki kişi Akabe'de Peygamberimize biat etti; İslam Medine'de yayılmaya başladı.",
     "metin_en": "Twelve people from Medina pledged allegiance at Aqabah; Islam began to spread in Medina."},
    {"tarih": "622", "baslik_tr": "İkinci Akabe Biatı", "baslik_en": "The second pledge of Aqabah",
     "metin_tr": "Yetmiş üç Medineli, Peygamberimizi ve Müslümanları koruma sözü verdi; hicretin yolu açıldı.",
     "metin_en": "Seventy-three Medinans pledged to protect the Prophet and the Muslims, paving the way for the migration."},
    {"tarih": "622", "baslik_tr": "Hicret", "baslik_en": "The Migration (Hijrah)",
     "metin_tr": "Peygamberimiz Hz. Ebû Bekir'le birlikte Mekke'den ayrıldı; Sevr Mağarası'nda saklandıktan sonra Medine'ye ulaştı.",
     "metin_en": "The Prophet left Mecca with Abu Bakr, hid in the Cave of Thawr, and reached Medina."},
    {"tarih": "622", "baslik_tr": "Mescid-i Nebevî", "baslik_en": "The Prophet's Mosque",
     "metin_tr": "Medine'ye varınca ilk iş olarak Mescid-i Nebevî'yi inşa etti; mescidin yanında Suffe eğitim yuvası açıldı.",
     "metin_en": "Upon arriving in Medina he built the Prophet's Mosque, with the Suffa as a place of learning beside it."},
    {"tarih": "622", "baslik_tr": "Medine kardeşliği", "baslik_en": "Brotherhood in Medina",
     "metin_tr": "Muhacirlerle Ensar arasında kardeşlik kuruldu; Ensar, mallarını ve evlerini kardeşleriyle paylaştı.",
     "metin_en": "A bond of brotherhood was established between the Emigrants and the Helpers, who shared their homes and wealth."},
    {"tarih": "622-623", "baslik_tr": "Medine Sözleşmesi", "baslik_en": "The Constitution of Medina",
     "metin_tr": "Müslümanlar, Yahudiler ve diğer Medine halkı arasında ortak yaşamın esaslarını belirleyen bir sözleşme yapıldı.",
     "metin_en": "A pact set out the principles of coexistence among Muslims, Jews and other communities of Medina."},
    {"tarih": "624", "baslik_tr": "Kıble'nin değişmesi", "baslik_en": "The change of the qibla",
     "metin_tr": "Namazda yön, Kudüs'teki Mescid-i Aksâ'dan Mekke'deki Kâbe'ye çevrildi. Bakara Suresi 144. ayet indi.",
     "metin_en": "The direction of prayer changed from Jerusalem to the Kaaba in Mecca; verse 2:144 was revealed."},
    {"tarih": "624", "baslik_tr": "Bedir Savaşı", "baslik_en": "The Battle of Badr",
     "metin_tr": "Müslümanlar, sayıca üç kat üstün Mekke ordusunu Bedir'de yendi. Bu zafer İslam'ın gücünü gösterdi.",
     "metin_en": "The Muslims defeated a Meccan army three times larger at Badr, demonstrating the strength of the young community."},
    {"tarih": "625", "baslik_tr": "Uhud Savaşı", "baslik_en": "The Battle of Uhud",
     "metin_tr": "Uhud'da okçuların yerlerini bırakmasıyla savaşın seyri değişti; Hz. Hamza şehit oldu. Ayetler sabrı öğütledi.",
     "metin_en": "At Uhud the archers' withdrawal changed the course of the battle; Hamzah was martyred. Revelation taught patience."},
    {"tarih": "627", "baslik_tr": "Hendek Savaşı", "baslik_en": "The Battle of the Trench",
     "metin_tr": "Medine'nin çevresine hendek kazıldı. Kuşatma, fırtına ve Allah'ın yardımıyla düşman bozguna uğradı.",
     "metin_en": "A trench was dug around Medina. The siege failed through storm and divine help."},
    {"tarih": "628", "baslik_tr": "Hudeybiye Antlaşması", "baslik_en": "The Treaty of Hudaybiyyah",
     "metin_tr": "Müslümanlar umre için Mekke'ye giderken Mekkelilerle antlaşma yapıldı; antlaşma büyük fetihlere yol açtı.",
     "metin_en": "On the way for Umrah, the Muslims signed a treaty with Mecca; it opened the way to major victories."},
    {"tarih": "628", "baslik_tr": "Hayber'in fethi", "baslik_en": "The conquest of Khaybar",
     "metin_tr": "Hayber kaleleri kuşatıldı ve fethedildi. Bu fetihle Medine çevresindeki düşmanlık büyük ölçüde sona erdi.",
     "metin_en": "The forts of Khaybar were besieged and taken, ending much of the hostility around Medina."},
    {"tarih": "629", "baslik_tr": "Umretü'l-Kazâ", "baslik_en": "The fulfilled Umrah",
     "metin_tr": "Antlaşma gereği Müslümanlar bir yıl sonra Mekke'ye girip umre yaptı; Mekkeliler İslam'ın büyüklüğüne şahit oldu.",
     "metin_en": "A year later the Muslims entered Mecca for Umrah as agreed; the Meccans witnessed the strength of Islam."},
    {"tarih": "629", "baslik_tr": "Mûte Savaşı", "baslik_en": "The Battle of Mu'tah",
     "metin_tr": "Zeyd bin Hârise, Ca'fer bin Ebû Tâlib ve Abdullah bin Revâha Mûte'de şehit düştü; ordu Hâlid bin Velîd ile kurtuldu.",
     "metin_en": "Zayd, Ja'far and Abdullah ibn Rawahah were martyred at Mu'tah; Khalid ibn al-Walid led the army to safety."},
    {"tarih": "630", "baslik_tr": "Mekke'nin fethi", "baslik_en": "The conquest of Mecca",
     "metin_tr": "On bin sahabe ile Mekke'ye girildi. Peygamberimiz genel af ilan etti; Kâbe putlardan temizlendi.",
     "metin_en": "The Prophet entered Mecca with ten thousand companions, declared a general amnesty, and cleansed the Kaaba of idols."},
    {"tarih": "630", "baslik_tr": "Huneyn ve Tâif", "baslik_en": "Hunayn and Ta'if",
     "metin_tr": "Huneyn'de kazanılan zaferin ardından Tâif kuşatıldı. Ganimetler, kalpleri İslam'a ısındırmak için dağıtıldı.",
     "metin_en": "After the victory at Hunayn, Ta'if was besieged. The spoils were distributed to win hearts."},
    {"tarih": "630", "baslik_tr": "Tebük Seferi", "baslik_en": "The expedition to Tabuk",
     "metin_tr": "Bizans'a karşı son büyük sefer düzenlendi. Sıcakta ve kıtlıkta büyük fedakârlık gösterildi.",
     "metin_en": "The last major expedition against Byzantium was undertaken amid heat and scarcity, with great sacrifice."},
    {"tarih": "632", "baslik_tr": "Veda Haccı", "baslik_en": "The Farewell Pilgrimage",
     "metin_tr": "Peygamberimiz yüz binden fazla Müslümana Veda Hutbesi'ni irad etti: can, mal ve namus kutsaldır; hepiniz kardeşsiniz.",
     "metin_en": "The Prophet delivered his Farewell Sermon to over a hundred thousand Muslims: life, property and honor are sacred; all are brothers."},
    {"tarih": "632", "baslik_tr": "Vefatı", "baslik_en": "His passing",
     "metin_tr": "Peygamberimiz 12 Rebîülevvel 11'de (632) Medine'de vefat etti ve Ravza-i Mutahhara'ya defnedildi.",
     "metin_en": "The Prophet passed away in Medina in 632 CE and was buried in the chamber of Aisha."},
    {"tarih": "Ahlak", "baslik_tr": "Güzel ahlakı", "baslik_en": "His noble character",
     "metin_tr": "Peygamberimiz hiç kimseyi küçümsemez, kötülüğe iyilikle karşılık verirdi. Hz. Aişe: 'Onun ahlakı Kur'an idi' dedi.",
     "metin_en": "He never looked down on anyone and answered evil with good. Aisha said: 'His character was the Qur'an.'"},
    {"tarih": "Aile", "baslik_tr": "Çocuklara ve ailesine şefkati", "baslik_en": "His tenderness to family and children",
     "metin_tr": "Torunları Hz. Hasan ve Hüseyin'i omuzlarında taşır, çocuklara selam verirdi. Ailesine karşı daima nazikti.",
     "metin_en": "He carried his grandsons Hasan and Husayn on his shoulders and greeted children. He was always gentle with his family."},
    {"tarih": "Ahlak", "baslik_tr": "Adaleti ve affediciliği", "baslik_en": "His justice and forgiveness",
     "metin_tr": "Mekke fethinde kendisine yıllarca eziyet edenleri affetti. Haksızlık karşısında ise kimsenin tarafını tutmazdı.",
     "metin_en": "At the conquest of Mecca he forgave those who had persecuted him for years, yet never sided with injustice."},
    {"tarih": "Ahlak", "baslik_tr": "Komşuluk ve hayvan hakları", "baslik_en": "Neighbors and animal rights",
     "metin_tr": "Komşuyu korumayı, hayvanlara merhameti ve ağaç dikmeyi öğütledi. 'Komşusu açken tok yatan bizden değildir' buyurdu.",
     "metin_en": "He taught protecting neighbors, mercy to animals and planting trees: 'He who sleeps full while his neighbor is hungry is not one of us.'"},
]


# ---------------------------------------------------------------------------
# 5) Günün dinî bilgisi (40 kayıt; kaynak: Diyanet İslam İlmihali ve Kur'an)
# ---------------------------------------------------------------------------
DINI_BILGILER = [
    {"baslik_tr": "İmanın şartları", "baslik_en": "The pillars of faith",
     "metin_tr": "Allah'a, meleklerine, kitaplarına, peygamberlerine, ahiret gününe ve kadere inanmaktır.",
     "metin_en": "Belief in Allah, His angels, His books, His messengers, the Last Day and divine decree."},
    {"baslik_tr": "İslam'ın şartları", "baslik_en": "The pillars of Islam",
     "metin_tr": "Kelime-i şehadet getirmek, namaz kılmak, zekât vermek, oruç tutmak ve hacca gitmektir.",
     "metin_en": "Testifying faith, performing prayer, giving zakat, fasting and making pilgrimage."},
    {"baslik_tr": "Kelime-i Şehadet", "baslik_en": "The testimony of faith",
     "metin_tr": "Allah'tan başka ilah olmadığına ve Muhammed'in O'nun kulu ve elçisi olduğuna inanıp bunu sözle ifade etmektir. İslam'a girişin ilk adımıdır.",
     "metin_en": "Testifying that there is no god but Allah and that Muhammad is His servant and messenger — the first step into Islam."},
    {"baslik_tr": "Abdestin farzları", "baslik_en": "The obligatory acts of wudu",
     "metin_tr": "Hanefî mezhebine göre dörttür: yüzü yıkamak, kolları yıkamak, başı mesh etmek, ayakları yıkamak.",
     "metin_en": "In the Hanafi school there are four: washing the face, arms and feet, and wiping the head."},
    {"baslik_tr": "Abdesti bozan haller", "baslik_en": "What breaks wudu",
     "metin_tr": "Tuvalet ihtiyacını gidermek, yellenmek, önden veya arkadan kan ya da akıntı gelmesi, uyumak ve bayılmak.",
     "metin_en": "Using the toilet, passing wind, discharge of blood or fluid, falling asleep, and fainting."},
    {"baslik_tr": "Gusül abdesti", "baslik_en": "Ritual bath (ghusl)",
     "metin_tr": "Cünüplük, hayız ve nifas hâli sona erince bütün vücudu yıkamak farzdır.",
     "metin_en": "After major ritual impurity, menstruation or postnatal bleeding, washing the whole body is obligatory."},
    {"baslik_tr": "Teyemmüm", "baslik_en": "Tayammum",
     "metin_tr": "Su bulunamadığında veya kullanılamadığında temiz toprağa elleri vurup yüzü ve kolları meshetmektir.",
     "metin_en": "When water is unavailable or unusable, striking clean earth and wiping the face and arms."},
    {"baslik_tr": "Namazın şartları", "baslik_en": "The conditions of prayer",
     "metin_tr": "Hadesten ve necasetten temizlik, avret yerini örtmek, kıbleye dönmek, vakit ve niyettir.",
     "metin_en": "Purity from major and minor impurity, covering the body, facing the qibla, the proper time and intention."},
    {"baslik_tr": "Namazın rükünleri", "baslik_en": "The pillars of prayer",
     "metin_tr": "İftitah tekbiri, kıyam, kıraat, rükû, secde ve son oturuştur.",
     "metin_en": "The opening takbir, standing, recitation, bowing, prostration and the final sitting."},
    {"baslik_tr": "Beş vakit namaz", "baslik_en": "The five daily prayers",
     "metin_tr": "Sabah, öğle, ikindi, akşam ve yatsıdır; her biri kendi vaktinde kılınır.",
     "metin_en": "Dawn, noon, afternoon, sunset and night; each is performed within its own time."},
    {"baslik_tr": "Sehiv secdesi", "baslik_en": "The prostration of forgetfulness",
     "metin_tr": "Namazda yanılarak eksiklik olursa son oturuşta selâm verildikten sonra iki secde yapılır ve selâmla namaz tamamlanır.",
     "metin_en": "If one forgets part of the prayer: after the final sitting, give salam, perform two prostrations, then complete with salam."},
    {"baslik_tr": "Cemaatle namaz", "baslik_en": "Praying in congregation",
     "metin_tr": "Tek başına kılınandan yirmi yedi derece daha faziletlidir.",
     "metin_en": "It is twenty-seven times more virtuous than praying alone."},
    {"baslik_tr": "Cuma namazı", "baslik_en": "The Friday prayer",
     "metin_tr": "Akıl-bâliğ, erkek, mukim ve sağlıklı Müslümanlara farzdır; öğle namazının yerine kılınır.",
     "metin_en": "It is obligatory for sane, adult, resident and healthy Muslim men, and replaces the noon prayer."},
    {"baslik_tr": "Terâvih namazı", "baslik_en": "The Tarawih prayer",
     "metin_tr": "Ramazan ayında yatsı namazından sonra kılınan sünnet namazıdır; Hanefî geleneğinde yirmi rekâttır.",
     "metin_en": "A voluntary prayer after the night prayer in Ramadan; twenty rak'ahs in Hanafi practice."},
    {"baslik_tr": "Bayram namazı", "baslik_en": "The Eid prayer",
     "metin_tr": "Ramazan ve Kurban Bayramı'nda kılınan iki rekâtlık namazdır; Hanefî mezhebinde vaciptir.",
     "metin_en": "A two-rak'ah prayer on Eid al-Fitr and Eid al-Adha; wajib in the Hanafi school."},
    {"baslik_tr": "Orucun farzı", "baslik_en": "The obligation of fasting",
     "metin_tr": "İmsaktan güneş batıncaya kadar yeme-içme ve orucu bozan şeylerden uzak durmak ve niyet etmektir.",
     "metin_en": "Abstaining from food, drink and invalidators from dawn until sunset, with the intention."},
    {"baslik_tr": "Orucu bozan şeyler", "baslik_en": "What breaks the fast",
     "metin_tr": "Bilerek yiyip içmek, cinsel ilişki ve orucu bozduğu bilinen şeyleri kasten yapmak.",
     "metin_en": "Deliberately eating or drinking, sexual intercourse, and knowingly doing what invalidates the fast."},
    {"baslik_tr": "Unutarak yemek", "baslik_en": "Eating by mistake",
     "metin_tr": "Oruçluyken unutarak yiyip içen kişinin orucu bozulmaz; Peygamberimiz bunu Allah'ın ikramı olarak bildirmiştir.",
     "metin_en": "One who eats or drinks forgetfully does not break the fast; the Prophet called it a gift from Allah."},
    {"baslik_tr": "Kaza ve fidye", "baslik_en": "Making up missed fasts",
     "metin_tr": "Bozulan oruçların yerine gününe gün kaza tutulur; iyileşmesi mümkün olmayan hastalar fidye verir.",
     "metin_en": "Missed fasts are made up one day for each; the chronically ill give fidya instead."},
    {"baslik_tr": "Zekât", "baslik_en": "Zakat",
     "metin_tr": "Nisab miktarı mala sahip olan Müslümanın her yıl kırkta birini ihtiyaç sahiplerine vermesidir.",
     "metin_en": "Giving one-fortieth of one's qualifying wealth to those in need each year."},
    {"baslik_tr": "Zekâtın nisabı", "baslik_en": "The minimum threshold for zakat",
     "metin_tr": "Altında 80,18 gram, gümüşte 561 gram ve üzeri malı bir yıl elinde tutan kişiye farz olur.",
     "metin_en": "It becomes due on wealth held for a year: 80.18 grams of gold or 561 grams of silver or their equivalent."},
    {"baslik_tr": "Zekât kimlere verilir?", "baslik_en": "Who receives zakat?",
     "metin_tr": "Fakirlere, yoksullara, borçlulara, yolda kalmışlara, zekât memurlarına ve Allah yolundakilere verilir.",
     "metin_en": "To the poor, the needy, debtors, stranded travelers, zakat collectors and those in God's cause."},
    {"baslik_tr": "Fitre", "baslik_en": "Zakat al-Fitr",
     "metin_tr": "Ramazan Bayramı namazından önce her Müslümanın kendisi ve bakmakla yükümlü oldukları için bir günlük yiyecek kadar vermesidir.",
     "metin_en": "Given before the Eid prayer: one day's food for oneself and for each dependent."},
    {"baslik_tr": "Hac", "baslik_en": "Hajj",
     "metin_tr": "Ömründe bir kez olmak üzere akıl-bâliğ ve maddi-manevi imkânı olan Müslümanlara farzdır.",
     "metin_en": "Obligatory once in a lifetime for sane, adult Muslims who have the means and ability."},
    {"baslik_tr": "Umre", "baslik_en": "Umrah",
     "metin_tr": "İhrama girip Kâbe'yi tavaf etmek ve Safâ ile Merve arasında sa'y yapmaktır; Hanefî'de ömürde bir kez vaciptir.",
     "metin_en": "Entering ihram, circling the Kaaba and walking between Safa and Marwah; wajib once in life in Hanafi fiqh."},
    {"baslik_tr": "Kurban", "baslik_en": "The sacrifice (Qurbani)",
     "metin_tr": "Belirli mal varlığına sahip akıl-bâliğ Müslümanlara Kurban Bayramı'nda vaciptir.",
     "metin_en": "Wajib on Eid al-Adha for sane, adult Muslims who own the minimum qualifying wealth."},
    {"baslik_tr": "Kurban eti", "baslik_en": "Distributing the sacrifice",
     "metin_tr": "Üçe ayrılır: bir kısmı eve, bir kısmı komşu ve dostlara, bir kısmı da yoksullara dağıtılır.",
     "metin_en": "It is divided into three: for the household, for neighbors and friends, and for the poor."},
    {"baslik_tr": "Yemin kefareti", "baslik_en": "Expiation for an oath",
     "metin_tr": "Yeminini bozan kişi on yoksulu doyurur ya da giydirir; buna gücü yetmezse üç gün oruç tutar.",
     "metin_en": "Whoever breaks an oath feeds or clothes ten needy people; if unable, he fasts three days."},
    {"baslik_tr": "Adak", "baslik_en": "Vows (Nadhr)",
     "metin_tr": "Kişinin kendi iradesiyle bir ibadeti yapmayı üstlenmesidir; şartları oluşunca yerine getirilir.",
     "metin_en": "A self-imposed commitment to an act of worship; it must be fulfilled once its conditions are met."},
    {"baslik_tr": "Tövbe", "baslik_en": "Repentance",
     "metin_tr": "Günahtan vazgeçip pişmanlık duymak ve bir daha yapmamaya karar vermektir; Allah tövbeleri kabul eder.",
     "metin_en": "Leaving sin, feeling remorse and resolving not to return to it; Allah accepts repentance."},
    {"baslik_tr": "Gıybet", "baslik_en": "Backbiting",
     "metin_tr": "Bir kişinin arkasından hoşlanmayacağı şekilde konuşmaktır; Kur'an bunu kardeş eti yemeye benzetir (Hucurât 49:12).",
     "metin_en": "Speaking of someone in their absence in a way they dislike; the Qur'an compares it to eating a brother's flesh (49:12)."},
    {"baslik_tr": "Anne-baba hakkı", "baslik_en": "The rights of parents",
     "metin_tr": "Onlara iyilik yapmak, 'öf' bile dememek Kur'an'ın emridir (İsrâ 17:23).",
     "metin_en": "Kindness to them, not even saying 'ugh', is a Quranic command (17:23)."},
    {"baslik_tr": "Komşuluk hakkı", "baslik_en": "The rights of neighbors",
     "metin_tr": "Peygamberimiz komşuya iyilik yapmayı ve komşusu açken tok yatmamayı öğütlemiştir.",
     "metin_en": "The Prophet taught kindness to neighbors and that one who sleeps full while his neighbor is hungry is not of us."},
    {"baslik_tr": "Selâm vermek", "baslik_en": "Giving salam",
     "metin_tr": "Sünnettir; alınan selâmı almak ise farzdır. Selâm, Müslümanlar arasındaki sevgiyi artırır.",
     "metin_en": "It is a sunnah, and returning it is obligatory; salam increases love between Muslims."},
    {"baslik_tr": "Yalan söylemek", "baslik_en": "Telling lies",
     "metin_tr": "Büyük günahlardandır; münafıklığın alametlerinden biridir.",
     "metin_en": "It is a major sin and one of the signs of hypocrisy."},
    {"baslik_tr": "Helâl kazanç", "baslik_en": "Lawful earnings",
     "metin_tr": "Müslümanın kazancının helâl yoldan olması gerekir; hile, faiz ve gasp ile kazanılan mal haramdır.",
     "metin_en": "A Muslim's earnings must be lawful; wealth gained by deceit, interest or usurpation is forbidden."},
    {"baslik_tr": "Faiz", "baslik_en": "Interest (Riba)",
     "metin_tr": "Kur'an'da açıkça yasaklanmıştır (Bakara 2:275). Borç verirken fazlalık istemek faizdir.",
     "metin_en": "Explicitly forbidden in the Qur'an (2:275). Asking for an excess on a loan is riba."},
    {"baslik_tr": "İsraf", "baslik_en": "Extravagance",
     "metin_tr": "Malı saçıp savurmaktır; israf edenlerin şeytanın kardeşleri olduğu bildirilir (İsrâ 17:27).",
     "metin_en": "Wasting wealth; the extravagant are described as brothers of Satan (17:27)."},
    {"baslik_tr": "Zikir", "baslik_en": "Remembrance of Allah",
     "metin_tr": "Kalbi Allah'ı anmakla meşgul etmek huzurun kaynağıdır: 'Kalpler ancak Allah'ı anmakla huzur bulur' (Ra'd 13:28).",
     "metin_en": "Keeping the heart busy with the remembrance of Allah brings peace: 'Hearts find rest only in the remembrance of Allah' (13:28)."},
    {"baslik_tr": "Salavat", "baslik_en": "Salawat on the Prophet",
     "metin_tr": "Peygamberimize salât ve selâm getirmek, onun şefaatine vesile olacak en güzel amellerdendir.",
     "metin_en": "Sending blessings and peace upon the Prophet is among the best acts that earn his intercession."},
]



def statikleri_yaz() -> None:
    _yaz("siyer.json", SIYER)
    _yaz("dini_bilgiler.json", DINI_BILGILER)


def main() -> None:
    import sys
    CIKTI.mkdir(exist_ok=True)
    adimlar = set(sys.argv[1:])
    hepsi = not adimlar
    if hepsi or "sure" in adimlar:
        sureleri_uret()
    if hepsi or "ayet" in adimlar:
        ayetleri_uret()
    if hepsi or "hadis" in adimlar:
        hadisleri_uret()
    if hepsi or "dua" in adimlar:
        dualari_uret()
    if hepsi or "statik" in adimlar:
        statikleri_yaz()


if __name__ == "__main__":
    main()
