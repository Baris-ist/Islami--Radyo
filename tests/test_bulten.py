import datetime as dt
import email.utils
import json
import pathlib
import sys
import tempfile
import types
import unittest
from unittest import mock

KOK = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / "scripts"))
import bulten  # noqa: E402

UTC = dt.timezone.utc


def tr(saat, dakika=0):
    return dt.datetime(2026, 12, 18, saat, dakika, tzinfo=bulten.TR)


class Dilim(unittest.TestCase):
    def test_tek_saatte_calisinca_sonraki_cift_saat(self):
        self.assertEqual(bulten.sonraki_dilim(tr(13, 35)), tr(14))

    def test_gecikmeli_calisinca_icinde_bulunulan_dilim(self):
        self.assertEqual(bulten.sonraki_dilim(tr(14, 10)), tr(14))

    def test_gece_yarisi(self):
        self.assertEqual(bulten.sonraki_dilim(tr(23, 40)), tr(23, 40).replace(hour=0, minute=0) + dt.timedelta(days=1))


class Toplama(unittest.TestCase):
    def setUp(self):
        self.simdi = dt.datetime(2026, 12, 18, 10, 0, tzinfo=UTC)
        yeni = email.utils.format_datetime(self.simdi - dt.timedelta(hours=2))
        eski = email.utils.format_datetime(self.simdi - dt.timedelta(days=3))
        metin = (KOK / "tests/veri/ornek.rss").read_text(encoding="utf-8")
        self.tmp = tempfile.NamedTemporaryFile("w", suffix=".rss", delete=False, encoding="utf-8")
        self.tmp.write(metin.replace("PUBDATE_YENI", yeni).replace("PUBDATE_ESKI", eski))
        self.tmp.close()

    def test_filtre(self):
        ayar = {"rss": [{"ad": "Örnek Ajans", "url": "file://" + self.tmp.name, "filtre": True}],
                "anahtar_kelimeler": ["diyanet", "cami", "imam", "aksa", "kabe"], "haric_kelimeler": ["imamoğlu"]}
        h = bulten.haberleri_topla(ayar, self.simdi)
        basliklar = [x["baslik"] for x in h]
        self.assertIn("Diyanet İşleri Başkanı cuma hutbesini okudu", basliklar)
        self.assertIn("Mescid-i Aksa'da teravih kılındı", basliklar)       # yayıncı eki temizlendi
        self.assertNotIn("Borsa günü yükselişle kapattı", basliklar)         # dini değil
        self.assertNotIn("İmamoğlu açıklama yaptı", basliklar)               # hariç kelime
        self.assertNotIn("Kabe'de yoğunluk sürüyor", basliklar)              # 24 saatten eski
        self.assertEqual(len(basliklar), 2)                                  # büyük/küçük harf tekrarı atıldı
        aksa = next(x for x in h if "Aksa" in x["baslik"])
        self.assertEqual(aksa["kaynak"], "Yeni Haber")
        self.assertNotIn("<", next(x for x in h if "Diyanet" in x["baslik"])["ozet"])

    def test_sosyal_medya_dislanir(self):
        ayar = {"rss": [{"ad": "Örnek", "url": "file://" + self.tmp.name, "filtre": False}],
                "anahtar_kelimeler": [], "haric_kaynaklar": ["yeni haber"]}
        basliklar = [x["baslik"] for x in bulten.haberleri_topla(ayar, self.simdi)]
        self.assertNotIn("Mescid-i Aksa'da teravih kılındı", basliklar)

    def test_bozuk_kaynak_digerlerini_durdurmaz(self):
        ayar = {"rss": [{"ad": "Bozuk", "url": "file:///yok/boyle-dosya.rss"},
                        {"ad": "Örnek", "url": "file://" + self.tmp.name, "filtre": False}],
                "anahtar_kelimeler": []}
        self.assertGreaterEqual(len(bulten.haberleri_topla(ayar, self.simdi)), 3)


class Metin(unittest.TestCase):
    HABERLER = [{"kaynak": "AA", "baslik": "A", "ozet": "", "link": "l1"},
                {"kaynak": "TRT", "baslik": "B", "ozet": "", "link": "l2"}]

    def _yanit(self, veri, stop="end_turn"):
        return types.SimpleNamespace(stop_reason=stop, content=[
            types.SimpleNamespace(type="thinking", thinking=""),
            types.SimpleNamespace(type="text", text=json.dumps(veri))])

    def _calistir(self, yanit):
        sahte = mock.MagicMock()
        sahte.return_value.beta.messages.create.return_value = yanit
        with mock.patch("anthropic.Anthropic", sahte):
            sonuc = bulten.metin_yaz(self.HABERLER)
        return sonuc, sahte.return_value.beta.messages.create.call_args.kwargs

    def test_gecersiz_kaynak_numarasi_atilir(self):
        sonuc, istek = self._calistir(self._yanit({"haberler": [
            {"kaynak_no": 1, "metin": "AA'nın haberine göre A."},
            {"kaynak_no": 9, "metin": "Uydurma."},
            {"kaynak_no": 2, "metin": "TRT'nin haberine göre B."}]}))
        self.assertEqual([s["kaynak"]["link"] for s in sonuc], ["l1", "l2"])
        self.assertEqual(istek["model"], "claude-opus-5-5")
        self.assertEqual(istek["fallbacks"], "default")
        self.assertEqual(istek["output_config"]["format"]["type"], "json_schema")

    def test_kelime_siniri(self):
        uzun = " ".join(["kelime"] * 200)
        sonuc, _ = self._calistir(self._yanit({"haberler": [
            {"kaynak_no": 1, "metin": uzun}, {"kaynak_no": 2, "metin": uzun}]}))
        self.assertEqual(len(sonuc), 1)

    def test_yarim_yanit_hata(self):
        with self.assertRaises(RuntimeError):
            self._calistir(self._yanit({"haberler": []}, stop="max_tokens"))


class Ssml(unittest.TestCase):
    def test_kacis(self):
        s = bulten.ssml_olustur(["A & B <test>", "İkinci"], "tr-TR-AhmetNeural")
        self.assertIn("A &amp; B &lt;test&gt;", s)
        self.assertIn('<break time="700ms"/>', s)
        import xml.etree.ElementTree as ET
        ET.fromstring(s)  # geçerli XML


if __name__ == "__main__":
    unittest.main()
