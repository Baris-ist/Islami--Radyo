(function () {
  const TUR_AD = { kuran: "Kur'an-ı Kerim", ilahi: "İlahi", sohbet: "Sohbet" };
  const $ = (id) => document.getElementById(id);
  const ses = $("ses-oynatici");
  let playlist = null;
  let calisiyor = false;
  let aktifIndeks = -1;
  let hataSayaci = 0;

  function goster(a) {
    if (!a) {
      $("tur").textContent = "Hazırlanıyor";
      $("baslik").textContent = "Yayın akışı henüz hazır değil";
      $("sanatci").textContent = "Onaylı kayıtlar eklendiğinde yayın otomatik başlar.";
      $("oynat").disabled = true;
      return;
    }
    const k = a.kayit;
    $("tur").textContent = TUR_AD[k.tur] || k.tur;
    $("baslik").textContent = k.baslik;
    $("sanatci").textContent = k.sanatci;
    const kunye = $("kunye");
    kunye.textContent = "";
    const lis = document.createElement(k.lisans_url ? "a" : "span");
    lis.textContent = k.lisans;
    if (k.lisans_url) { lis.href = k.lisans_url; lis.target = "_blank"; lis.rel = "noopener"; }
    kunye.append("Lisans: ", lis);
    if (k.kaynak_sayfa) {
      const kay = document.createElement("a");
      kay.href = k.kaynak_sayfa; kay.target = "_blank"; kay.rel = "noopener"; kay.textContent = "kaynak";
      kunye.append(" · ", kay);
    }
    const s = playlist.akis[(a.indeks + 1) % playlist.akis.length];
    $("sonraki").textContent = `${TUR_AD[s.tur] || s.tur} — ${s.baslik}`;
    $("cubuk").style.width = (100 * a.ofset / k.sure_sn).toFixed(1) + "%";
    if ("mediaSession" in navigator) {
      navigator.mediaSession.metadata = new MediaMetadata({ title: k.baslik, artist: k.sanatci, album: "İslami Radyo · Canlı" });
    }
  }

  function kaynakSec(k) {
    // Tarayıcının çalabildiği ilk biçimi seç (Safari Ogg çalamazsa MP3 dönüşümü).
    for (const u of k.ses) {
      const uz = u.split("?")[0].split(".").pop().toLowerCase();
      const mime = { mp3: "audio/mpeg", ogg: "audio/ogg", oga: "audio/ogg", opus: "audio/ogg; codecs=opus", webm: "audio/webm", wav: "audio/wav", flac: "audio/flac" }[uz];
      if (!mime || ses.canPlayType(mime)) return u;
    }
    return k.ses[k.ses.length - 1];
  }

  function canliyaGec() {
    const a = Akis.anlikKayit(playlist, Date.now());
    goster(a);
    if (!a || !calisiyor) return;
    const url = kaynakSec(a.kayit);
    if (aktifIndeks !== a.indeks || ses.dataset.url !== url) {
      aktifIndeks = a.indeks;
      ses.dataset.url = url;
      ses.src = url;
    }
    const hizala = () => {
      const b = Akis.anlikKayit(playlist, Date.now());
      if (b && b.indeks === aktifIndeks && Math.abs(ses.currentTime - b.ofset) > 3) ses.currentTime = b.ofset;
    };
    if (ses.readyState >= 1) hizala(); else ses.addEventListener("loadedmetadata", hizala, { once: true });
    ses.play().catch(() => {});
  }

  $("oynat").addEventListener("click", () => {
    calisiyor = !calisiyor;
    $("oynat").textContent = calisiyor ? "❚❚" : "▶";
    $("oynat").setAttribute("aria-label", calisiyor ? "Durdur" : "Dinle");
    if (calisiyor) canliyaGec(); else { ses.pause(); ses.removeAttribute("src"); ses.load(); aktifIndeks = -1; }
  });
  $("ses").addEventListener("input", (e) => { ses.volume = +e.target.value; });
  ses.volume = 0.9;

  ses.addEventListener("ended", () => { aktifIndeks = -1; canliyaGec(); });
  ses.addEventListener("playing", () => { hataSayaci = 0; });
  ses.addEventListener("error", () => {
    // Kayıt açılamazsa kısa süre sonra yeniden dene; tekrarlarsa sıradakine geçilene kadar bekle.
    if (!calisiyor) return;
    hataSayaci++;
    setTimeout(() => { aktifIndeks = -1; canliyaGec(); }, Math.min(30000, 2000 * hataSayaci));
  });

  // Ekran her saniye güncellenir; sekme arka plandan dönünce canlıya yeniden hizalanır.
  setInterval(() => {
    if (!playlist) return;
    const a = Akis.anlikKayit(playlist, Date.now());
    goster(a);
    if (calisiyor && a && a.indeks !== aktifIndeks && ses.paused) canliyaGec();
  }, 1000);
  document.addEventListener("visibilitychange", () => { if (!document.hidden && calisiyor && playlist) canliyaGec(); });

  function yukle() {
    fetch("playlist.json?t=" + Math.floor(Date.now() / 600000))
      .then((r) => r.json())
      .then((p) => { playlist = p; $("oynat").disabled = false; goster(Akis.anlikKayit(p, Date.now())); })
      .catch(() => { $("baslik").textContent = "Yayın akışı alınamadı, tekrar deneniyor…"; setTimeout(yukle, 10000); });
  }
  yukle();
})();
