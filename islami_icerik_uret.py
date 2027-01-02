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
            harita[f'{s["number"]}:{a["numberInSurah"]}'] = (a["text"].replace("\ufeff", ""), s)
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


def ayetleri_uret(hedef: int = 80) -> list[dict]:
    """Üç dilin tamamı (Arapça + Türkçe + İngilizce) TEK tweet metnine sığan ayetleri seçer."""
    import islami_x as ix

    print("Ayetler getiriliyor (Arapça + İngilizce: alquran.cloud; Türkçe: Diyanet İşleri - Yeni)...")
    ar_harita = _tum_kuran("quran-uthmani")
    tr_yedek = _tum_kuran("tr.diyanet")
    en_harita = _tum_kuran("en.sahih")

    def aday(ref: str) -> dict:
        sure_no, ayet_no = (int(x) for x in ref.split(":"))
        s = ar_harita[ref][1]
        return {
            "ref": ref, "sure_no": sure_no, "ayet_no": ayet_no,
            "sure_tr": SURE_TR_ADLARI[sure_no], "sure_en": s.get("englishName", ""),
            "sure_ar": s.get("name", ""),
            "ar": ar_harita[ref][0].strip(), "tr": "", "en": en_harita[ref][0].strip(),
            "tr_not": "", "en_not": "",
        }

    def t1_sigiyor(c: dict) -> bool:
        t1 = (f"📖 GÜNÜN AYETİ\n\n﴿{c['ar']}﴾\n{c['tr']}\n🇬🇧 {c['en']}\n"
              f"— {c['sure_tr']} {c['ayet_no']}. ayet\n{ix.ETIKET_METNI['ayet']}")
        return ix.x_sigiyor(t1, 278)

    # Önce bilinen adaylar, sonra tüm Kur'an'dan kısa ayetler (mushaf sırası)
    sirali = sorted(ar_harita.keys(), key=lambda r: tuple(int(x) for x in r.split(":")))
    ek = []
    for ref in sirali:
        if ref in AYET_ADAYLARI:
            continue
        c = aday(ref)
        # Türkçe meale en az 30 karakter yer kalmalı (kaba ön eleme)
        taban = (len("📖 GÜNÜN AYETİ\n\n") + 2 + len(c["ar"]) + 2 + 1 + 4 + len(c["en"]) + 1 + 2
                 + len(f"— {c['sure_tr']} {c['ayet_no']}. ayet") + 1 + ix.x_uzunluk(ix.ETIKET_METNI["ayet"]))
        if 278 - taban >= 30:
            ek.append(ref)

    adaylar, sure_sayac, denenen = [], {}, 0
    for ref in [r for r in AYET_ADAYLARI if r in ar_harita] + ek:
        if len(adaylar) >= hedef:
            break
        c = aday(ref)
        if sure_sayac.get(c["sure_no"], 0) >= 2:
            continue
        c["tr"] = yeni_diyanet_meali(c["sure_no"], c["ayet_no"]) or tr_yedek.get(ref, ("", {}))[0].strip()
        time.sleep(0.08)
        denenen += 1
        # Muqatta'at (Elif Lâm Mîm vb.) ve birden çok ayeti kapsayan "2,3,4." önekli mealleri atla
        if len(c["tr"]) < 25 or c["tr"][:1].isdigit() or "]" in c["tr"]:
            continue
        if not c["tr"] or not t1_sigiyor(c):
            continue
        adaylar.append(c)
        sure_sayac[c["sure_no"]] = sure_sayac.get(c["sure_no"], 0) + 1

    adaylar.sort(key=lambda x: (x["sure_no"], x["ayet_no"]))
    _yaz("ayetler.json", adaylar)
    print(f"  üç dili de tweet metnine sığan ayet: {len(adaylar)} (denenen {denenen})")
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


def _kayit_topla2(hid: str) -> dict | None:
    """Uzunluk sınırı koymadan hadis/dua detaylarını toplar (derece + kaynak kontrolü)."""
    tr = _hadeeth_detay(hid, "tr")
    if not tr or not tr.get("title") or not _derece_uygun(tr.get("grade", "")):
        return None
    if not (tr.get("attribution") or "").strip():
        return None
    en = _hadeeth_detay(hid, "en")
    ar = _hadeeth_detay(hid, "ar")
    if not en or not ar or not en.get("title") or not ar.get("title"):
        return None
    if not _derece_uygun_en(en.get("grade", "")):
        return None

    def temiz(x) -> str:
        return (x or "").replace("\u200c", "").replace("\xad", "").strip()

    return {
        "id": str(hid),
        "tr": temiz(tr["title"]), "en": temiz(en["title"]), "ar": temiz(ar["title"]),
        "kaynak_tr": temiz(tr.get("attribution")), "kaynak_en": temiz(en.get("attribution")),
        "kaynak_ar": temiz(ar.get("attribution")),
        "derece_tr": temiz(tr.get("grade")), "derece_en": temiz(en.get("grade")),
        "derece_ar": temiz(ar.get("grade")),
    }


def _t1_soz_sigiyor(ix, slot: str, kayit: dict) -> bool:
    """Dua/hadis kaydının caption'ı üç dili (Arapça + TR + EN) tek tweet'e sığdırıyor mu?"""
    cap = (ix.hadis_caption if slot == "hadis" else ix.dua_caption)(kayit)
    return ("«" in cap or "﴿" in cap) and ix.x_sigiyor(cap, 278) and not ix.caption_dogrula(cap)


