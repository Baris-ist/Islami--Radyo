# Liquidsoap 2.x: yayin.m3u'yu sırayla, sonsuz döngüde Icecast'e yayınlar.
settings.log.stdout := true
settings.log.file := false

sifre = environment.get(default="degistir-beni", "ICECAST_SOURCE_PASSWORD")

# reload_mode="watch": yayin.m3u güncellenince (derle.py) yeni akış otomatik devreye girer.
akis = playlist(mode="normal", reload_mode="watch", "/yayin/yayin.m3u")
akis = crossfade(duration=2., akis)

# Liste boşsa veya bir kayıt açılamazsa sessizlik yayınla: yayın asla kopmaz.
radyo = mksafe(akis)

output.icecast(
  %mp3(bitrate=128, samplerate=44100, stereo=true),
  host="icecast", port=8000, password=sifre, mount="/canli",
  name="Islami Radyo", description="Kur'an, enstrumansiz ilahiler (sadece def) ve sohbetler",
  genre="Religious", radyo
)
