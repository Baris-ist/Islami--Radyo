#!/usr/bin/env python3
"""Kataloğu doğrular ve yayın akışını üretir.

Çıktılar:
  web/playlist.json   -> web oynatıcı (saat senkronlu canlı yayın)
  yayin/yayin.m3u     -> Liquidsoap/Icecast sunucusu
  rapor (stdout)      -> neyin neden yayından düştüğü

Kullanım: python3 scripts/derle.py [--katalog kaynaklar/katalog.yaml] [--cevrimdisi]
"""
import argparse
import json
import pathlib
import subprocess
import sys
import urllib.parse

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from ortak import TURLER, commons_bilgi, lisans_uygun_mu  # noqa: E402

KOK = pathlib.Path(__file__).resolve().parent.parent
TARAYICI_UYUMLU = ("audio/mpeg", "audio/mp3")


def temiz_url(url: str) -> str:
    """Commons'un eklediği takip parametrelerini (?utm_source=...) atar."""
    return (url or "").split("?", 1)[0]


def mp3_turevi(url: str) -> str | None:
    """Commons, ses dosyalarının MP3 dönüşümünü sunar (Safari/iOS uyumu için)."""
    onek = "https://upload.wikimedia.org/wikipedia/commons/"
    url = temiz_url(url)
    if not url or not url.startswith(onek):
        return None
    yol = url[len(onek):]
    ad = yol.rsplit("/", 1)[-1]
    return f"{onek}transcoded/{yol}/{ad}.mp3"


def ffprobe_sure(yol_veya_url: str) -> float | None:
    try:
        cikti = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=nw=1:nk=1", yol_veya_url],
            capture_output=True, text=True, timeout=120,
        ).stdout.strip()
        return float(cikti) if cikti else None
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


def akisi_diz(kayitlar: list[dict], sablon: list[str]) -> list[dict]:
    """Şablona göre (ör. kuran, ilahi, sohbet, ilahi) türleri sırayla dizer.
    Bir tür biterse kalan türlerle devam eder; hiçbir kayıt atlanmaz veya tekrarlanmaz."""
    kuyruk = {t: [k for k in kayitlar if k["tur"] == t] for t in TURLER}
    sablon = [t for t in sablon if t in TURLER] or ["kuran", "ilahi", "sohbet"]
    sirali: list[dict] = []
    while any(kuyruk.values()):
        for t in sablon:
            if kuyruk[t]:
                sirali.append(kuyruk[t].pop(0))
    return sirali