HADIS_KATEGORI_SIRASI = [282, 283, 269, 265, 273, 278, 272, 271, 266, 267]


def hadisleri_uret(hedef: int = 40) -> list[dict]:
    """Üç dili de tweet metnine sığan kısa hadisleri seçer (her gönderide Arapça + TR + EN)."""
    import islami_x as ix

    print("Hadisler getiriliyor (üç dile sığan kısa hadisler)...")
    sonuc, gorulen = [], set()
    for kategori in HADIS_KATEGORI_SIRASI:
        if len(sonuc) >= hedef:
            break
        alinan = 0
        for sayfa in (1, 2, 3):
            if len(sonuc) >= hedef or alinan >= 9:
                break
            for h in _hadeeth_listesi(kategori, sayfa=sayfa):
                if len(sonuc) >= hedef or alinan >= 9:
                    break
                hid = str(h.get("id", ""))
                if not hid or hid in gorulen:
                    continue
                baslik = h.get("title") or ""
                if not (10 <= len(baslik) <= 110):
                    continue
                kayit = _kayit_topla2(hid)
                if not kayit:
                    continue
                gorulen.add(hid)
                if not _t1_soz_sigiyor(ix, "hadis", kayit):
                    time.sleep(0.03)
                    continue
                kayit["kategori"] = kategori
                sonuc.append(kayit)
                alinan += 1
                time.sleep(0.03)
            time.sleep(0.12)
        print(f"  kategori {kategori}: {alinan} | toplam {len(sonuc)}")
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

# Kur'an'dan dua ayetleri (sûre:ayet) — üç dile sığanlar seçilir.
KURAN_DUALARI = [
    "2:127", "2:201", "2:250", "3:53", "3:147", "7:47", "17:80", "25:74",
    "29:30", "37:100", "71:28", "18:10", "21:89", "23:109",
    "20:25", "23:97", "23:98", "26:83", "10:10", "60:5", "66:11",
]


# Üç dili de tweet metnine sığan, bizzat dua metni olan hadisler (313: Sünnette Gelen Dualar)
DUA_HADIS_IDLERI = ["5482", "5485"]

