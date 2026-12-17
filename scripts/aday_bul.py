#!/usr/bin/env python3
"""Wikimedia Commons'tan lisansı uygun ADAY kayıtları listeler.

Çıktı: kaynaklar/adaylar.yaml  (hepsi onay: false)
Adaylar otomatik olarak YAYINA GİRMEZ. Biri dinleyip uygun bulursa katalog.yaml'a taşır.
"""
import pathlib
import re
import sys
import time

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from ortak import commons_bilgi, lisans_uygun_mu, ses_ara  # noqa: E402

KOK = pathlib.Path(__file__).resolve().parent.parent

# Commons'ta yapılacak aramalar ve önerilen tür. Tür yalnızca ön tahmindir; dinleyen kişi düzeltir.
ARAMALAR = {
    "Quran recitation": "kuran", "surah": "kuran", "tilawat": "kuran", "Kuran": "kuran", "Qur'an": "kuran",
    "nasheed": "ilahi", "ilahi": "ilahi", "naat": "ilahi", "qasida": "ilahi", "mawlid": "ilahi",
    "khutbah": "sohbet", "hutbe": "sohbet", "Islamic lecture": "sohbet", "vaaz": "sohbet",
}

# Ön filtre: bariz uygunsuzları eler, dinleme yükünü azaltır. Son karar yine dinleyen kişinindir.
ELE = re.compile(r"pronunciation|^File:LL-Q|anthem|marş|instrumental|enstr[üu]mantal|music|müzik|song|şarkı|"
                 r"predigt|sermon|church|kilise|umc|methodist|christ|hristiyan|gospel|hymn|choir|koro|spurgeon", re.I)
# Her tür için başlıkta bulunması gereken İslami anahtar kelimeler.
GEREKLI = {
    "kuran": re.compile(r"sura|suura|surah|qur.?an|kur.?an|koran|tilawa|tilavet|recitation|ayat|aaya|juz|cüz", re.I),
    "ilahi": re.compile(r"nasheed|nasyid|ilahi|maulid|mawlid|mevlid|naat|na.?at|qasida|kaside|salawat|salavat|burda", re.I),
    "sohbet": re.compile(r"khutb|hutbe|jumu|juma|cuma|friday prayer|vaaz|islam|hadith|hadis|sunnah|sünnet|tafsir|tefsir|seerah|siyer", re.I),
}
EN_KISA_SN = 20


def on_eleme(tur: str, baslik: str, sanatci: str, sure) -> str | None:
    """Kayıt bariz uygunsuzsa nedenini, değilse None döndürür."""
    if not sure or sure < EN_KISA_SN:
        return "çok kısa"
    if ELE.search(baslik) or ELE.search(sanatci):
        return "başlıkta müzik/enstrüman/başka din ifadesi"
    if not GEREKLI[tur].search(baslik):
        return "başlıkta İslami anahtar kelime yok"
    return None


def main() -> int:
    katalog = yaml.safe_load((KOK / "kaynaklar" / "katalog.yaml").read_text(encoding="utf-8")) or {}
    mevcut = {k.get("dosya") for k in katalog.get("kayitlar") or []}

    adaylar, gorulen, elenen = [], set(), 0
    for kat, tur in ARAMALAR.items():
        try:
            dosyalar = [d for d in ses_ara(kat) if d not in mevcut and d not in gorulen]
        except RuntimeError as e:
            print(f"Uyarı: {kat}: {e}")
            continue
        gorulen.update(dosyalar)
        bilgi = commons_bilgi(dosyalar) if dosyalar else {}
        for d in dosyalar:
            b = bilgi.get(d) or {}
            if b.get("bulunamadi") or not lisans_uygun_mu(b.get("lisans", "")):
                continue
            if on_eleme(tur, d, b.get("sanatci", ""), b.get("sure_sn")):
                elenen += 1
                continue
            adaylar.append({
                "tur": tur, "kaynak": "commons", "dosya": d,
                "baslik": d.removeprefix("File:").rsplit(".", 1)[0].replace("_", " "),
                "onay": False, "onaylayan": "", "onay_tarihi": "",
                "not": f"Arama: {kat} | Lisans: {b['lisans']} | Sanatçı: {b['sanatci']}"
                       f" | Süre: {round(b['sure_sn'] or 0)} sn | Dinle: {b['sayfa']}",
            })
        print(f"'{kat}': {len(dosyalar)} yeni dosya tarandı")
        time.sleep(2)

    baslik = ("# OTOMATİK ÜRETİLDİ - scripts/aday_bul.py\n"
              "# Bunlar yalnızca ADAY. Dinleyin; enstrüman yoksa (sadece def olabilir) ve içerik sahihse\n"
              "# katalog.yaml'a taşıyıp onay: true, onaylayan ve onay_tarihi alanlarını doldurun.\n")
    (KOK / "kaynaklar" / "adaylar.yaml").write_text(
        baslik + yaml.safe_dump({"adaylar": adaylar}, allow_unicode=True, sort_keys=False, width=200),
        encoding="utf-8")
    print(f"\nÖn filtrede elenen: {elenen}")
    print(f"Toplam {len(adaylar)} lisansı uygun aday -> kaynaklar/adaylar.yaml")
    return 0


if __name__ == "__main__":
    sys.exit(main())
