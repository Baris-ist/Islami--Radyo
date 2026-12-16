// Saat senkronlu canlı yayın hesabı.
// Tüm dinleyiciler aynı anda aynı kaydın aynı saniyesini duyar: konum = (şimdi - başlangıç) mod toplam süre.
(function (kok) {
  function anlikKayit(playlist, simdiMs) {
    const akis = playlist.akis || [];
    const toplam = akis.reduce((t, k) => t + k.sure_sn, 0);
    if (!akis.length || toplam <= 0) return null;
    const bas = Date.parse(playlist.baslangic);
    let konum = (((simdiMs - bas) / 1000) % toplam + toplam) % toplam;
    for (let i = 0; i < akis.length; i++) {
      if (konum < akis[i].sure_sn) {
        return { indeks: i, kayit: akis[i], ofset: konum, kalan: akis[i].sure_sn - konum };
      }
      konum -= akis[i].sure_sn;
    }
    return { indeks: 0, kayit: akis[0], ofset: 0, kalan: akis[0].sure_sn };
  }
  const api = { anlikKayit };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else kok.Akis = api;
})(this);
