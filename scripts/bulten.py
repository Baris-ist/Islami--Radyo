#!/usr/bin/env python3
"""2 saatte bir (çift saatlerde, Türkiye saati) dini haber bülteni hazırlar.

1. RSS kaynaklarından son 24 saatin dini haberlerini toplar  (kaynaklar/haber_kaynaklari.yaml)
2. Claude ile, YALNIZCA bu haberlere dayanan, kaynağı belirtilmiş, en fazla 3 dakikalık metin yazdırır
3. Microsoft Azure Neural TTS ile seslendirir
4. cikti/bulten.mp3 + cikti/bulten.json üretir

Ortam değişkenleri: ANTHROPIC_API_KEY, AZURE_SPEECH_KEY, AZURE_SPEECH_REGION, (isteğe bağlı) AZURE_SES
Kullanım:
  python3 scripts/bulten.py --deneme     # sadece haberleri topla ve listele (API kullanmaz)
  python3 scripts/bulten.py --cikti cikti
"""
import argparse
import datetime as dt
import email.utils
import html
import json
import os
import pathlib
import re
import subprocess
import sys
import urllib.request
import xml.etree.ElementTree as ET

import yaml

KOK = pathlib.Path(__file__).resolve().parent.parent
TR = dt.timezone(dt.timedelta(hours=3))  # Türkiye: sabit UTC+3
USER_AGENT = "IslamiRadyo/1.0 (+https://github.com/Baris-ist/Islami--Radyo)"
MODEL = "claude-opus-5-5"
EN_FAZLA_KELIME = 330          # ~2,5 dakika Türkçe konuşma
EN_FAZLA_SURE_SN = 180
SAAT_ADI = {0: "sıfır", 2: "iki", 4: "dört", 6: "altı", 8: "sekiz", 10: "on", 12: "on iki",
            14: "on dört", 16: "on altı", 18: "on sekiz", 20: "yirmi", 22: "yirmi iki"}


# ---------------------------------------------------------------- yardımcılar
def kucuk(s: str) -> str:
    return (s or "").replace("İ", "i").replace("I", "ı").lower()