# Elle seçilmiş kısa dualar (üç dile de tek tweet'e sığan, yaygın bilinen dualar).
OZEL_DUALAR = [
    # --- Kur'an'dan dua bölümleri (ayet numarasıyla) ---
    {"tur": "kuran", "id": "20:114", "ref": "20:114", "sure_no": 20, "ayet_no": 114,
     "sure_tr": "Tâhâ", "sure_en": "Ta-Ha", "sure_ar": "", "ar": "رَبِّ زِدْنِي عِلْمًا",
     "tr": "Rabbim! İlmimi artır.", "en": "My Lord, increase me in knowledge."},
    {"tur": "kuran", "id": "20:25", "ref": "20:25", "sure_no": 20, "ayet_no": 25,
     "sure_tr": "Tâhâ", "sure_en": "Ta-Ha", "sure_ar": "",
     "ar": "رَبِّ اشْرَحْ لِي صَدْرِي وَيَسِّرْ لِي أَمْرِي",
     "tr": "Rabbim! Gönlüme genişlik ver, işimi kolaylaştır.",
     "en": "My Lord, expand for me my chest and ease for me my task."},
    {"tur": "kuran", "id": "3:173", "ref": "3:173", "sure_no": 3, "ayet_no": 173,
     "sure_tr": "Âl-i İmrân", "sure_en": "Ali 'Imran", "sure_ar": "",
     "ar": "حَسْبُنَا اللَّهُ وَنِعْمَ الْوَكِيلُ",
     "tr": "Allah bize yeter; O ne güzel vekildir!",
     "en": "Allah is sufficient for us, and He is the best Disposer of affairs."},
    {"tur": "kuran", "id": "2:127", "ref": "2:127", "sure_no": 2, "ayet_no": 127,
     "sure_tr": "Bakara", "sure_en": "Al-Baqara", "sure_ar": "",
     "ar": "رَبَّنَا تَقَبَّلْ مِنَّا إِنَّكَ أَنْتَ السَّمِيعُ الْعَلِيمُ",
     "tr": "Rabbimiz! Bizden kabul buyur; şüphesiz Sen işitensin, bilensin.",
     "en": "Our Lord, accept from us; indeed You are the Hearing, the Knowing."},
    {"tur": "kuran", "id": "71:28", "ref": "71:28", "sure_no": 71, "ayet_no": 28,
     "sure_tr": "Nûh", "sure_en": "Nuh", "sure_ar": "",
     "ar": "رَبِّ اغْفِرْ لِي وَلِوَالِدَيَّ وَلِلْمُؤْمِنِينَ",
     "tr": "Rabbim! Beni, anne-babamı ve müminleri bağışla.",
     "en": "My Lord, forgive me, my parents and the believers."},
    {"tur": "kuran", "id": "59:10", "ref": "59:10", "sure_no": 59, "ayet_no": 10,
     "sure_tr": "Haşr", "sure_en": "Al-Hashr", "sure_ar": "",
     "ar": "رَبَّنَا اغْفِرْ لَنَا وَلِإِخْوَانِنَا الَّذِينَ سَبَقُونَا بِالْإِيمَانِ",
     "tr": "Rabbimiz! Bizi ve bizden önce iman etmiş kardeşlerimizi bağışla.",
     "en": "Our Lord, forgive us and our brothers who preceded us in faith."},
    {"tur": "kuran", "id": "23:97", "ref": "23:97", "sure_no": 23, "ayet_no": 97,
     "sure_tr": "Mü'minûn", "sure_en": "Al-Mu'minun", "sure_ar": "",
     "ar": "رَبِّ أَعُوذُ بِكَ مِنْ هَمَزَاتِ الشَّيَاطِينِ",
     "tr": "Rabbim! Şeytanların vesveselerinden Sana sığınırım.",
     "en": "My Lord, I seek refuge in You from the incitements of the devils."},
    {"tur": "kuran", "id": "2:286", "ref": "2:286", "sure_no": 2, "ayet_no": 286,
     "sure_tr": "Bakara", "sure_en": "Al-Baqara", "sure_ar": "",
     "ar": "رَبَّنَا لَا تُؤَاخِذْنَا إِنْ نَسِينَا أَوْ أَخْطَأْنَا",
     "tr": "Rabbimiz! Unutur veya yanılırsak bizi sorumlu tutma.",
     "en": "Our Lord, do not hold us accountable if we forget or err."},
    # --- Hadislerden kısa dualar ---
    {"tur": "hadis", "id": "ozel-3596", "ar": "اللَّهُمَّ إِنِّي أَسْأَلُكَ الْهُدَى وَالتُّقَى وَالْعَفَافَ وَالْغِنَى",
     "tr": "Allah'ım! Senden hidayet, takva, iffet ve gönül zenginliği dilerim.",
     "en": "O Allah, I ask You for guidance, piety, chastity and self-sufficiency.",
     "kaynak_tr": "Müslim", "kaynak_en": "Muslim", "derece_tr": "Sahih", "derece_en": "Sahih"},
    {"tur": "hadis", "id": "ozel-afv", "ar": "اللَّهُمَّ إِنَّكَ عَفُوٌّ كَرِيمٌ تُحِبُّ الْعَفْوَ فَاعْفُ عَنِّي",
     "tr": "Allah'ım! Sen affedicisin, affetmeyi seversin; beni de affet.",
     "en": "O Allah, You are Pardoning and love to pardon; so pardon me.",
     "kaynak_tr": "Tirmizî", "kaynak_en": "Tirmidhi", "derece_tr": "Sahih", "derece_en": "Sahih"},
    {"tur": "hadis", "id": "ozel-istigfar", "ar": "أَسْتَغْفِرُ اللَّهَ وَأَتُوبُ إِلَيْهِ",
     "tr": "Allah'tan bağışlanma diler, O'na tövbe ederim.",
     "en": "I seek Allah's forgiveness and turn to Him in repentance.",
     "kaynak_tr": "Buhârî", "kaynak_en": "Bukhari", "derece_tr": "Sahih", "derece_en": "Sahih"},
    {"tur": "hadis", "id": "ozel-salavat", "ar": "اللَّهُمَّ صَلِّ عَلَى مُحَمَّدٍ وَعَلَى آلِ مُحَمَّدٍ",
     "tr": "Allah'ım! Muhammed'e ve onun ailesine rahmet et.",
     "en": "O Allah, send blessings upon Muhammad and his family.",
     "kaynak_tr": "Buhârî", "kaynak_en": "Bukhari", "derece_tr": "Sahih", "derece_en": "Sahih"},
]



def dualari_uret(hedef: int = 20) -> list[dict]:
    """Üç dili de (Arapça + Türkçe + İngilizce) tweet metnine sığan kısa duaları seçer."""
    import islami_x as ix

    print("Dualar getiriliyor (üç dile sığan kısa dualar)...")
    sonuc = []
    istenen = set(DUA_HADIS_IDLERI)
    for h in _hadeeth_listesi(313, sayfa=1, adet=50):  # Sünnette Gelen Dualar
        hid = str(h.get("id", ""))
        if hid not in istenen:
            continue
        kayit = _kayit_topla2(hid)
        if not kayit:
            print(f"  dua hadisi uygun değil: {hid}")
            continue
        kayit.update(DUA_OZEL.get(hid, {}))
        if not _t1_soz_sigiyor(ix, "dua", kayit):
            print(f"  (üç dile sığmadı, atlandı: {hid})")
            continue
        kayit["tur"] = "hadis"
        kayit["kategori"] = 313
        sonuc.append(kayit)

    print("Kur'an duaları getiriliyor...")
    ar_harita = _tum_kuran("quran-uthmani")
    tr_harita = _tum_kuran("tr.diyanet")
    en_harita = _tum_kuran("en.sahih")
    for ref in KURAN_DUALARI:
        if ref not in ar_harita or ref not in en_harita:
            print(f"  bulunamadı: {ref}")
            continue
        sure_no, ayet_no = (int(x) for x in ref.split(":"))
        s = ar_harita[ref][1]
        tr = yeni_diyanet_meali(sure_no, ayet_no) or tr_harita.get(ref, ("", {}))[0].strip()
        time.sleep(0.08)
        kayit = {
            "tur": "kuran", "id": ref, "ref": ref, "sure_no": sure_no, "ayet_no": ayet_no,
            "sure_tr": SURE_TR_ADLARI[sure_no], "sure_en": s.get("englishName", ""),
            "sure_ar": s.get("name", ""), "ar": ar_harita[ref][0].strip(), "tr": tr,
            "en": en_harita[ref][0].strip(),
        }
        if _t1_soz_sigiyor(ix, "dua", kayit):
            sonuc.append(kayit)
        else:
            print(f"  (üç dile sığmadı, atlandı: {ref})")
    for k in OZEL_DUALAR:
        k = dict(k)
        if _t1_soz_sigiyor(ix, "dua", k):
            sonuc.append(k)
        else:
            print(f"  (özel dua üç dile sığmadı, atlandı: {k.get('id')})")
    sonuc = _serpistir(sonuc, lambda x: x.get("tur"))
    _yaz("dualar.json", sonuc)
    return sonuc


