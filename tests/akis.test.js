const assert = require("assert");
const { anlikKayit } = require("../web/akis.js");
const p = { baslangic: "2025-01-01T00:00:00Z", akis: [{ sure_sn: 100 }, { sure_sn: 50 }] };
const t0 = Date.parse(p.baslangic);
assert.strictEqual(anlikKayit(p, t0).indeks, 0);
assert.strictEqual(anlikKayit(p, t0 + 120e3).indeks, 1);
assert.strictEqual(Math.round(anlikKayit(p, t0 + 120e3).ofset), 20);
assert.strictEqual(anlikKayit(p, t0 + 150e3).indeks, 0);           // döngü başa sarar
assert.strictEqual(anlikKayit(p, t0 - 10e3).indeks, 1);            // başlangıçtan önce de çalışır
assert.strictEqual(anlikKayit({ ...p, akis: [] }, t0), null);      // boş akış
const { bultenDilimi, bultenUygun } = require("../web/akis.js");
// TR 14:25 (UTC 11:25) -> dilim TR 14:00 = UTC 11:00
assert.strictEqual(new Date(bultenDilimi(Date.parse("2026-12-18T11:25:00Z"))).toISOString(), "2026-12-18T11:00:00.000Z");
// TR 15:59 (UTC 12:59) -> dilim yine TR 14:00
assert.strictEqual(new Date(bultenDilimi(Date.parse("2026-12-18T12:59:00Z"))).toISOString(), "2026-12-18T11:00:00.000Z");
// TR 00:10 (UTC önceki gün 21:10) -> dilim TR 00:00 = UTC 21:00
assert.strictEqual(new Date(bultenDilimi(Date.parse("2026-12-17T21:10:00Z"))).toISOString(), "2026-12-17T21:00:00.000Z");
const b = { dilim: "2026-12-18T11:00:00Z" };
assert.strictEqual(bultenUygun(b, Date.parse("2026-12-18T11:10:00Z")), true);
assert.strictEqual(bultenUygun(b, Date.parse("2026-12-18T11:40:00Z")), true);   // pencere (60 dk) içinde
assert.strictEqual(bultenUygun(b, Date.parse("2026-12-18T12:05:00Z")), false);   // pencere geçti
assert.strictEqual(bultenUygun(b, Date.parse("2026-12-18T13:05:00Z")), false);   // eski bülten
assert.strictEqual(bultenUygun(null, Date.now()), false);
console.log("akis.js testleri geçti");
