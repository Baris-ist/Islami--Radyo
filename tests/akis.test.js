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
console.log("akis.js testleri geçti");
