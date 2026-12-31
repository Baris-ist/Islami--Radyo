"""yayin/sesler.sh: indirme, 429 sonrası yeniden deneme, listeden çıkan kaydın silinmesi."""
import http.server
import os
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path

BETIK = Path(__file__).resolve().parents[1] / "yayin" / "sesler.sh"


def sunucu_ac():
    durum = {"engelli": set(), "istekler": []}

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            durum["istekler"].append(self.path)
            engelli = self.path in durum["engelli"]
            govde = b"cok fazla istek" if engelli else b"ses" + self.path.encode()
            self.send_response(429 if engelli else 200)
            self.send_header("Content-Type", "text/html" if engelli or "html" in self.path else "audio/mpeg")
            self.send_header("Content-Length", str(len(govde)))
            self.end_headers()
            self.wfile.write(govde)

        def log_message(self, *a):
            pass

    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    durum["adres"] = f"http://127.0.0.1:{s.server_port}"
    return s, durum


def liste(klasor, sunucu, *adlar):
    satirlar = ["#EXTM3U"]
    for a in adlar:
        satirlar += [f"#EXTINF:10,Okuyan - {a}", f"{sunucu['adres']}/{a}"]
    (klasor / "yayin.m3u").write_text("\n".join(satirlar) + "\n", encoding="utf-8")


def tur(klasor):
    env = {**os.environ, "KLASOR": str(klasor), "TEK_TUR": "1", "ISTEK_ARASI": "0", "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1"}
    subprocess.run(["sh", str(BETIK)], env=env, check=True, timeout=30)
    y = klasor / "yerel.m3u"
    return y.read_text(encoding="utf-8").splitlines() if y.exists() else None


class Sesler(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.klasor = Path(d.name)
        s, self.sunucu = sunucu_ac()
        self.addCleanup(s.server_close)
        self.addCleanup(s.shutdown)

    def test_indirir_ve_tekrar_istemez(self):
        tmp_path, sunucu = self.klasor, self.sunucu
        liste(tmp_path, sunucu, "a", "b")
        y = tur(tmp_path)
        assert y[0] == "#EXTM3U" and y[1] == "#EXTINF:10,Okuyan - a" and y[3] == "#EXTINF:10,Okuyan - b"
        assert Path(y[2]).read_bytes() == b"ses/a" and Path(y[4]).read_bytes() == b"ses/b"
        once = (tmp_path / "yerel.m3u").stat().st_mtime_ns
        tur(tmp_path)
        assert len(sunucu["istekler"]) == 2
        assert (tmp_path / "yerel.m3u").stat().st_mtime_ns == once  # liste boşuna yenilenmez

    def test_429_atlanir_sonra_eklenir(self):
        tmp_path, sunucu = self.klasor, self.sunucu
        sunucu["engelli"].add("/a")
        liste(tmp_path, sunucu, "a", "b", "html")
        y = tur(tmp_path)
        assert [s for s in y if s.startswith("#EXTINF")] == ["#EXTINF:10,Okuyan - b"]
        sunucu["engelli"].clear()
        y = tur(tmp_path)
        assert [s[-1] for s in y if s.startswith("#EXTINF")] == ["a", "b"]

    def test_listeden_cikan_silinir(self):
        tmp_path, sunucu = self.klasor, self.sunucu
        liste(tmp_path, sunucu, "a", "b")
        tur(tmp_path)
        liste(tmp_path, sunucu, "b")
        assert len(tur(tmp_path)) == 3
        tur(tmp_path)
        assert len(list((tmp_path / "sesler").glob("*.mp3"))) == 1

    def test_hepsi_engelliyse_eski_liste_korunur(self):
        tmp_path, sunucu = self.klasor, self.sunucu
        liste(tmp_path, sunucu, "a")
        eski = tur(tmp_path)
        sunucu["engelli"].add("/c")
        liste(tmp_path, sunucu, "c")
        assert tur(tmp_path) == eski and Path(eski[2]).exists()


if __name__ == "__main__":
    unittest.main()
