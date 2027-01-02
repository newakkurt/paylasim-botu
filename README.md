# Doğa / Sosyal Medya Otomasyon Botları

Bu depo; İslami bilgi X sayfası yayını, doğa içerikleri üretimi, İstanbul hava durumu, Telegram kontrol paneli ve LinkedIn / YouTube yayın akışlarını bir araya getirir.

## İslami Bilgi X Sayfası (Ocak 2027)
X hesabı İslami bilgi sayfasına dönüştürüldü. X'e yalnızca bu sayfa gönderi atar; diğer botların X paylaşımları kapatıldı:
- Doğa botu (`twitter_nature_bot.py`) zamanlaması kaldırıldı, X paylaşımı `X_POSTING_ENABLED=true` olmadan çalışmaz.
- Hava durumu botu artık yalnızca Instagram'a paylaşır (`WEATHER_X_ENABLED=true` ile X ayağı geri açılabilir).
- Eski Bilgi Küresi X yayıncısı (`bilgi_kuresi_x.py` / `bilgi-kuresi-x.yml`) kaldırıldı.
- X API kredileri tükendiği için (402 Payment Required) X Follow Manager ve X Follow-back Audit yalnızca elle çalıştırılabilir.

### Günlük yayın akışı (Europe/Istanbul)
| Saat | Slot | İçerik |
|---|---|---|
| 07:00 | `ayet` | Günün Ayeti (Arapça metin + Diyanet meali + Sahih International) |
| 10:00 | `hadis` | Günün Hadisi (kaynak ve derece bilgisiyle) |
| 13:00 | `dua` | Günün Duası (Kur'an'dan veya sünnetten, kaynağıyla) |
| 16:00 | `sure` | Günün Suresi (adı, anlamı, iniş yeri, ayet sayısı, teması) |
| 19:00 | `siyer` | Siyerden Bir Yaprak (kronolojik, 40 yaprak) |
| 22:00 | `bilgi` | Günün Dini Bilgisi (Diyanet İslam İlmihali'ne dayalı) |

**Gönderi biçimi (Ocak 2027):** Her slot tek bir X gönderisidir: **1080×1350 görsel kart + tweet metni (caption)**.
- Kart: içerik Arapça + Türkçe + İngilizce birlikte yer alır (siyer ve dinî bilgide Arapça başlık etiketi + TR + EN). Marka: Sırrü'l-Gayb.
- Tweet metni (280 karakter sınırı): ayet, hadis, dua ve sure gönderilerinde **Arapça asıl metin + Türkçe + İngilizce**; siyer ve dinî bilgide **Türkçe + İngilizce**. İçerik havuzları bu üç dili tek tweet'e sığacak şekilde kısa metinlerden seçilir (`ayetler.json`, `hadisler.json`, `dualar.json` üretimi sırasında caption sığma testi yapılır).
- Her gönderide **en az 5 evrensel (İngilizce) hashtag** bulunur: `#Quran #VerseOfTheDay #DailyQuran #Islam #Ayat`, `#Hadith #HadithOfTheDay #Sunnah #Islam #ProphetMuhammad`, `#Dua #DuaOfTheDay #Supplication #Islam #Muslim`, `#Quran #SurahOfTheDay #Surah #Islam #DailyQuran`, `#Seerah #ProphetMuhammad #Islam #IslamicHistory #Sunnah`, `#Islam #IslamicKnowledge #Muslim #DailyReminder #LearnIslam`.
- Görsel, Buffer'a `assets` ile eklenir (önce `uploads.buffer.com` tus yüklemesi ile asset ID alınır).

### Dosyalar
- `islami_x.py` — yayıncı: günün gönderilerini (metin + kart) hazırlar, Buffer'a `customScheduled` ile planlar, durumu `islami_x_state.json` dosyasında tutar.
- `islami_kart.py` — üç dilli görsel kart üretici: HTML şablonu + Playwright/Chromium ile 1080×1350 PNG; metin sığmazsa yazıyı otomatik küçültür.
- `islami_icerik/` — yayına hazır içerik veri seti (`ayetler.json`, `hadisler.json`, `dualar.json`, `sureler.json`, `siyer.json`, `dini_bilgiler.json`).
- `islami_icerik_uret.py` — veri setini kaynaklardan yeniden üretir (alquran.cloud, kuranmeali.com, hadeethenc.com; siyer ve dinî bilgiler dosyada elle yazılıdır).
- `.github/workflows/islami-x.yml` — günde bir kez (15:00 UTC / 18:00 TR) çalışır; testleri koşar, kart render testi yapar ve sıradaki günü Buffer'a planlar.
- `tests/test_islami_x.py` — 120 günün tweet metinlerini 280 karakter sınırına, kart HTML'lerini üç dile, döngü kapsamına ve zamanlama mantığına karşı doğrular.

### Zamanlama mantığı
GitHub Actions zamanlanmış işleri saatlerce gecikebildiği için gönderiler tek tek tetiklenmez; tek çalıştırmada sıradaki günün 6 gönderisi Buffer'a ileri tarihli (`customScheduled`, `dueAt` UTC) planlanır. Buffer kotası (ücretsiz planda kanal başına 10 bekleyen gönderi) için bir seferde yalnızca bir gün kuyruğa eklenir; ilk slotuna 20 saatten fazla kalan günler planlanmaz. Vakti geçmiş slotlar `atlandi` olarak işaretlenir, ertesi gün kaldığı yerden devam edilir.

### Kullanım
```bash
python islami_x.py --tarih 2027-01-03     # kuru çalışma: günün 6 gönderi metnini ekrana yazar
python islami_kart.py --tarih 2027-01-03 --slot ayet --html kart.html   # kart HTML önizlemesi
python islami_kart.py --tarih 2027-01-03 --hepsi --png-klasor kartlar   # 6 kartı PNG üret (Playwright gerekir)
python islami_x.py --canli                # sıradaki uygun günü (kart + metin) Buffer'a planlar
python islami_x.py --simdi --slot ayet --tarih 2027-02-18   # seçilen gönderiyi hemen paylaşır (elle test)
python islami_x.py --yenile 2027-01-03    # o günün bekleyen Buffer gönderilerini silip yeni şablonla yeniden planlar
python islami_x.py --incele kuyruk        # Buffer kuyruğunu listeler
python -m unittest discover -s tests -v   # testler
```
Gerekli GitHub Secrets: `BUFFER_API_KEY` (zorunlu; `assets:write` kapsamı görsel yükleme için gerekir), `BUFFER_CHANNEL_ID` (Buffer hesabında birden fazla X kanalı varsa).
Manuel workflow çalıştırması varsayılan olarak kuru çalışmadır; gerçek planlama için `canli=true` seçilir. Workflow her çalışmada Playwright + Chromium kurar ve Buffer'a dokunmadan bir test kartı render eder.

> İçerik notu: Ayetlerin Türkçe meali Diyanet İşleri Başkanlığı'nın güncel mealidir (Diyanet İşleri Meali - Yeni; kuranmeali.com üzerinden alınır, erişilemezse api.alquran.cloud `tr.diyanet` yedeği kullanılır). Arapça metin (`quran-uthmani`) ve İngilizce meal (`en.sahih`, Saheeh International) api.alquran.cloud'dandır. Hadis ve dualar Hadeeth Encyclopedia'dan (hadeethenc.com) kaynak ve derece bilgisiyle alınmıştır. Siyer ve dinî bilgi metinleri Diyanet İslam İlmihali ve standart siyer kaynaklarına dayanılarak hazırlanmıştır; yayına almadan önce bir ilahiyat ehline kontrol ettirmeniz tavsiye edilir.

## Güncel mimari
- **GitHub Actions:** Günlük otomatik yayınların tek zamanlama kaynağıdır.
- **Render:** Telegram komut kontrol panelini çalıştırır. ENABLE_DAILY_SCHEDULER=0 olmalıdır.
- **Buffer:** İslami bilgi sayfasının X gönderilerini ve hava durumunun Instagram gönderisini yollar.
- **LinkedIn:** nature_facts.txt içindeki doğa bilgilerini profesyonel metin olarak günlük üye veya yetkili şirket sayfası adına yayımlar.
- **YouTube Funny Animals Shorts:** Pexels'ten dikey hayvan görüntüsü seçer; özgün İngilizce mini hikâye, gTTS anlatım ve ekran yazılarıyla Shorts üretir. Günde iki planlı deneme vardır.
- **Eski doğa Shorts / derleme:** Otomatik yayınları durduruldu; kanalın yeni konseptine karışmaması için yalnızca arşiv olarak tutulur.
- **Telegram:** Komutlar, çalışma bildirimleri, günlük etkileşim önerileri ve Pexels video gönderileri.

## X takip geri dönüşü denetimi (salt okunur)
`x_followback_audit.py`, X'te takip ettiğin hesapları ve takipçilerini resmi X API üzerinden karşılaştırır; seni takip etmeyen hesapları CSV raporuna yazar. Hiçbir hesabı takip etmez veya takipten çıkarmaz; tarayıcı/site otomasyonu kullanmaz.

Gerekli ortam değişkenleri (mevcut X API kullanıcı bağlamı kimlik bilgileri):
- `X_API_KEY`
- `X_API_SECRET`
- `X_ACCESS_TOKEN`
- `X_ACCESS_SECRET`

Yerel çalıştırma:
```bash
python -m pip install -r requirements.txt
python x_followback_audit.py
```
Rapor `x_not_following_back_YYYYMMDD_HHMMSSZ.csv` adıyla oluşturulur. X API erişim düzeyi bu uç noktalara izin vermiyorsa komut hata verir ve eksik veriden rapor üretmez. Rapor yalnızca inceleme içindir; hesap işlemini kullanıcı X uygulamasında kendisi yapar.

## Otomatik yayın saatleri (Europe/Istanbul)
| Saat | İş | Hedef |
|---|---|---|
| 07:00 | İstanbul hava durumu | Buffer: Instagram |
| 07:00, 10:00, 13:00, 16:00, 19:00, 22:00 | İslami bilgi gönderileri (ayet, hadis, dua, sure, siyer, dinî bilgi) | Buffer: X (`islami-x.yml`) |
| 09:00 | Etkileşim önerileri | Telegram |
| 09:17, 12:17, 15:17, 18:17, 21:17 | Bilgi Küresi Telegram kanalı | Telegram |
| 16:00, 21:00 | Pexels doğa videosu | Telegram |
| 13:00, 20:00 | Özgün İngilizce hayvan komedisi | YouTube Shorts (yeni iş akışı) |
| — | Doğa botu X paylaşımı | Kapatıldı (X hesabı İslami sayfaya dönüştü) |
| — | Uzun video | Yeni özgün hikâye formatı hazırlanırken yayın duraklatıldı |

## YouTube Funny Animals kurulumu
Aktif iş akışı `.github/workflows/youtube_animals.yml` ve `youtube_animals.py` dosyalarıdır. Her video özgün kısa senaryo, İngilizce gTTS anlatımı ve ekranda hook/punchline metinleriyle hazırlanır. Pexels klibi yalnızca görsel kaynak olarak kullanılır ve video açıklamasında kaynak/video ID belirtilir. Zamanlama Europe/Istanbul saat diliminde 13:00 ve 20:00'dır. Manuel `workflow_dispatch` ilk çalıştırmada `dry_run=true` ve `private` görünürlük kullanır. Otomatik zamanlanmış yayınlar da güvenlik için `private` varsayılanındadır; kanal sahibi videoyu kontrol ettikten sonra YouTube Studio'dan herkese açabilir.

## YouTube kurulumu
Google Cloud Console'da proje oluşturun, YouTube Data API v3'ü etkinleştirin ve OAuth consent screen'i yapılandırın. OAuth Client ID (Desktop app) oluşturun. Sadece https://www.googleapis.com/auth/youtube.upload kapsamı ile offline refresh token üretin.
GitHub Actions secrets:
- YOUTUBE_CLIENT_ID
- YOUTUBE_CLIENT_SECRET
- YOUTUBE_REFRESH_TOKEN
- PEXELS_API_KEY (mevcutsa tekrar eklemeyin)
Refresh token'ı sohbete veya repoya yazmayın. Yeni hayvan Shorts iş akışında görünürlük private varsayılandır; eski doğa yayınları otomatik çalışmaz.

## LinkedIn kurulumu
LinkedIn Developer Portal'da uygulama oluşturun ve Share on LinkedIn ürününü etkinleştirerek w_member_social iznini alın. OAuth access token üretin.
GitHub Actions secrets:
- LINKEDIN_ACCESS_TOKEN
- LINKEDIN_AUTHOR_URN (opsiyonel; üye kimliği userinfo üzerinden otomatik alınır. Şirket sayfası için urn:li:organization:... biçiminde girin.)
Şirket sayfası için ayrıca w_organization_social ve uygun sayfa rolü gerekir. LinkedIn token'ları süreli olduğundan süre dolduğunda yenilenmelidir.

## Güvenli test
Yeni hayvan workflow'unun manuel Run workflow seçeneği varsayılan olarak dry_run=true ve private çalışır. Zamanlanmış işler de private görünürlükle yükler; ilk aşamada otomatik herkese açık yayın yapılmaz. Kanal ve video kalitesi doğrulandıktan sonra görünürlük bilinçli olarak değiştirilebilir.

## Platform kapsamı
- **X:** Ana doğa gönderileri Buffer üzerinden zamanlanır.
- **Instagram:** Hava durumu botu bağlı Instagram kanalına Buffer üzerinden gönderi oluşturmayı dener; yayın durumu ayrıca doğrulanmalıdır.
- **LinkedIn:** linkedin_bot.py Posts API /rest/posts üzerinden organik gönderi yayımlar.
- **YouTube Shorts:** youtube_animals.py OAuth refresh token ile kanalı doğrular; Pexels hayvan klibini özgün İngilizce anlatım ve ekran metniyle birleştirir. Eski youtube_bot.py iş akışı devre dışıdır.
- **YouTube uzun video:** Eski doğa derlemesi zamanlaması durduruldu. İzleyiciye özgün hikâye ve anlatım sunan hayvan formatı hazırlandıktan sonra yeniden açılacaktır.
- **Telegram:** Kontrol paneli, bildirimler, etkileşim önerileri ve video gönderileri.

## Diğer GitHub Actions secrets
- BUFFER_API_KEY
- GEMINI_API_KEY
- GROQ_API_KEY
- OPENROUTER_API_KEY (opsiyonel)
- TELEGRAM_BOT_TOKEN
- TELEGRAM_CHAT_ID
- UNSPLASH_ACCESS_KEY
- PEXELS_API_KEY

## Render ayarı
- Repository: newakkurt/paylasim-botu
- Start command: python telegram_control.py
- ENABLE_DAILY_SCHEDULER=0 — günlük işler Actions'ta çalışır.

## Güvenlik
- Token ve API anahtarları yalnızca GitHub Secrets / Render Environment içinde tutulur.
- Otomatik beğeni, takip veya yorum yapılmaz.
- workflow_dispatch varsayılanı dry-run'dır; yanlışlıkla deneme paylaşımı yapılmasını engeller.

## Yerel test
python -m pip install -r requirements.txt
python -m compileall -q .
python -m unittest discover -s tests -v


## Bilgi Küresi X (Twitter) yayın akışı
Eski Bilgi Küresi X yayıncısı kaldırıldı; X sayfası artık yukarıdaki **İslami Bilgi X Sayfası** akışıyla (`islami_x.py` / `islami-x.yml`) yönetiliyor. Buffer'da tek bir X kanalı vardır ve bu kanal İslami bilgi sayfasına ayrılmıştır.

## Bilgi Küresi Telegram kanalı
Bilgi Küresi yayın akışı, mevcut Telegram kontrol botundan ve sosyal medya yayınlarından bağımsızdır.
- Kanal: https://t.me/BilgiKuresi
- Yayın kodu: `bilgi_kuresi_bot.py`
- Zamanlama: GitHub Actions `.github/workflows/bilgi-kuresi.yml`
- Saatler (Europe/Istanbul): 09:00 genel kültür/bilim/tarih/evren, 12:00 network, 15:00 yapay zekâ, 18:00 karakter/disiplin, 21:00 iman/ahlak.
- İçerikler yedi günlük döngüyle değişir; dinî paylaşımlarda sure/ayet referansı, teknik ve bilimsel paylaşımlarda kaynak bağlantısı kullanılır.
- Gerekli GitHub Secret: `BILGI_KURESI_BOT_TOKEN`. İsteğe bağlı Repository Variable: `BILGI_KURESI_CHAT_ID` (varsayılan `@BilgiKuresi`).
- Manuel workflow çalıştırması varsayılan olarak dry-run'dır. Gerçek gönderim için `publish_live=true` açıkça seçilmelidir. Zamanlanmış çalıştırmalar otomatik gönderim yapar.
- Yeni bot token'ı mevcut `TELEGRAM_BOT_TOKEN` değerinin üzerine yazılmaz; iki Telegram akışı ayrı kalır.
