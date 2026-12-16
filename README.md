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
