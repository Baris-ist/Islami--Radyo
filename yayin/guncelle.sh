#!/bin/sh
# Sunucuda çalışır: yayın listesini saatte bir, haber bültenini 5 dakikada bir GitHub'dan çeker.
# Bülten yalnızca güncelse (dilimi son 60 dk içinde başlamış veya önümüzdeki 90 dk içinde başlayacaksa) tutulur;
# eskiyse silinir, böylece Liquidsoap eski haberi asla okumaz.
set -u
: "${M3U_URL:?M3U_URL tanımlı değil}"
: "${BULTEN_URL:?BULTEN_URL tanımlı değil}"
mkdir -p /yayin/bulten
sayac=0
while true; do
  if [ $((sayac % 12)) -eq 0 ]; then
    curl -fsSL "$M3U_URL" -o /tmp/y.m3u && grep -q "^#EXTM3U" /tmp/y.m3u && mv /tmp/y.m3u /yayin/yayin.m3u
  fi
  sayac=$((sayac + 1))

  if curl -fsSL "$BULTEN_URL/bulten.json" -o /tmp/b.json 2>/dev/null; then
    dilim=$(jq -r '.dilim // empty' /tmp/b.json)
    d=$(date -u -d "$dilim" +%s 2>/dev/null || echo 0)
    simdi=$(date -u +%s)
    if [ "$d" -gt $((simdi - 3600)) ] && [ "$d" -lt $((simdi + 5400)) ]; then
      if ! cmp -s /tmp/b.json /yayin/bulten/bulten.json; then
        curl -fsSL "$BULTEN_URL/bulten.mp3" -o /yayin/bulten/yeni.mp3 \
          && mv /yayin/bulten/yeni.mp3 /yayin/bulten/bulten.mp3 \
          && cp /tmp/b.json /yayin/bulten/bulten.json \
          && echo "Yeni bülten indirildi: $dilim"
      fi
    else
      rm -f /yayin/bulten/bulten.mp3 /yayin/bulten/bulten.json
    fi
  fi
  sleep 300
done
