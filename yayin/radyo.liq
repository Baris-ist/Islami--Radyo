# Liquidsoap 2.x: yerel.m3u'yu (sesler.sh'nin sunucuya indirdiği kayıtlar) sırayla, sonsuz döngüde Icecast'e yayınlar.
# Çift saatlerde (Türkiye saati) haber bültenini, o an çalan kayıt BİTİNCE araya alır (tilavet kesilmez).
settings.log.stdout := true
settings.log.file := false

sifre = environment.get(default="degistir-beni", "ICECAST_SOURCE_PASSWORD")
bulten_dosyasi = "/yayin/bulten/bulten.mp3"

# reload_mode="watch": yerel.m3u güncellenince (sesler.sh) yeni akış otomatik devreye girer.
akis = playlist(mode="normal", reload_mode="watch", "/yayin/yerel.m3u")

# Haber bülteni kuyruğu
bulten = request.queue(id="bulten")
def bulten_ekle() =
  saat = time.local().hour
  if saat mod 2 == 0 and file.exists(bulten_dosyasi) then
    log.important("Haber bülteni sıraya alındı (saat #{saat})")
    bulten.push.uri(bulten_dosyasi)
  end
end
thread.when({0m}, bulten_ekle)

# track_sensitive=true: bülten, çalan kayıt bittikten sonra girer.
radyo = fallback(track_sensitive=true, [bulten, akis])
radyo = crossfade(duration=2., radyo)

# Liste boşsa veya bir kayıt açılamazsa sessizlik yayınla: yayın asla kopmaz.
radyo = mksafe(radyo)

output.icecast(
  %mp3(bitrate=128, samplerate=44100, stereo=true),
  host="icecast", port=8000, password=sifre, mount="/canli",
  name="Islami Radyo", description="Kur'an, enstrumansiz ilahiler (sadece def), sohbetler ve haber bulteni",
  genre="Religious", radyo
)
