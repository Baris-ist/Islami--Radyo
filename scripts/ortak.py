"""Ortak yardımcılar: lisans denetimi ve Wikimedia Commons API erişimi."""
import json
import re
import time
import urllib.parse
import urllib.request

API = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "IslamiRadyo/1.0 (https://github.com/Baris-ist/Islami--Radyo; playlist builder)"
TURLER = {"kuran", "ilahi", "sohbet"}


def lisans_uygun_mu(lisans: str) -> bool:
    """Sadece PD, CC0, CC BY ve CC BY-SA kabul edilir. NC/ND ve belirsizler reddedilir."""
    if not lisans:
        return False
    l = lisans.strip().lower().replace("_", " ")
    if re.search(r"\b(nc|nd)\b|non-?commercial|noderiv|fair use|all rights", l):
        return False
    if l in {"cc0", "cc-zero", "cc zero"} or l.startswith("cc0"):
        return True
    if l.startswith("public domain") or l.startswith("pd") or l == "kamu malı":
        return True
    if re.fullmatch(r"cc[ -]by([ -]sa)?([ -]\d(\.\d)?)?( [a-z\-]+)?", l):
        return True
    return False


def _get(params: dict, deneme: int = 4) -> dict:
    params = {**params, "format": "json", "formatversion": "2", "maxlag": "5"}
    url = API + "?" + urllib.parse.urlencode(params)
    for i in range(deneme):
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                veri = r.read().decode("utf-8")
            sonuc = json.loads(veri)
            if "error" in sonuc and sonuc["error"].get("code") == "maxlag":
                raise RuntimeError("maxlag")
            return sonuc
        except Exception as e:  # ağ / hız sınırı: bekle ve tekrar dene
            if i == deneme - 1:
                raise RuntimeError(f"Commons API hatası: {e}") from e
            time.sleep(5 * (i + 1))
    return {}


def _temiz(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html or "")).strip()


def commons_bilgi(basliklar: list[str]) -> dict[str, dict]:
    """Verilen File: başlıkları için url, lisans, sanatçı, süre bilgisi döndürür."""
    sonuc: dict[str, dict] = {}
    for i in range(0, len(basliklar), 40):
        parca = basliklar[i:i + 40]
        veri = _get({
            "action": "query",
            "prop": "imageinfo",
            "titles": "|".join(parca),
            "iiprop": "url|size|mime|mediatype|extmetadata|metadata",
            "iiextmetadatafilter": "LicenseShortName|LicenseUrl|Artist|Credit|ImageDescription",
        })
        normal = {n["from"]: n["to"] for n in veri.get("query", {}).get("normalized", [])}
        for sayfa in veri.get("query", {}).get("pages", []):
            baslik = sayfa["title"]
            if sayfa.get("missing") or not sayfa.get("imageinfo"):
                sonuc[baslik] = {"bulunamadi": True}
                continue
            ii = sayfa["imageinfo"][0]
            em = ii.get("extmetadata", {})
            sure = ii.get("duration")
            if not sure:
                for m in ii.get("metadata") or []:
                    if m.get("name") in ("length", "playtime_seconds"):
                        try:
                            sure = float(m["value"])
                        except (TypeError, ValueError):
                            pass
            sonuc[baslik] = {
                "url": ii.get("url"),
                "sayfa": ii.get("descriptionurl"),
                "mime": ii.get("mime", ""),
                "mediatype": ii.get("mediatype", ""),
                "sure_sn": float(sure) if sure else None,
                "lisans": _temiz(em.get("LicenseShortName", {}).get("value", "")),
                "lisans_url": em.get("LicenseUrl", {}).get("value", ""),
                "sanatci": _temiz(em.get("Artist", {}).get("value", "")) or "Bilinmiyor",
                "aciklama": _temiz(em.get("ImageDescription", {}).get("value", ""))[:300],
            }
        for eski, yeni in normal.items():
            if yeni in sonuc:
                sonuc[eski] = sonuc[yeni]
    return sonuc


def kategori_dosyalari(kategori: str, limit: int = 500) -> list[str]:
    """Bir Commons kategorisindeki ses dosyalarının başlıkları."""
    basliklar, devam = [], {}
    while len(basliklar) < limit:
        veri = _get({
            "action": "query", "list": "categorymembers",
            "cmtitle": kategori if kategori.startswith("Category:") else "Category:" + kategori,
            "cmtype": "file", "cmlimit": "200", **devam,
        })
        for m in veri.get("query", {}).get("categorymembers", []):
            if re.search(r"\.(ogg|oga|opus|mp3|flac|wav|webm)$", m["title"], re.I):
                basliklar.append(m["title"])
        if "continue" not in veri:
            break
        devam = veri["continue"]
        time.sleep(1)
    return basliklar[:limit]


def ses_ara(sorgu: str, limit: int = 100) -> list[str]:
    """Commons'ta ses dosyası arar (dosya ad alanı, yalnızca ses)."""
    basliklar, devam = [], {}
    while len(basliklar) < limit:
        veri = _get({
            "action": "query", "list": "search", "srnamespace": "6",
            "srsearch": f"{sorgu} filetype:audio", "srlimit": "50", **devam,
        })
        basliklar += [m["title"] for m in veri.get("query", {}).get("search", [])]
        if "continue" not in veri:
            break
        devam = veri["continue"]
        time.sleep(1)
    return basliklar[:limit]