# ---------------------------------------------------------------------------
# 4) Siyerden bir yaprak (kronolojik, 40 kayıt)
# ---------------------------------------------------------------------------
SIYER = [
    {"tarih": "571", "baslik_tr": "Fil Vakfı ve doğumu", "baslik_en": "Birth in the Year of the Elephant",
     "metin_tr": "571'de Mekke'de doğdu; babası Abdullah o doğmadan vefat etmişti.",
     "metin_en": "Born in Mecca in 571 CE; his father Abdullah died before his birth."},
    {"tarih": "571-575", "baslik_tr": "Sütannesi Halîme'nin yanında", "baslik_en": "With his wet nurse Halimah",
     "metin_tr": "Bebekliğini Benî Sa'd yurdunda sütannesi Halîme'nin yanında geçirdi.",
     "metin_en": "He spent his infancy with his wet nurse Halimah among the Banu Sa'd."},
    {"tarih": "577", "baslik_tr": "Annesinin vefatı", "baslik_en": "Passing of his mother",
     "metin_tr": "Annesi Âmine, Medine dönüşünde Ebvâ'da vefat etti; Muhammed yetim kaldı.",
     "metin_en": "His mother Aminah died at Abwa on the way back from Medina; he was orphaned."},
    {"tarih": "579", "baslik_tr": "Ebû Tâlib'in himayesi", "baslik_en": "Under Abu Talib's care",
     "metin_tr": "Dedesi Abdülmuttalib vefat edince amcası Ebû Tâlib onu yanına aldı.",
     "metin_en": "After his grandfather's death, his uncle Abu Talib took him in and protected him."},
    {"tarih": "Gençlik", "baslik_tr": "Çobanlık ve ticaret", "baslik_en": "Shepherding and trade",
     "metin_tr": "Çobanlık yaptı, ticaret kervanlarına katıldı; dürüstlüğüyle 'el-Emîn' denildi.",
     "metin_en": "He tended sheep and joined trade caravans; his honesty earned him the name al-Amin."},
    {"tarih": "595", "baslik_tr": "Hz. Hatice ile evliliği", "baslik_en": "Marriage to Khadijah",
     "metin_tr": "Hz. Hatice'nin ticaretini yönetti, sonra onunla evlendi; evlilik 25 yıl sürdü.",
     "metin_en": "He managed Khadijah's trade and married her; their marriage lasted 25 years."},
    {"tarih": "605", "baslik_tr": "Kâbe'nin onarımı", "baslik_en": "Rebuilding of the Kaaba",
     "metin_tr": "Kâbe onarılırken Hacerülesved'i yerine koyma görevini adaletle üstlendi.",
     "metin_en": "When the Kaaba was rebuilt, he placed the Black Stone, resolving the dispute justly."},
    {"tarih": "610", "baslik_tr": "İlk vahiy", "baslik_en": "The first revelation",
     "metin_tr": "Hira'da Cebrail (a.s.) 'Oku!' dedi; Alak Suresi'nin ilk ayetleri indi.",
     "metin_en": "In the cave of Hira, Gabriel said 'Read!'; the first verses of Surah al-Alaq came down."},
    {"tarih": "610-613", "baslik_tr": "Gizli davet", "baslik_en": "The secret call",
     "metin_tr": "Üç yıl yakın çevresini gizlice İslam'a davet etti.",
     "metin_en": "For three years he invited his closest kin to Islam in secret."},
    {"tarih": "613", "baslik_tr": "Açık davet", "baslik_en": "The public call",
     "metin_tr": "Safa Tepesi'nde Mekkelileri tevhide çağırdı; putperestlerin tepkisi sert oldu.",
     "metin_en": "From Mount Safa he called the Meccans to the One God; the idolaters reacted harshly."},
    {"tarih": "613-615", "baslik_tr": "İlk Müslümanlara eziyet", "baslik_en": "Persecution of believers",
     "metin_tr": "Köle ve yoksul Müslümanlar işkence gördü: Bilâl, Sümeyye, Ammâr.",
     "metin_en": "Poor and enslaved believers were tortured, among them Bilal and Sumayyah."},
    {"tarih": "615", "baslik_tr": "Habeşistan'a ilk hicret", "baslik_en": "First migration to Abyssinia",
     "metin_tr": "Zulüm artınca bir grup Müslüman, adil kral Necâşî'nin ülkesine gitti.",
     "metin_en": "As persecution grew, some Muslims migrated to the just king Najashi."},
    {"tarih": "616", "baslik_tr": "Habeşistan'a ikinci hicret", "baslik_en": "Second migration to Abyssinia",
     "metin_tr": "Daha kalabalık bir grup daha gitti; Necâşî, Kureyş elçilerini reddetti.",
     "metin_en": "A larger group followed; Najashi rejected the Quraysh envoys."},
    {"tarih": "616-619", "baslik_tr": "Boykot yılları", "baslik_en": "Years of boycott",
     "metin_tr": "Müşrikler Müslümanlara ve Benî Hâşim'e üç yıl boykot uyguladı.",
     "metin_en": "The idolaters boycotted the Muslims and Banu Hashim for three years."},
    {"tarih": "619-620", "baslik_tr": "Hüzün Yılı", "baslik_en": "The Year of Sorrow",
     "metin_tr": "Amcası Ebû Tâlib ve eşi Hz. Hatice kısa süre içinde vefat etti.",
     "metin_en": "His uncle Abu Talib and his wife Khadijah passed away in quick succession."},
    {"tarih": "620", "baslik_tr": "Tâif yolculuğu", "baslik_en": "The journey to Ta'if",
     "metin_tr": "Tâif'te taşlandı; halkına beddua etmedi, hidayetleri için dua etti.",
     "metin_en": "He was stoned at Ta'if; he did not curse them but prayed for their guidance."},
    {"tarih": "620-621", "baslik_tr": "İsrâ ve Mi'râc", "baslik_en": "The Night Journey",
     "metin_tr": "Bir gecede göklere yükseltildi; beş vakit namaz farz kılındı.",
     "metin_en": "In one night he ascended to the heavens; five prayers were ordained."},
    {"tarih": "621", "baslik_tr": "Birinci Akabe Biatı", "baslik_en": "First pledge of Aqabah",
     "metin_tr": "Medineli on iki kişi Akabe'de biat etti; İslam Medine'de yayılmaya başladı.",
     "metin_en": "Twelve Medinans pledged at Aqabah; Islam began to spread in Medina."},
    {"tarih": "622", "baslik_tr": "İkinci Akabe Biatı", "baslik_en": "Second pledge of Aqabah",
     "metin_tr": "Yetmiş üç Medineli, Peygamberimizi ve Müslümanları koruma sözü verdi.",
     "metin_en": "Seventy-three Medinans pledged to protect the Prophet and the Muslims."},
    {"tarih": "622", "baslik_tr": "Hicret", "baslik_en": "The Hijrah",
     "metin_tr": "Hz. Ebû Bekir'le Mekke'den ayrıldı; Sevr'de saklandı, Medine'ye ulaştı.",
     "metin_en": "He left Mecca with Abu Bakr, hid in the cave of Thawr and reached Medina."},
    {"tarih": "622", "baslik_tr": "Mescid-i Nebevî", "baslik_en": "The Prophet's Mosque",
     "metin_tr": "Medine'ye varınca Mescid-i Nebevî'yi inşa etti; yanında Suffe açıldı.",
     "metin_en": "On arriving in Medina he built the Prophet's Mosque, with the Suffa beside it."},
    {"tarih": "622", "baslik_tr": "Medine kardeşliği", "baslik_en": "Brotherhood in Medina",
     "metin_tr": "Muhacirlerle Ensar kardeş ilan edildi; Ensar mallarını onlarla paylaştı.",
     "metin_en": "The Emigrants and the Helpers were made brothers; the Helpers shared their wealth."},
    {"tarih": "622-623", "baslik_tr": "Medine Sözleşmesi", "baslik_en": "The Constitution of Medina",
     "metin_tr": "Medine halkları arasında ortak yaşamın esaslarını belirleyen sözleşme yapıldı.",
     "metin_en": "A pact set the principles of coexistence among Medina's communities."},
    {"tarih": "624", "baslik_tr": "Kıble'nin değişmesi", "baslik_en": "Change of the qibla",
     "metin_tr": "Namazda yön Mescid-i Aksâ'dan Kâbe'ye çevrildi; Bakara 144. ayet indi.",
     "metin_en": "The prayer direction changed from Jerusalem to the Kaaba; verse 2:144 was revealed."},
    {"tarih": "624", "baslik_tr": "Bedir Savaşı", "baslik_en": "The Battle of Badr",
     "metin_tr": "Sayıca üç kat üstün Mekke ordusu Bedir'de yenildi; İslam'ın gücü görüldü.",
     "metin_en": "A Meccan army three times larger was defeated at Badr, showing Islam's strength."},
    {"tarih": "625", "baslik_tr": "Uhud Savaşı", "baslik_en": "The Battle of Uhud",
     "metin_tr": "Okçuların yerini bırakmasıyla savaşın seyri değişti; Hz. Hamza şehit oldu.",
     "metin_en": "The archers' withdrawal changed the battle; Hamzah was martyred."},
    {"tarih": "627", "baslik_tr": "Hendek Savaşı", "baslik_en": "The Battle of the Trench",
     "metin_tr": "Medine çevresine hendek kazıldı; kuşatma fırtına ve Allah'ın yardımıyla bozuldu.",
     "metin_en": "A trench was dug around Medina; the siege failed through storm and divine help."},
    {"tarih": "628", "baslik_tr": "Hudeybiye Antlaşması", "baslik_en": "The Treaty of Hudaybiyyah",
     "metin_tr": "Mekkelilerle antlaşma yapıldı; görünüşte aleyhte şartlar büyük fetihlere yol açtı.",
     "metin_en": "A treaty was signed with Mecca; seemingly harsh terms led to great victories."},
    {"tarih": "628", "baslik_tr": "Hayber'in fethi", "baslik_en": "The conquest of Khaybar",
     "metin_tr": "Hayber kaleleri kuşatılıp fethedildi; Medine çevresindeki düşmanlık zayıfladı.",
     "metin_en": "The forts of Khaybar were taken, weakening hostility around Medina."},
    {"tarih": "629", "baslik_tr": "Umretü'l-Kazâ", "baslik_en": "The fulfilled Umrah",
     "metin_tr": "Müslümanlar bir yıl sonra Mekke'ye girip umre yaptı; Mekkeliler hayranlıkla izledi.",
     "metin_en": "A year later Muslims entered Mecca for Umrah; the Meccans watched in admiration."},
    {"tarih": "629", "baslik_tr": "Mûte Savaşı", "baslik_en": "The Battle of Mu'tah",
     "metin_tr": "Zeyd, Ca'fer ve Abdullah şehit düştü; ordu Hâlid bin Velîd ile kurtuldu.",
     "metin_en": "Zayd, Ja'far and Abdullah were martyred; Khalid ibn al-Walid led the army to safety."},
    {"tarih": "630", "baslik_tr": "Mekke'nin fethi", "baslik_en": "The conquest of Mecca",
     "metin_tr": "On bin sahabeyle Mekke'ye girildi; genel af ilan edildi, Kâbe temizlendi.",
     "metin_en": "He entered Mecca with ten thousand companions, declared amnesty and cleansed the Kaaba."},
    {"tarih": "630", "baslik_tr": "Huneyn ve Tâif", "baslik_en": "Hunayn and Ta'if",
     "metin_tr": "Huneyn'de zafer kazanıldı, Tâif kuşatıldı; ganimetler gönülleri kazanmak için dağıtıldı.",
     "metin_en": "Victory came at Hunayn, Ta'if was besieged, and spoils were given to win hearts."},
    {"tarih": "630", "baslik_tr": "Tebük Seferi", "baslik_en": "The expedition to Tabuk",
     "metin_tr": "Bizans'a karşı son büyük sefer yapıldı; sıcakta büyük fedakârlık gösterildi.",
     "metin_en": "The last major expedition toward Byzantium was made amid heat and sacrifice."},
    {"tarih": "632", "baslik_tr": "Veda Haccı", "baslik_en": "The Farewell Pilgrimage",
     "metin_tr": "Yüz bin Müslümana Veda Hutbesi'ni okudu: can, mal ve namus kutsaldır.",
     "metin_en": "He gave the Farewell Sermon to a hundred thousand: life, property and honor are sacred."},
    {"tarih": "632", "baslik_tr": "Vefatı", "baslik_en": "His passing",
     "metin_tr": "12 Rebîülevvel 11'de (632) Medine'de vefat etti; Ravza-i Mutahhara'ya defnedildi.",
     "metin_en": "He passed away in Medina in 632 CE and was buried in the chamber of Aisha."},
    {"tarih": "Ahlak", "baslik_tr": "Güzel ahlakı", "baslik_en": "His noble character",
     "metin_tr": "Kimseyi küçümsemez, kötülüğe iyilikle karşılık verirdi; 'Ahlakı Kur'an'dı.'",
     "metin_en": "He never looked down on anyone and answered evil with good; 'his character was the Qur'an.'"},
    {"tarih": "Aile", "baslik_tr": "Ailesine şefkati", "baslik_en": "Tenderness to his family",
     "metin_tr": "Torunlarını omuzlarında taşır, çocuklara selam verirdi.",
     "metin_en": "He carried his grandsons on his shoulders and greeted children."},
    {"tarih": "Ahlak", "baslik_tr": "Adaleti ve affediciliği", "baslik_en": "Justice and forgiveness",
     "metin_tr": "Mekke fethinde yıllarca eziyet edenleri affetti; haksızlığa asla taraf olmadı.",
     "metin_en": "At Mecca's conquest he forgave his persecutors; he never sided with injustice."},
    {"tarih": "Ahlak", "baslik_tr": "Komşuluk ve hayvan hakları", "baslik_en": "Neighbors and animal rights",
     "metin_tr": "Komşuyu korumayı, hayvanlara merhameti ve ağaç dikmeyi öğütledi.",
     "metin_en": "He taught protecting neighbors, mercy to animals and planting trees."},
]


