(function () {
  const TUR_AD = { kuran: "Kur'an-ı Kerim", ilahi: "İlahi", sohbet: "Sohbet", haber: "Haber Bülteni" };
  const $ = (id) => document.getElementById(id);
  const ses = $("ses-oynatici");
  let playlist = null;
  let bulten = null;            // son haber bülteni (bulten/bulten.json)
  let bultenCaliyor = false;
  let calisiyor = false;
  let aktifIndeks = -1;
  let hataSayaci = 0;

  const caldiMi = (b) => localStorage.getItem("calinanBulten") === b.dilim;
  const caldiIsaretle = (b) => localStorage.setItem("calinanBulten", b.dilim);

  function kunyeYaz(parcalar) {
    const kunye = $("kunye");
    kunye.textContent = "";
    parcalar.forEach((p, i) => {
      if (i) kunye.append(" · ");
      if (p.url) {
        const a = document.createElement("a");
        a.href = p.url; a.target = "_blank"; a.rel = "noopener"; a.textContent = p.metin;
        kunye.append(a);
      } else kunye.append(p.metin);
    });
  }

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
    kunyeYaz([{ metin: "Lisans: " + k.lisans, url: k.lisans_url }].concat(k.kaynak_sayfa ? [{ metin: "kaynak", url: k.kaynak_sayfa }] : []));
    const s = playlist.akis[(a.indeks + 1) % playlist.akis.length];
    $("sonraki").textContent = `${TUR_AD[s.tur] || s.tur} — ${s.baslik}`;
    $("cubuk").style.width = (100 * a.ofset / k.sure_sn).toFixed(1) + "%";
    medyaBilgisi(k.baslik, k.sanatci);
  }

  function bultenGoster() {
    $("tur").textContent = TUR_AD.haber;
    $("baslik").textContent = `Saat ${bulten.dilim_tr} haberleri`;
    $("sanatci").textContent = "Haber ajanslarından derlendi · Seslendirme: yapay zekâ";
    kunyeYaz(bulten.kaynaklar.map((k) => ({ metin: k.ad, url: k.link })));
    $("sonraki").textContent = "Bülten sonrası yayına dönülecek";
    const oran = ses.duration ? ses.currentTime / ses.duration : 0;
    $("cubuk").style.width = (100 * oran).toFixed(1) + "%";
    medyaBilgisi(`Saat ${bulten.dilim_tr} haberleri`, "Haber Bülteni");
  }

  function medyaBilgisi(baslik, sanatci) {
    if ("mediaSession" in navigator) {
      navigator.mediaSession.metadata = new MediaMetadata({ title: baslik, artist: sanatci, album: "İslami Radyo · Canlı" });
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

  function bulteniCal(ofset) {
    bultenCaliyor = true;
    aktifIndeks = -1;
    caldiIsaretle(bulten);
    ses.dataset.url = bulten.ses;
    ses.src = bulten.ses + "?d=" + encodeURIComponent(bulten.dilim);
    if (ofset > 0) ses.addEventListener("loadedmetadata", () => { ses.currentTime = Math.min(ofset, ses.duration - 1); }, { once: true });
    ses.play().catch(() => {});
    bultenGoster();
  }

  // Kayıt bittiğinde (veya dinlemeye başlarken) sırası gelen bülten var mı?
  function bultenSirada() {
    return bulten && Akis.bultenUygun(bulten, Date.now(), 60) && !caldiMi(bulten);
  }

  function canliyaGec() {
    bultenCaliyor = false;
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

  function durdur() {
    ses.pause(); ses.removeAttribute("src"); ses.load();
    aktifIndeks = -1; bultenCaliyor = false;
  }

  $("oynat").addEventListener("click", () => {
    calisiyor = !calisiyor;
    $("oynat").textContent = calisiyor ? "❚❚" : "▶";
    $("oynat").setAttribute("aria-label", calisiyor ? "Durdur" : "Dinle");
    if (!calisiyor) { durdur(); goster(Akis.anlikKayit(playlist, Date.now())); return; }
    // Bülten şu an "yayındaysa" (dilim başından itibaren süresi içinde) canlı noktasından katıl.
    const gecen = bulten ? (Date.now() - Date.parse(bulten.dilim)) / 1000 : -1;
    if (bultenSirada() && gecen >= 0 && gecen < bulten.sure_sn) bulteniCal(gecen);
    else canliyaGec();
  });

  $("son-bulten").addEventListener("click", (e) => {
    e.preventDefault();
    if (!bulten) return;
    calisiyor = true;
    $("oynat").textContent = "❚❚";
    bulteniCal(0);
  });

  $("ses").addEventListener("input", (e) => { ses.volume = +e.target.value; });
  ses.volume = 0.9;

  ses.addEventListener("ended", () => {
    if (!bultenCaliyor && bultenSirada()) { bulteniCal(0); return; }
    aktifIndeks = -1;
    canliyaGec();
  });
  ses.addEventListener("playing", () => { hataSayaci = 0; });
  ses.addEventListener("error", () => {
    if (!calisiyor) return;
    if (bultenCaliyor) { canliyaGec(); return; }   // bülten açılamazsa yayına dön
    hataSayaci++;
    setTimeout(() => { aktifIndeks = -1; canliyaGec(); }, Math.min(30000, 2000 * hataSayaci));
  });

  // Ekran her saniye güncellenir; sekme arka plandan dönünce canlıya yeniden hizalanır.
  setInterval(() => {
    if (!playlist) return;
    if (bultenCaliyor) { bultenGoster(); return; }
    const a = Akis.anlikKayit(playlist, Date.now());
    goster(a);
    if (calisiyor && a && a.indeks !== aktifIndeks && ses.paused) canliyaGec();
  }, 1000);
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden && calisiyor && playlist && !bultenCaliyor) canliyaGec();
  });

  function bultenYukle() {
    fetch("bulten/bulten.json?t=" + Math.floor(Date.now() / 300000))
      .then((r) => (r.ok ? r.json() : null))
      .then((b) => {
        bulten = b && b.dilim ? b : null;
        // Son 3 saat içindeki bülten "Son bülteni dinle" ile her an dinlenebilir.
        const taze = bulten && Date.now() - Date.parse(bulten.dilim) < 3 * 3600 * 1000;
        $("son-bulten-alan").hidden = !taze;
        if (taze) $("son-bulten").textContent = `▶ Son haber bülteni (${bulten.dilim_tr})`;
      })
      .catch(() => {});
  }

  function yukle() {
    fetch("playlist.json?t=" + Math.floor(Date.now() / 600000))
      .then((r) => r.json())
      .then((p) => { playlist = p; $("oynat").disabled = false; goster(Akis.anlikKayit(p, Date.now())); })
      .catch(() => { $("baslik").textContent = "Yayın akışı alınamadı, tekrar deneniyor…"; setTimeout(yukle, 10000); });
  }
  yukle();
  bultenYukle();
  setInterval(bultenYukle, 5 * 60 * 1000);
})();
