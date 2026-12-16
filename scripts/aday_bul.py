#!/usr/bin/env python3
"""Wikimedia Commons'tan lisansı uygun ADAY kayıtları listeler.

Çıktı: kaynaklar/adaylar.yaml  (hepsi onay: false)
Adaylar otomatik olarak YAYINA GİRMEZ. Biri dinleyip uygun bulursa katalog.yaml'a taşır.
"""
import pathlib
import sys
import time

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from ortak import commons_bilgi, kategori_dosyalari, lisans_uygun_mu  # noqa: E402

KOK = pathlib.Path(__file__).resolve().parent.parent

# Taranacak kategoriler ve önerilen tür. Tür yalnızca bir ön tahmindir; dinleyen kişi düzeltir.
KATEGORILER = {
    "Audio files of Quran recitations": "kuran",
    "Quran recitations": "kuran",
    "Audio files of Adhan": "kuran",
    "Nasheeds": "ilahi",
    "Ilahi": "ilahi",
    "Audio files of Islamic sermons": "sohbet",
    "Khutbah": "sohbet",
}


def main() -> int:
    katalog = yaml.safe_load((KOK / "kaynaklar" / "katalog.yaml").read_text(encoding="utf-8")) or {}
    mevcut = {k.get("dosya") for k in katalog.get("kayitlar") or []}

    adaylar, gorulen = [], set()
    for kat, tur in KATEGORILER.items():
        try:
            dosyalar = [d for d in kategori_dosyalari(kat) if d not in mevcut and d not in gorulen]
        except RuntimeError as e:
            print(f"Uyarı: {kat}: {e}")
            continue
        gorulen.update(dosyalar)
        bilgi = commons_bilgi(dosyalar) if dosyalar else {}
        for d in dosyalar:
            b = bilgi.get(d) or {}
            if b.get("bulunamadi") or not lisans_uygun_mu(b.get("lisans", "")):
                continue
            adaylar.append({
                "tur": tur, "kaynak": "commons", "dosya": d,
                "baslik": d.removeprefix("File:").rsplit(".", 1)[0].replace("_", " "),
                "onay": False, "onaylayan": "", "onay_tarihi": "",
                "not": f"Commons kategorisi: {kat} | Lisans: {b['lisans']} | Sanatçı: {b['sanatci']}"
                       f" | Süre: {round(b['sure_sn'] or 0)} sn | Dinle: {b['sayfa']}",
            })
        print(f"{kat}: {len(dosyalar)} dosya tarandı")
        time.sleep(2)

    baslik = ("# OTOMATİK ÜRETİLDİ - scripts/aday_bul.py\n"
              "# Bunlar yalnızca ADAY. Dinleyin; enstrüman yoksa (sadece def olabilir) ve içerik sahihse\n"
              "# katalog.yaml'a taşıyıp onay: true, onaylayan ve onay_tarihi alanlarını doldurun.\n")
    (KOK / "kaynaklar" / "adaylar.yaml").write_text(
        baslik + yaml.safe_dump({"adaylar": adaylar}, allow_unicode=True, sort_keys=False, width=200),
        encoding="utf-8")
    print(f"\nToplam {len(adaylar)} lisansı uygun aday -> kaynaklar/adaylar.yaml")
    return 0


if __name__ == "__main__":
    sys.exit(main())