# ---------------------------------------------------------------------------
# 5) Günün dinî bilgisi (40 kayıt; kaynak: Diyanet İslam İlmihali ve Kur'an)
# ---------------------------------------------------------------------------
DINI_BILGILER = [
    {"baslik_tr": "İmanın şartları", "baslik_en": "Pillars of faith",
     "metin_tr": "Altıdır: Allah'a, meleklerine, kitaplarına, peygamberlerine, ahirete ve kadere inanmak.",
     "metin_en": "Six: belief in Allah, His angels, books, messengers, the Last Day and divine decree."},
    {"baslik_tr": "İslam'ın şartları", "baslik_en": "Pillars of Islam",
     "metin_tr": "Beştir: kelime-i şehadet, namaz, zekât, oruç ve hac.",
     "metin_en": "Five: testimony of faith, prayer, zakat, fasting and pilgrimage."},
    {"baslik_tr": "Kelime-i Şehadet", "baslik_en": "Testimony of faith",
     "metin_tr": "'Allah'tan başka ilah yoktur; Muhammed O'nun kulu ve elçisidir' demektir.",
     "metin_en": "It means: 'There is no god but Allah; Muhammad is His servant and messenger.'"},
    {"baslik_tr": "Abdestin farzları", "baslik_en": "Obligatory acts of wudu",
     "metin_tr": "Hanefî'de dörttür: yüzü, kolları, ayakları yıkamak ve başı mesh etmek.",
     "metin_en": "In Hanafi fiqh, four: washing the face, arms and feet, and wiping the head."},
    {"baslik_tr": "Abdesti bozan haller", "baslik_en": "What breaks wudu",
     "metin_tr": "Tuvalet, yellenme, kan ya da akıntı, uyumak ve bayılmak abdesti bozar.",
     "metin_en": "Using the toilet, passing wind, discharge, sleep and fainting break wudu."},
    {"baslik_tr": "Gusül abdesti", "baslik_en": "Ritual bath (ghusl)",
     "metin_tr": "Cünüplük, hayız ve nifas bitince bütün vücudu yıkamak farzdır.",
     "metin_en": "After major impurity, menstruation or postnatal bleeding, washing the body is due."},
    {"baslik_tr": "Teyemmüm", "baslik_en": "Tayammum",
     "metin_tr": "Su yoksa veya kullanılamıyorsa temiz toprakla yüz ve kollar meshedilir.",
     "metin_en": "Without usable water, one wipes the face and arms with clean earth."},
    {"baslik_tr": "Namazın şartları", "baslik_en": "Conditions of prayer",
     "metin_tr": "Temizlik, avreti örtmek, kıbleye dönmek, vakit ve niyettir.",
     "metin_en": "Purity, covering the body, facing the qibla, the right time and intention."},
    {"baslik_tr": "Namazın rükünleri", "baslik_en": "Pillars of prayer",
     "metin_tr": "İftitah tekbiri, kıyam, kıraat, rükû, secde ve son oturuştur.",
     "metin_en": "Opening takbir, standing, recitation, bowing, prostration and the final sitting."},
    {"baslik_tr": "Beş vakit namaz", "baslik_en": "Five daily prayers",
     "metin_tr": "Sabah, öğle, ikindi, akşam ve yatsıdır; her biri vaktinde kılınır.",
     "metin_en": "Dawn, noon, afternoon, sunset and night; each is prayed in its time."},
    {"baslik_tr": "Sehiv secdesi", "baslik_en": "Prostration of forgetfulness",
     "metin_tr": "Namazda eksiklik olursa son oturuşta iki secde ile telafi edilir.",
     "metin_en": "If something is missed in prayer, two prostrations at the end make up for it."},
    {"baslik_tr": "Cemaatle namaz", "baslik_en": "Congregational prayer",
     "metin_tr": "Cemaatle kılınan namaz, tek başına kılınandan 27 derece faziletlidir.",
     "metin_en": "Prayer in congregation is 27 times more virtuous than praying alone."},
    {"baslik_tr": "Cuma namazı", "baslik_en": "Friday prayer",
     "metin_tr": "Akıl-bâliğ, erkek, mukim ve sağlıklı Müslümanlara farzdır.",
     "metin_en": "Obligatory for sane, adult, resident and healthy Muslim men."},
    {"baslik_tr": "Terâvih namazı", "baslik_en": "Tarawih prayer",
     "metin_tr": "Ramazan'da yatsıdan sonra kılınan sünnet; Hanefî'de 20 rekât.",
     "metin_en": "A Ramadan prayer after Isha; twenty rak'ahs in Hanafi practice."},
    {"baslik_tr": "Bayram namazı", "baslik_en": "Eid prayer",
     "metin_tr": "Ramazan ve Kurban Bayramı'nda kılınan iki rekâtlık vacip namaz.",
     "metin_en": "A two-rak'ah wajib prayer on Eid al-Fitr and Eid al-Adha."},
    {"baslik_tr": "Orucun farzı", "baslik_en": "Obligation of fasting",
     "metin_tr": "İmsaktan güneş batana dek yemeden, içmeden durmak ve niyet etmek.",
     "metin_en": "Abstaining from food and drink from dawn to sunset, with intention."},
    {"baslik_tr": "Orucu bozan şeyler", "baslik_en": "What breaks the fast",
     "metin_tr": "Bilerek yiyip içmek, cinsel ilişki ve orucu bozan şeyleri kasten yapmak.",
     "metin_en": "Deliberately eating, drinking, intimacy or knowingly doing invalidators."},
    {"baslik_tr": "Unutarak yemek", "baslik_en": "Eating forgetfully",
     "metin_tr": "Oruçluyken unutarak yiyenin orucu bozulmaz; bu Allah'ın ikramıdır.",
     "metin_en": "One who eats forgetfully does not break the fast; it is a gift from Allah."},
    {"baslik_tr": "Kaza ve fidye", "baslik_en": "Making up fasts",
     "metin_tr": "Bozulan oruç gününe gün kaza edilir; iyileşmeyen hasta fidye verir.",
     "metin_en": "Missed fasts are made up one day each; the chronically ill pay fidya."},
    {"baslik_tr": "Zekât", "baslik_en": "Zakat",
     "metin_tr": "Nisab mala sahip Müslümanın her yıl kırkta birini vermesidir.",
     "metin_en": "Giving one-fortieth of one's qualifying wealth each year."},
    {"baslik_tr": "Zekâtın nisabı", "baslik_en": "Zakat threshold",
     "metin_tr": "Altında 80,18 gr, gümüşte 561 gr ve üzeri mala bir yıl sonra zekât düşer.",
     "metin_en": "Due after a year on 80.18 g gold or 561 g silver or equivalent."},
    {"baslik_tr": "Zekât kimlere?", "baslik_en": "Who receives zakat?",
     "metin_tr": "Fakir, yoksul, borçlu, yolda kalmış, zekât memuru ve Allah yolundakiler.",
     "metin_en": "The poor, needy, debtors, stranded travelers, collectors and God's cause."},
    {"baslik_tr": "Fitre", "baslik_en": "Zakat al-Fitr",
     "metin_tr": "Bayram namazından önce kişi başı bir günlük yiyecek kadar verilir.",
     "metin_en": "Given before Eid prayer: one day's food for each person."},
    {"baslik_tr": "Hac", "baslik_en": "Hajj",
     "metin_tr": "Ömürde bir kez, imkânı olan akıl-bâliğ Müslümanlara farzdır.",
     "metin_en": "Obligatory once in life for sane, adult Muslims who have the means."},
    {"baslik_tr": "Umre", "baslik_en": "Umrah",
     "metin_tr": "İhram, tavaf ve sa'y ile yapılır; Hanefî'de ömürde bir kez vaciptir.",
     "metin_en": "Ihram, tawaf and sa'i; wajib once in life in Hanafi fiqh."},
    {"baslik_tr": "Kurban", "baslik_en": "Qurbani",
     "metin_tr": "Bayramda imkânı olan akıl-bâliğ Müslümana vaciptir.",
     "metin_en": "Wajib on Eid for sane, adult Muslims who have the means."},
    {"baslik_tr": "Kurban eti", "baslik_en": "Sharing the sacrifice",
     "metin_tr": "Üçe ayrılır: ev, komşu-dost ve yoksullar için.",
     "metin_en": "Divided in three: household, neighbors and friends, and the poor."},
    {"baslik_tr": "Yemin kefareti", "baslik_en": "Oath expiation",
     "metin_tr": "On yoksulu doyurmak veya giydirmek; gücü yetmezse üç gün oruç.",
     "metin_en": "Feed or clothe ten needy people; if unable, fast three days."},
    {"baslik_tr": "Adak", "baslik_en": "Vow (nadhr)",
     "metin_tr": "Kişinin kendi iradesiyle bir ibadeti yapmayı üstlenmesidir.",
     "metin_en": "A self-imposed commitment to perform an act of worship."},
    {"baslik_tr": "Tövbe", "baslik_en": "Repentance",
     "metin_tr": "Günahtan vazgeçip pişman olmak ve bir daha yapmamaya karar vermek.",
     "metin_en": "Leaving sin, feeling remorse and resolving not to return to it."},
    {"baslik_tr": "Gıybet", "baslik_en": "Backbiting",
     "metin_tr": "Birinin arkasından hoşlanmayacağı sözü söylemek; Kur'an'da yasaklandı.",
     "metin_en": "Speaking of someone in their absence in a way they dislike; forbidden."},
    {"baslik_tr": "Anne-baba hakkı", "baslik_en": "Rights of parents",
     "metin_tr": "Onlara iyilik etmek, 'öf' bile dememek Kur'an'ın emridir (İsrâ 17:23).",
     "metin_en": "Kindness to parents, not even saying 'ugh', is a Quranic command (17:23)."},
    {"baslik_tr": "Komşuluk hakkı", "baslik_en": "Rights of neighbors",
     "metin_tr": "Komşuya iyilik etmek ve komşusu açken tok yatmamak öğütlendi.",
     "metin_en": "Kindness to neighbors; not sleeping full while a neighbor is hungry."},
    {"baslik_tr": "Selâm vermek", "baslik_en": "Giving salam",
     "metin_tr": "Selâm vermek sünnet, almak farzdır; selâm sevgiyi artırır.",
     "metin_en": "Giving salam is sunnah, returning it obligatory; it increases love."},
    {"baslik_tr": "Yalan söylemek", "baslik_en": "Telling lies",
     "metin_tr": "Yalan büyük günahtır; münafıklığın alametlerindendir.",
     "metin_en": "Lying is a major sin and a sign of hypocrisy."},
    {"baslik_tr": "Helâl kazanç", "baslik_en": "Lawful earnings",
     "metin_tr": "Kazanç helâl olmalı; hile, faiz ve gasp ile kazanılan haramdır.",
     "metin_en": "Earnings must be lawful; gain by deceit, interest or usurpation is forbidden."},
    {"baslik_tr": "Faiz", "baslik_en": "Interest (riba)",
     "metin_tr": "Kur'an'da açıkça yasaklandı (Bakara 2:275); borca fazlalık faizdir.",
     "metin_en": "Explicitly forbidden (2:275); asking extra on a loan is riba."},
    {"baslik_tr": "İsraf", "baslik_en": "Extravagance",
     "metin_tr": "Malı saçıp savurmak; israf edenler şeytanın kardeşleridir (İsrâ 17:27).",
     "metin_en": "Wasting wealth; the extravagant are brothers of Satan (17:27)."},
    {"baslik_tr": "Zikir", "baslik_en": "Remembrance of Allah",
     "metin_tr": "Kalpler ancak Allah'ı anmakla huzur bulur (Ra'd 13:28).",
     "metin_en": "Hearts find rest only in the remembrance of Allah (13:28)."},
    {"baslik_tr": "Salavat", "baslik_en": "Salawat on the Prophet",
     "metin_tr": "Peygamberimize salât ve selâm getirmek şefaate vesiledir.",
     "metin_en": "Sending blessings upon the Prophet is a means of his intercession."},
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