def temiz(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def sonraki_dilim(simdi: dt.datetime) -> dt.datetime:
    """Bültenin yayınlanacağı bir sonraki çift saat (Türkiye saati)."""
    t = simdi.astimezone(TR).replace(minute=0, second=0, microsecond=0)
    t += dt.timedelta(hours=1 if t.hour % 2 else 2)
    if (t - simdi.astimezone(TR)) > dt.timedelta(hours=1, minutes=30):  # tam dilim başındaysak bu dilimi kullan
        t -= dt.timedelta(hours=2)
    return t


# ---------------------------------------------------------------- 1. haber toplama
def rss_oku(url: str) -> list[dict]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as r:
        kok = ET.fromstring(r.read())
    ogeler = []
    for it in kok.iter("item"):
        g = lambda ad: (it.findtext(ad) or "").strip()  # noqa: E731
        kaynak = it.find("source")
        tarih = None
        if g("pubDate"):
            try:
                tarih = email.utils.parsedate_to_datetime(g("pubDate"))
            except (TypeError, ValueError):
                pass
        baslik = temiz(g("title"))
        yayinci = (kaynak.text or "").strip() if kaynak is not None else ""
        if yayinci and baslik.endswith(" - " + yayinci):  # Google Haberler başlığın sonuna yayıncıyı ekler
            baslik = baslik[: -len(" - " + yayinci)]
        ogeler.append({"baslik": baslik, "ozet": temiz(g("description"))[:600],
                       "link": g("link"), "tarih": tarih, "yayinci": yayinci})
    return ogeler


def haberleri_topla(ayar: dict, simdi: dt.datetime) -> list[dict]:
    kelimeler = [kucuk(k) for k in ayar.get("anahtar_kelimeler", [])]
    haric = [kucuk(k) for k in ayar.get("haric_kelimeler", [])]
    haric_kaynak = [kucuk(k) for k in ayar.get("haric_kaynaklar", [])]
    desen = re.compile(r"(?<![a-zçğıöşü])(" + "|".join(map(re.escape, kelimeler)) + ")") if kelimeler else None
    sinir = simdi - dt.timedelta(hours=24)
    toplu, gorulen = [], set()
    for k in ayar.get("rss", []):
        try:
            ogeler = rss_oku(k["url"])
        except Exception as e:  # bir kaynak çökerse diğerleriyle devam
            print(f"Uyarı: {k['ad']} okunamadı: {e}")
            continue
        alinan = 0
        for o in ogeler:
            if not o["baslik"] or (o["tarih"] and o["tarih"] < sinir):
                continue
            metin = kucuk(o["baslik"] + " " + o["ozet"])
            if any(h in kucuk(o["yayinci"]) for h in haric_kaynak):
                continue
            if any(h in metin for h in haric):
                continue
            if k.get("filtre", True) and not (desen and desen.search(metin)):
                continue
            anahtar = re.sub(r"\W+", "", kucuk(o["baslik"]))[:60]
            if anahtar in gorulen:
                continue
            gorulen.add(anahtar)
            o["kaynak"] = o["yayinci"] or k["ad"]
            toplu.append(o)
            alinan += 1
        print(f"{k['ad']}: {len(ogeler)} haber okundu, {alinan} dini haber alındı")
    toplu.sort(key=lambda o: o["tarih"] or sinir, reverse=True)
    return toplu[:40]


# ---------------------------------------------------------------- 2. metin (Claude)
SISTEM = """Sen bir dini radyonun haber editörüsün. Türkçe, sade, saygılı ve tarafsız bir dille kısa bir haber bülteni hazırlarsın.

Kesin kurallar:
- YALNIZCA sana verilen haber listesindeki bilgileri kullan. Listede olmayan hiçbir bilgi, sayı, isim, tarih, alıntı veya ayrıntı ekleme. Başlıkta yalnızca bir cümlelik bilgi varsa, haberi de o kadar kısa yaz.
- Her haber, kaynağını söyleyerek başlasın; örneğin "Anadolu Ajansı'nın haberine göre, ...".
- Yorum yapma, hüküm veya fetva verme, siyasi görüş bildirme, bir grubu veya mezhebi kötüleme.
- Şiddet içeren haberlerde ayrıntıya girmeden, ölçülü bir dille yalnızca olguyu aktar.
- Siyasi tartışma, parti veya politikacı açıklaması, polemik, eleştiri yazısı, köşe yazısı, reklam, ilan, vefat listesi ve namaz vakti/fiyat listesi gibi haber olmayan içerikleri seçme.
- Önceliği ulusal ajanslara ve kurumsal kaynaklara ver (Anadolu Ajansı, TRT, Diyanet Haber gibi); aynı olayı birden çok kaynak veriyorsa birini seç.
- İslam dünyasından ve Türkiye'den, dinleyiciyi bilgilendiren önemli gelişmeleri seç; yerel ve önemsiz haberleri ancak başka haber yoksa al.
- Dini konulu olmayan haberleri alma. Doğrulanmamış veya iddia niteliğindeki haberleri "iddia edildi" diye belirtmeden aktarma.
- Dinleyiciler için en önemli 4 ile 7 arasında haber seç. Uygun haber azsa daha azını seç; hiç yoksa boş liste döndür.
- Metin yüksek sesle okunacak: kısaltma, parantez, emoji, madde işareti kullanma. Sayıları rakamla yazabilirsin.
- Tüm haberlerin toplamı en fazla {kelime} kelime olsun."""

SEMA = {
    "type": "object",
    "properties": {
        "haberler": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "kaynak_no": {"type": "integer", "description": "Haber listesindeki numara"},
                    "metin": {"type": "string", "description": "Okunacak 1-3 cümlelik haber metni"},
                },
                "required": ["kaynak_no", "metin"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["haberler"],
    "additionalProperties": False,
}


def metin_yaz(haberler: list[dict]) -> list[dict]:
    import anthropic

    liste = "\n\n".join(
        f"[{i}] Kaynak: {h['kaynak']}\nBaşlık: {h['baslik']}\nÖzet: {h['ozet'] or '(yok)'}"
        for i, h in enumerate(haberler, 1)
    )
    client = anthropic.Anthropic()
    try:
        yanit = client.beta.messages.create(
            model=MODEL,
            max_tokens=16000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            output_config={"effort": "medium", "format": {"type": "json_schema", "schema": SEMA}},
            system=SISTEM.format(kelime=EN_FAZLA_KELIME),
            messages=[{"role": "user", "content": f"Son 24 saatin haberleri:\n\n{liste}"}],
        )
    except anthropic.APIStatusError as e:
        raise RuntimeError(f"Claude API hatası ({e.status_code}): {e.message}") from e
    except anthropic.APIConnectionError as e:
        raise RuntimeError("Claude API'ye bağlanılamadı") from e

    if yanit.stop_reason != "end_turn":
        raise RuntimeError(f"Claude yanıtı tamamlanmadı: {yanit.stop_reason}")
    metin = next(b.text for b in yanit.content if b.type == "text")
    secilen = []
    for h in json.loads(metin)["haberler"]:
        n = h.get("kaynak_no")
        if not isinstance(n, int) or not 1 <= n <= len(haberler):
            print(f"Uyarı: geçersiz kaynak numarası atlandı: {n}")
            continue
        secilen.append({"metin": h["metin"].strip(), "kaynak": haberler[n - 1]})
    # kelime sınırı aşılırsa sondaki haberleri at
    while secilen and sum(len(s["metin"].split()) for s in secilen) > EN_FAZLA_KELIME:
        secilen.pop()
    return secilen


# ---------------------------------------------------------------- 3. seslendirme (Azure)
def ssml_olustur(parcalar: list[str], ses: str) -> str:
    govde = '<break time="700ms"/>'.join(html.escape(p, quote=False) for p in parcalar)
    return (f'<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="tr-TR">'
            f'<voice name="{ses}"><prosody rate="-4%">{govde}</prosody></voice></speak>')


def seslendir(ssml: str, hedef: pathlib.Path) -> None:
    anahtar, bolge = os.environ["AZURE_SPEECH_KEY"], os.environ["AZURE_SPEECH_REGION"]
    req = urllib.request.Request(
        f"https://{bolge}.tts.speech.microsoft.com/cognitiveservices/v1",
        data=ssml.encode("utf-8"),
        headers={
            "Ocp-Apim-Subscription-Key": anahtar,
            "Content-Type": "application/ssml+xml",
            "X-Microsoft-OutputFormat": "audio-24khz-96kbitrate-mono-mp3",
            "User-Agent": "IslamiRadyo",
        },
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        hedef.write_bytes(r.read())


def sure_olc(yol: pathlib.Path) -> float:
    cikti = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                            "-of", "default=nw=1:nk=1", str(yol)], capture_output=True, text=True).stdout
    return float(cikti.strip())


# ---------------------------------------------------------------- ana akış
def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--deneme", action="store_true", help="Sadece haberleri topla ve listele")
    p.add_argument("--cikti", default=str(KOK / "cikti"))
    a = p.parse_args()

    simdi = dt.datetime.now(dt.timezone.utc)
    dilim = sonraki_dilim(simdi)
    ayar = yaml.safe_load((KOK / "kaynaklar" / "haber_kaynaklari.yaml").read_text(encoding="utf-8"))
    haberler = haberleri_topla(ayar, simdi)
    print(f"\nBülten saati: {dilim:%Y-%m-%d %H:%M} (TR) · {len(haberler)} aday haber")
    if a.deneme:
        for i, h in enumerate(haberler, 1):
            print(f"  [{i}] {h['kaynak']}: {h['baslik']}")
        return 0
    if len(haberler) < 2:
        print("Yeterli dini haber bulunamadı; bu dilimde bülten yok.")
        return 0

    secilen = metin_yaz(haberler)
    if not secilen:
        print("Claude uygun haber seçmedi; bu dilimde bülten yok.")
        return 0

    acilis = (f"Bismillâhirrahmânirrahîm. Saat {SAAT_ADI[dilim.hour]} haberleri. "
              "Bu bülten, haber ajanslarının haberlerinden yapay zekâ desteğiyle derlenmiştir.")
    kapanis = "Bültenimiz burada sona erdi. Haberlerin ayrıntıları için kaynaklara başvurabilirsiniz. Allah'a emanet olun."
    parcalar = [acilis] + [s["metin"] for s in secilen] + [kapanis]

    cikti = pathlib.Path(a.cikti)
    cikti.mkdir(parents=True, exist_ok=True)
    mp3 = cikti / "bulten.mp3"
    seslendir(ssml_olustur(parcalar, os.environ.get("AZURE_SES", "tr-TR-AhmetNeural")), mp3)
    sure = sure_olc(mp3)
    if sure > EN_FAZLA_SURE_SN + 20:
        print(f"Uyarı: bülten {sure:.0f} sn, hedeften uzun")

    (cikti / "bulten.json").write_text(json.dumps({
        "dilim": dilim.astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z"),
        "dilim_tr": f"{dilim:%H:%M}",
        "uretim": simdi.isoformat().replace("+00:00", "Z"),
        "sure_sn": round(sure, 2),
        "ses": "bulten/bulten.mp3",
        "metin": " ".join(parcalar),
        "kaynaklar": [{"ad": s["kaynak"]["kaynak"], "baslik": s["kaynak"]["baslik"], "link": s["kaynak"]["link"]}
                      for s in secilen],
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nBülten hazır: {len(secilen)} haber, {sure:.0f} sn\n")
    print(" ".join(parcalar))
    return 0


if __name__ == "__main__":
    sys.exit(main())
