import pathlib, sys, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
from ortak import lisans_uygun_mu
from derle import akisi_diz, dogrula, mp3_turevi


class Lisans(unittest.TestCase):
    def test_kabul(self):
        for l in ["CC0", "Public domain", "PD-self", "CC BY 4.0", "CC BY-SA 3.0", "CC BY-SA 4.0 de", "cc-by-sa-4.0"]:
            self.assertTrue(lisans_uygun_mu(l), l)

    def test_ret(self):
        for l in ["", "CC BY-NC 4.0", "CC BY-ND 4.0", "CC BY-NC-SA 3.0", "Fair use", "All rights reserved", "GFDL", "izinle"]:
            self.assertFalse(lisans_uygun_mu(l), l)


class Akis(unittest.TestCase):
    def test_sablon_ve_kayipsizlik(self):
        k = [{"tur": t, "id": i} for i, t in enumerate(["ilahi"] * 3 + ["kuran"] * 2 + ["sohbet"])]
        s = akisi_diz(k, ["kuran", "ilahi", "sohbet", "ilahi"])
        self.assertEqual([x["tur"] for x in s], ["kuran", "ilahi", "sohbet", "ilahi", "kuran", "ilahi"])
        self.assertEqual(sorted(x["id"] for x in s), list(range(6)))

    def test_onaysiz_yayina_girmez(self):
        kat = {"kayitlar": [
            {"tur": "ilahi", "kaynak": "commons", "dosya": "File:A.ogg", "onay": False},
            {"tur": "ilahi", "kaynak": "commons", "dosya": "File:B.ogg", "onay": "true", "onaylayan": "x"},
            {"tur": "ilahi", "kaynak": "commons", "dosya": "File:C.ogg", "onay": True},
            {"tur": "muzik", "kaynak": "commons", "dosya": "File:D.ogg", "onay": True, "onaylayan": "x"},
            {"tur": "ilahi", "kaynak": "yerel", "dosya": "e.mp3", "onay": True, "onaylayan": "x", "lisans": "CC BY-NC 4.0",
             "sanatci": "x", "izin_belgesi": "x"},
        ]}
        akis, ret = dogrula(kat, cevrimdisi=True)
        self.assertEqual(akis, [])
        self.assertEqual(len(ret), 5)

    def test_mp3_turevi(self):
        self.assertEqual(mp3_turevi("https://upload.wikimedia.org/wikipedia/commons/a/ab/X.ogg"),
                         "https://upload.wikimedia.org/wikipedia/commons/transcoded/a/ab/X.ogg/X.ogg.mp3")
        self.assertEqual(mp3_turevi("https://upload.wikimedia.org/wikipedia/commons/a/ab/X.ogg?utm_source=commons.wikimedia.org"),
                         "https://upload.wikimedia.org/wikipedia/commons/transcoded/a/ab/X.ogg/X.ogg.mp3")


if __name__ == "__main__":
    unittest.main()
