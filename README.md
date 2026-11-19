# Doğa / Sosyal Medya Otomasyon Botları

Bu depo; doğa içerikleri üretimi, Buffer üzerinden X paylaşımı, İstanbul hava durumu, Telegram kontrol paneli ve LinkedIn / YouTube yayın akışlarını bir araya getirir.

## Güncel mimari
- **GitHub Actions:** Günlük otomatik yayınların tek zamanlama kaynağıdır.
- **Render:** Telegram komut kontrol panelini çalıştırır. ENABLE_DAILY_SCHEDULER=0 olmalıdır.
- **Buffer:** Ana doğa gönderilerini X kanalına; hava durumu gönderilerini bağlı X ve Instagram kanallarına yollar.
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
| 07:00 | İstanbul hava durumu | Buffer: X + bağlı Instagram |
| 09:00 | Etkileşim önerileri | Telegram |
| 10:00 | Günlük doğa bilgisi | LinkedIn |
| 11:00, 14:00 | Doğa bilgisi + medya | Buffer: X |
| 16:00, 21:00 | Pexels doğa videosu | Telegram |
| 13:00, 20:00 | Özgün İngilizce hayvan komedisi | YouTube Shorts (yeni iş akışı) |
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
- Yayın kodu: `bilgi_kuresi_x.py`
- Zamanlama: `.github/workflows/bilgi-kuresi-x.yml`
- Saatler (Europe/Istanbul): 10:00, 15:00 ve 20:00.
- Her paylaşım Türkçe ve İngilizce iki gönderilik X dizisi olarak hazırlanır; uygun olduğunda Pexels'ten kısa video eklenir.
- Buffer üzerinden bağlı X kanalına gönderilir. `BUFFER_CHANNEL_ID` tanımlıysa doğrudan o kanal kullanılır; boşsa hesapta tek bir X kanalı bulunması gerekir.
- Gerekli GitHub Secrets: `BUFFER_API_KEY`, `PEXELS_API_KEY` (video isteğe bağlı), `BUFFER_CHANNEL_ID` (birden fazla X kanalı varsa gerekli).
- Manuel workflow çalıştırması varsayılan olarak dry-run'dır; gerçek gönderim için `publish_live=true` seçilir. Zamanlanmış çalıştırmalar otomatik yayın yapar.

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
