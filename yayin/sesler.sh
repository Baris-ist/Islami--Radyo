#!/bin/sh
# Sunucuda çalışır: yayin.m3u'daki ses dosyalarını BİR KEZ sunucuya indirir ve Liquidsoap'un
# çaldığı yerel listeyi (yerel.m3u) yazar. Böylece kaynak site "çok fazla istek" (429) dese de yayın susmaz.
#  - İnmemiş kayıt listeye girmez, sonraki turda yeniden denenir.
#  - yayin.m3u'dan çıkarılan (ör. lisansı değişen) kayıt listeden hemen, diskten bir sonraki turda silinir.
set -u
KLASOR="${KLASOR:-/yayin}"
ARALIK="${ARALIK:-300}"            # turlar arası bekleme (sn)
ISTEK_ARASI="${ISTEK_ARASI:-15}"   # iki indirme arası bekleme (sn)
AJAN="${AJAN:-radyo-yayin/1.0}"
SES="$KLASOR/sesler"
LISTE="$KLASOR/yayin.m3u"
YEREL="$KLASOR/yerel.m3u"
mkdir -p "$SES"

dosya_adi() { printf '%s.mp3' "$(printf '%s' "$1" | md5sum | cut -c1-32)"; }

# İnmiş kayıtlardan yerel.m3u yazar; içerik değişmediyse dosyaya dokunmaz (liste baştan başlamasın).
liste_yaz() {
  bilgi=""
  {
    echo "#EXTM3U"
    while IFS= read -r satir || [ -n "$satir" ]; do
      case "$satir" in
        "#EXTINF"*) bilgi="$satir" ;;
        http*)
          ad=$(dosya_adi "$satir")
          if [ -s "$SES/$ad" ]; then
            [ -n "$bilgi" ] && printf '%s\n' "$bilgi"
            printf '%s\n' "$SES/$ad"
          fi
          bilgi="" ;;
      esac
    done < "$LISTE"
  } > "$YEREL.yeni"
  # Hiç kayıt yoksa eldeki listeyi koru: yayın boşa düşmesin.
  if grep -q '^/' "$YEREL.yeni" && ! cmp -s "$YEREL.yeni" "$YEREL"; then
    mv "$YEREL.yeni" "$YEREL"
    echo "Yerel liste güncellendi: $(grep -c '^/' "$YEREL") kayıt"
  else
    rm -f "$YEREL.yeni"
  fi
}

# Ne yayin.m3u'da ne de çalan yerel listede olan dosyaları siler.
temizle() {
  grep '^http' "$LISTE" | while IFS= read -r u; do dosya_adi "$u"; echo; done > "$SES/.gerekli"
  for f in "$SES"/*.mp3; do
    [ -e "$f" ] || continue
    grep -qxF "$(basename "$f")" "$SES/.gerekli" || grep -qxF "$f" "$YEREL" 2>/dev/null || rm -f "$f"
  done
  rm -f "$SES/.gerekli"
}

tur() {
  grep -q '^http' "$LISTE" 2>/dev/null || return 0
  temizle
  liste_yaz
  grep '^http' "$LISTE" > "$SES/.adresler"
  while IFS= read -r u; do
    ad=$(dosya_adi "$u")
    [ -s "$SES/$ad" ] && continue
    tip=$(curl -fsSL -A "$AJAN" --connect-timeout 20 --max-time 900 -o "$SES/.inen" -w '%{content_type}' "$u" 2>/dev/null) || tip=hata
    case "$tip" in
      audio/*|application/ogg*)
        mv "$SES/.inen" "$SES/$ad"
        echo "İndirildi: $u"
        [ -f "$YEREL" ] || liste_yaz ;;   # ilk kayıt iner inmez yayın başlasın
      *) echo "İndirilemedi, sonraki turda denenecek: $u" ;;
    esac
    rm -f "$SES/.inen"
    sleep "$ISTEK_ARASI"
  done < "$SES/.adresler"
  rm -f "$SES/.adresler"
  liste_yaz
}

while true; do
  tur
  [ "${TEK_TUR:-}" = 1 ] && break
  sleep "$ARALIK"
done
