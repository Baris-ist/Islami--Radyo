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
  // Haber bülteni: çift saatlerde (Türkiye saati, sabit UTC+3) başlayan dilim.
  const SAAT = 3600 * 1000;
  function bultenDilimi(simdiMs) {
    const trSaat = Math.floor((simdiMs + 3 * SAAT) / SAAT);   // Türkiye saatiyle geçen saat sayısı
    const ciftSaat = trSaat - (((trSaat % 2) + 2) % 2);
    return ciftSaat * SAAT - 3 * SAAT;                         // UTC ms
  }
  // Bülten bu dilime aitse ve dilim başından beri 'pencere' süresi geçmediyse çalınabilir.
  function bultenUygun(bulten, simdiMs, pencereDk) {
    if (!bulten || !bulten.dilim) return false;
    const dilim = bultenDilimi(simdiMs);
    return Date.parse(bulten.dilim) === dilim && simdiMs - dilim < (pencereDk || 60) * 60000;
  }
  const api = { anlikKayit, bultenDilimi, bultenUygun };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else kok.Akis = api;
})(this);