def dogrula(katalog: dict, cevrimdisi: bool = False) -> tuple[list[dict], list[str]]:
    kabul, ret = [], []
    kayitlar = katalog.get("kayitlar") or []

    commons_basliklar = [k["dosya"] for k in kayitlar
                         if k.get("kaynak") == "commons" and k.get("onay") is True and k.get("dosya")]
    bilgi = {} if cevrimdisi or not commons_basliklar else commons_bilgi(commons_basliklar)

    gorulen = set()
    for k in kayitlar:
        ad = k.get("baslik") or k.get("dosya") or "?"
        tur, kaynak = k.get("tur"), k.get("kaynak")

        if k.get("onay") is not True:
            ret.append(f"[ONAYSIZ] {ad}: dinlenip onaylanmadı")
            continue
        if not k.get("onaylayan"):
            ret.append(f"[ONAYSIZ] {ad}: 'onaylayan' alanı boş")
            continue
        if tur not in TURLER:
            ret.append(f"[HATA] {ad}: geçersiz tür '{tur}'")
            continue
        if k.get("dosya") in gorulen:
            ret.append(f"[TEKRAR] {ad}: aynı dosya katalogda birden fazla")
            continue
        gorulen.add(k.get("dosya"))

        if kaynak == "commons":
            if cevrimdisi:
                ret.append(f"[ATLANDI] {ad}: çevrimdışı modda Commons lisansı doğrulanamaz")
                continue
            b = bilgi.get(k["dosya"]) or {}
            if not b or b.get("bulunamadi"):
                ret.append(f"[YOK] {ad}: Commons'ta bulunamadı (silinmiş olabilir)")
                continue
            if b.get("mediatype") not in ("AUDIO", "VIDEO") and not b.get("mime", "").startswith("audio/"):
                ret.append(f"[HATA] {ad}: ses dosyası değil ({b.get('mime')})")
                continue
            if not lisans_uygun_mu(b["lisans"]):
                ret.append(f"[LİSANS] {ad}: '{b['lisans']}' kabul edilen lisanslardan değil")
                continue
            sure = b.get("sure_sn") or ffprobe_sure(b["url"])
            if not sure or sure < 5:
                ret.append(f"[HATA] {ad}: süre okunamadı")
                continue
            b["url"] = temiz_url(b["url"])
            kaynaklar = [b["url"]] if b["mime"] in TARAYICI_UYUMLU else [b["url"], mp3_turevi(b["url"])]
            kabul.append({
                "tur": tur, "baslik": k.get("baslik") or k["dosya"],
                "sanatci": b["sanatci"], "lisans": b["lisans"], "lisans_url": b["lisans_url"],
                "kaynak_sayfa": b["sayfa"], "sure_sn": round(sure, 2),
                "ses": [u for u in kaynaklar if u],
            })

        elif kaynak == "yerel":
            eksik = [a for a in ("sanatci", "lisans", "izin_belgesi") if not k.get(a)]
            if eksik:
                ret.append(f"[HATA] {ad}: yerel kayıtta eksik alan: {', '.join(eksik)}")
                continue
            if not lisans_uygun_mu(k["lisans"]):
                ret.append(f"[LİSANS] {ad}: '{k['lisans']}' kabul edilmiyor")
                continue
            dosya = KOK / "web" / "ses" / k["dosya"]
            if not dosya.is_file():
                ret.append(f"[YOK] {ad}: {dosya.relative_to(KOK)} bulunamadı")
                continue
            sure = k.get("sure_sn") or ffprobe_sure(str(dosya))
            if not sure:
                ret.append(f"[HATA] {ad}: süre okunamadı")
                continue
            kabul.append({
                "tur": tur, "baslik": k.get("baslik") or k["dosya"],
                "sanatci": k["sanatci"], "lisans": k["lisans"], "lisans_url": k.get("lisans_url", ""),
                "kaynak_sayfa": k.get("kaynak_sayfa", ""), "sure_sn": round(float(sure), 2),
                "ses": ["ses/" + urllib.parse.quote(k["dosya"])],
            })
        else:
            ret.append(f"[HATA] {ad}: geçersiz kaynak '{kaynak}' (commons | yerel)")

    return akisi_diz(kabul, katalog.get("akis_sablonu") or []), ret


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--katalog", default=str(KOK / "kaynaklar" / "katalog.yaml"))
    p.add_argument("--cevrimdisi", action="store_true", help="Ağ kullanmadan (yalnızca yerel kayıtlar)")
    p.add_argument("--site-url", default="", help="m3u'daki yerel dosyalar için site kök adresi")
    a = p.parse_args()

    katalog = yaml.safe_load(pathlib.Path(a.katalog).read_text(encoding="utf-8")) or {}
    akis, ret = dogrula(katalog, a.cevrimdisi)

    toplam = sum(k["sure_sn"] for k in akis)
    (KOK / "web" / "playlist.json").write_text(json.dumps({
        "baslangic": "2025-01-01T00:00:00Z",  # saat senkronu için sabit referans; değiştirmeyin
        "toplam_sure_sn": round(toplam, 2),
        "akis": akis,
    }, ensure_ascii=False, indent=1), encoding="utf-8")

    satirlar = ["#EXTM3U"]
    for k in akis:
        url = k["ses"][-1] if k["ses"][-1].startswith("http") else a.site_url.rstrip("/") + "/" + k["ses"][-1]
        satirlar.append(f'#EXTINF:{int(k["sure_sn"])},{k["sanatci"]} - {k["baslik"]}'.replace("\n", " "))
        satirlar.append(url)
    (KOK / "yayin" / "yayin.m3u").write_text("\n".join(satirlar) + "\n", encoding="utf-8")

    print(f"Yayında: {len(akis)} kayıt, toplam {toplam/3600:.2f} saat")
    for t in sorted(TURLER):
        print(f"  {t}: {sum(1 for k in akis if k['tur'] == t)}")
    if ret:
        print(f"\nYayına alınmayan {len(ret)} kayıt:")
        print("\n".join("  " + r for r in ret))
    return 0


if __name__ == "__main__":
    sys.exit(main())
