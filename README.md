# İslami Radyo · 7/24 Canlı

Kur'an-ı Kerim tilaveti, **enstrümansız ilahiler (yalnızca def)** ve sohbetler yayınlayan,
**yalnızca telifsiz ve dinlenerek onaylanmış** kayıtlardan oluşan 7/24 canlı radyo.

## Nasıl çalışır?

```
kaynaklar/katalog.yaml ──► scripts/derle.py ──► web/playlist.json ──► GitHub Pages (web oynatıcı)
   (insan onayı)        (lisans doğrulama)  └─► yayin/yayin.m3u  ──► Icecast + Liquidsoap (isteğe bağlı)
```

1. **Katalog** – Her kayıt `kaynaklar/katalog.yaml` içindedir. Yayına girmesi için biri onu baştan
   sona dinleyip `onay: true` yapmalıdır ([Yayın İlkeleri](YAYIN_ILKELERI.md)).
2. **Doğrulama** – `scripts/derle.py` her kaydın lisansını Wikimedia Commons API'den okur.
   Yalnızca Kamu malı / CC0 / CC BY / CC BY-SA geçer. Bu kontrol **her gün** yeniden yapılır.
3. **Canlı yayın (sunucusuz)** – Web oynatıcı, akışı saate bağlı çalar: herkes aynı anda aynı
   kaydın aynı saniyesini duyar. GitHub Pages'te ücretsiz ve 7/24 çalışır.
4. **Canlı yayın (sunucu ile, isteğe bağlı)** – `yayin/` klasöründeki Docker kurulumu, aynı akışı
   gerçek bir Icecast akışı olarak (`http://SUNUCU:8000/canli`) yayınlar; radyo uygulamalarına eklenebilir.

## Kurulum

**Web radyo (GitHub Pages):** Depo Settings → Pages → Source: **GitHub Actions**. Sonra
Actions → "Yayını derle ve yayınla" → Run workflow. Adres: `https://<kullanıcı>.github.io/Islami--Radyo/`

**Icecast sunucusu (VPS):**
```bash
cd yayin && cp .env.ornek .env   # şifreleri değiştirin
docker compose up -d
```

Ses dosyaları yayın sırasında kaynaktan çekilmez: `yayin/sesler.sh` her kaydı bir kez `yayin/sesler/` klasörüne
indirir, radyo yerel dosyalardan çalar. Kaynak site isteği reddederse kayıt 5 dakika sonra yeniden denenir.
İlk açılışta radyo, ilk kayıt inince başlar. İndirmeyi izlemek için: `docker compose logs -f sesler`

## Haber bülteni (2 saatte bir, çift saatlerde)

Türkiye saatiyle 00:00, 02:00 … 22:00'de en fazla 3 dakikalık dini haber bülteni yayınlanır.

- **Kaynaklar:** `kaynaklar/haber_kaynaklari.yaml` içindeki RSS akışları (Google Haberler dini gündem, Anadolu Ajansı, TRT Haber).
- **Metin:** Claude (Anthropic) yalnızca bu haberlerde yazanı, kaynağını söyleyerek ve yorum katmadan derler.
  Listede olmayan bilgi eklemesi yasaktır; geçersiz kaynak numaraları otomatik atılır.
- **Ses:** Microsoft Azure Neural TTS (varsayılan ses: `tr-TR-AhmetNeural`; kadın sesi için
  Settings → Secrets and variables → Actions → Variables → `AZURE_SES` = `tr-TR-EmelNeural`).
- **Şeffaflık:** Bülten başında yapay zekâ desteğiyle derlendiği söylenir.
- **Tilavet kesilmez:** Bülten, o an çalan kayıt bittikten sonra girer.

**Kurulum** – Depo → Settings → Secrets and variables → Actions → **New repository secret**:

| Ad | Nereden |
|---|---|
| `ANTHROPIC_API_KEY` | platform.claude.com → API Keys |
| `AZURE_SPEECH_KEY` | Azure Portal → Speech hizmeti → Keys and Endpoint → KEY 1 |
| `AZURE_SPEECH_REGION` | Aynı sayfadaki Location/Region (ör. `westeurope`) |

Anahtarlar yokken iş akışı yalnızca haberleri listeler (deneme modu), bülten üretmez.

## YouTube ve Twitch canlı yayını

Radyo sesi, kapak görseli (`yayin/video/kapak.png`) ve ekranın altındaki "Şimdi çalıyor"
yazısıyla birlikte 720p video olarak YouTube'a ve/veya Twitch'e gönderilir.
7/24 açık bir sunucu (VPS, en az 2 çekirdek) gerekir. GitHub Pages video yayını yapamaz.

1. **YouTube:** YouTube Studio → Canlı yayın (ilk kez açılıyorsa onay 24 saat sürebilir) →
   **Yayın anahtarını** kopyalayın. Gecikme modu: "Normal". Yayını "Herkese açık" yapın.
2. **Twitch:** Creator Dashboard → Ayarlar → Yayın → **Birincil yayın anahtarı**.
3. Anahtarları `yayin/.env` dosyasına yazın (bu dosya depoya **eklenmez**, anahtarı kimseyle paylaşmayın).
4. Başlatın:
   ```bash
   cd yayin
   docker compose --profile youtube up -d                     # radyo + YouTube
   docker compose --profile youtube --profile twitch up -d    # radyo + YouTube + Twitch
   ```

Not: Telifsiz kayıtlar bile YouTube'un otomatik telif sisteminde (Content ID) yanlışlıkla
işaretlenebilir. Böyle bir uyarıda Commons'taki lisans sayfasını kanıt göstererek itiraz edin.

## İçerik ekleme

1. Actions → **"Aday kayıt tara"** → Commons'tan lisansı uygun adaylar bir Pull Request ile
   `kaynaklar/adaylar.yaml` dosyasına gelir (hepsi `onay: false`).
2. Her adayı dinleyin. Enstrüman yoksa (yalnızca def olabilir) ve içerik sahihse
   `katalog.yaml`'a taşıyın; `onay: true`, `onaylayan`, `onay_tarihi` alanlarını doldurun.
3. Kendi kayıtlarınız için: dosyayı `web/ses/` klasörüne koyun, `kaynak: yerel` kullanın ve hak sahibinin
   yazılı iznini `izin_belgesi` alanında belirtin.

## Yerel test

```bash
pip install -r requirements.txt
python -m unittest discover -s tests && node tests/akis.test.js
python scripts/derle.py
cd web && npx http-server -p 8000   # Range destekli bir sunucu gerekir
```

## Neden içerik otomatik eklenmiyor?

Bir kaydın lisansı makineyle doğrulanabilir; ama **enstrüman olup olmadığı** ve **içeriğin sahih
olup olmadığı** ancak dinleyerek anlaşılır. Bu yüzden onaysız hiçbir kayıt yayına girmez.
Eksik yayın, hatalı yayından iyidir.
