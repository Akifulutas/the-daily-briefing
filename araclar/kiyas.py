"""Ayni girdilerde eski ve yeni olay kumeleme / secici karsilastirma araci (Gorev 13).

Cevrimdisi calisir; ag veya dis bagimlilik kullanmaz.
Kullanim:
  python3 araclar/kiyas.py --ham ham.json [--aday adaylar.json] [--json]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from typing import Any

KOK = os.path.dirname(os.path.abspath(__file__))
if KOK not in sys.path:
    sys.path.insert(0, KOK)

import olay as O
import profiller as PR
import uret as U


def _kayit_normalize(ham: list[Any]) -> list[tuple[Any, ...]]:
    cikti: list[tuple[Any, ...]] = []
    for r in ham or []:
        t = r[0]
        if isinstance(t, str):
            t = datetime.fromisoformat(t.replace("Z", "+00:00"))
            if t.tzinfo is None:
                t = t.replace(tzinfo=timezone.utc)
        satir = (t, *r[1:])
        if len(satir) < 8:
            satir = satir + ("",) * (8 - len(satir))
        cikti.append(satir)
    return cikti


def _eski_secici(adaylar: list[dict[str, Any]], kota: int = 60) -> list[str]:
    """Eski siralama: yalniz yayin sayisi ve bolum onceligiyle ilk N kimlik."""
    def skor(a: dict[str, Any]) -> tuple[int, int]:
        yayin = int(a.get("yayin_say") or len(a.get("yayin") or []))
        oncelik = 1 if a.get("bolum") in ("kriz", "hayat") else 0
        return (-oncelik, -yayin)

    return [str(a.get("id") or "") for a in sorted(adaylar, key=skor)[:kota]]


def kiyasla(ham_kayitlar: list[Any], adaylar: list[dict[str, Any]] | None = None, *, kota: int = 60) -> dict[str, Any]:
    """Ayni girdi uzerinde eski vs yeni kumeleme ve secici farklarini hesaplar."""
    norm = _kayit_normalize(ham_kayitlar or [])
    kume_ozet = dict(O.eski_yeni_kiyas(norm))
    kume_son = O.kumele(norm)
    iz = O.iz_denetle(norm, kume_son)
    kume_ozet["iz_eksik_sayisi"] = len(iz["eksik"])
    sonuc: dict[str, Any] = {
        "kumeleme": kume_ozet,
        "secici": None,
        "not": "200 cift etiketli kiymetsiz sonuc varsayilan OLAY_V2=0 kararini degistirmez.",
    }
    if adaylar is not None:
        eski_id = _eski_secici(adaylar, kota=kota)
        asama = PR.secim_asamalari(adaylar, kota=kota)
        yeni_id = [str(a.get("id") or "") for a in asama["zorunlu_gundem"] + asama["ilk_60"]]
        eski_set, yeni_set = set(eski_id), set(yeni_id)
        sonuc["secici"] = {
            "eski_adet": len(eski_id),
            "yeni_adet": len(yeni_id),
            "zorunlu_gundem": len(asama["zorunlu_gundem"]),
            "gozden_kacan_12": len(asama["gozden_kacan_12"]),
            "eksik_ilgi_sayisi": len(asama.get("eksik_ilgi_kaydi", [])),
            "yalniz_eskide": sorted(eski_set - yeni_set),
            "yalniz_yenide": sorted(yeni_set - eski_set),
            "ortak": len(eski_set & yeni_set),
        }
    return sonuc


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Eski ve yeni olay/secici cevrimdisi kiyas araci")
    ap.add_argument("--ham", required=True, help="Ham haber kayitlari JSON dosyasi (topla.grupla bicimi)")
    ap.add_argument("--aday", help="Opsiyonel secici adaylari JSON dosyasi")
    ap.add_argument("--kota", type=int, default=60, help="Secici ilk kota siniri (varsayilan 60)")
    ap.add_argument("--json", action="store_true", help="Tek JSON nesnesi olarak stdout yaz")
    ns = ap.parse_args(argv)

    with open(ns.ham, encoding="utf8") as f:
        ham = json.load(f)
    aday = None
    if ns.aday:
        with open(ns.aday, encoding="utf8") as f:
            aday = json.load(f)
    rapor = kiyasla(ham, aday, kota=ns.kota)
    if ns.json:
        print(json.dumps(rapor, ensure_ascii=False, indent=2))
    else:
        k = rapor["kumeleme"]
        print(f"Kumeleme | eski={k.get('eski_kume_sayisi')} yeni={k.get('yeni_kume_sayisi')} celiski={k.get('celiski_sayisi')} kayip_iz={k.get('iz_eksik_sayisi')}")
        if rapor["secici"]:
            s = rapor["secici"]
            print(f"Secici   | eski={s['eski_adet']} yeni={s['yeni_adet']} ortak={s['ortak']} zorunlu={s['zorunlu_gundem']} gozden_kacan={s['gozden_kacan_12']}")
        print(rapor["not"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
