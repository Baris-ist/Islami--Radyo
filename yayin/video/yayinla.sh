#!/bin/sh
# Radyo sesini (Icecast) kapak görseliyle videoya çevirip RTMP ile YouTube/Twitch'e gönderir.
# Ekranın altında "Şimdi çalıyor" bilgisi gösterilir. Bağlantı koparsa 10 sn sonra yeniden bağlanır.
set -u
: "${RTMP_URL:?RTMP_URL tanımlı değil}"
SES_URL="${SES_URL:-http://icecast:8000/canli}"
DURUM_URL="${DURUM_URL:-http://icecast:8000/status-json.xsl}"
METIN=/tmp/simdi.txt
FONT=/usr/share/fonts/dejavu/DejaVuSans.ttf

printf 'Şimdi çalıyor: —' > "$METIN"

# Çalan kaydın adını her 5 sn'de Icecast'ten okuyup dosyaya yazar (ffmpeg dosyayı canlı okur).
(
  while true; do
    t=$(curl -fs "$DURUM_URL" | jq -r '[.icestats.source] | flatten | map(select(.listenurl|test("/canli$"))) | (.[0].title // "")[0:100]' 2>/dev/null)
    [ -n "$t" ] && printf 'Şimdi çalıyor: %s' "$t" > "$METIN.tmp" && mv "$METIN.tmp" "$METIN"
    sleep 5
  done
) &

while true; do
  ffmpeg -hide_banner -loglevel warning \
    -re -loop 1 -framerate 30 -i /video/kapak.png \
    -reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 10 -i "$SES_URL" \
    -map 0:v -map 1:a \
    -vf "drawtext=fontfile=$FONT:textfile=$METIN:reload=1:expansion=none:fontcolor=white:fontsize=30:x=(w-text_w)/2:y=h-75" \
    -c:v libx264 -preset veryfast -tune stillimage -pix_fmt yuv420p -r 30 -g 60 -keyint_min 60 \
    -b:v 1500k -maxrate 1500k -bufsize 3000k \
    -c:a aac -b:a 128k -ar 44100 -ac 2 \
    -f flv "$RTMP_URL"
  echo "Yayın bağlantısı koptu, 10 sn sonra yeniden deneniyor…"
  sleep 10
done
