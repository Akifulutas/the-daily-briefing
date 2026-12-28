"""Izole PDF ve belge kanit arabirimi (Gorev 09).

Bu modul ve cekirdek araclar/ HICBIR KOSULDA MinerU import etmez.
Uzak/harici ayristirma yalniz yazma yetkisiz ayri Actions isinde veya izole CLI ile calisir.
OCR varsayilan kapali (`MINERU_OCR=0`).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import date
from typing import Any, Optional

CLI_VARSAYILAN_SAYFA_LIMIT = 10
KIT_VARSAYILAN_SAYFA_LIMIT = 100
OCR_VARSAYILAN = os.environ.get("MINERU_OCR", "0") == "1"


class BelgeOnbellek:
    """Hash bagimli bellek ici/yerel onbellek; yeni belge gelince eski kayit gecersizdir."""

    def __init__(self) -> None:
        self._depo: dict[str, tuple[str, dict[str, Any]]] = {}

    def yaz(self, url: str, belge_hash: str, veri: dict[str, Any]) -> None:
        self._depo[url] = (belge_hash, dict(veri))

    def oku(self, url: str, belge_hash: str) -> Optional[dict[str, Any]]:
        kayit = self._depo.get(url)
        if not kayit or kayit[0] != belge_hash:
            return None
        return dict(kayit[1])


def konum_dogrula(kayit: dict[str, Any], *, hedef_sayfa: int) -> dict[str, Any]:
    """URL fragment (#page=...) yerine guvenilir `konum` alanini (page:N/block:M) kullanir."""
    konum = str(kayit.get("konum") or "")
    m = re.search(r"page:(\d+)", konum)
    if not m:
        return {"ok": False, "sebep": "guvenilir konum alani yok"}
    sayfa_no = int(m[1])
    return {"ok": sayfa_no == hedef_sayfa, "sayfa": sayfa_no, "beklenen": hedef_sayfa}


def sayfa_oku(belge: dict[str, Any], *, sayfa: int = 1, limit: int = 25000) -> dict[str, Any]:
    """Kademeli sayfa okuma: yarim sonuc 'bulunamadi' degildir, `kapsam_eksik=True` doner."""
    sayfalar = belge.get("sayfalar") or {}
    toplam = len(sayfalar)
    anahtar = str(sayfa)
    if anahtar not in sayfalar:
        return {
            "durum": "kapsam_disi",
            "belge_id": belge.get("belge_id"),
            "yetki": belge.get("yetki", "bilinmiyor"),
            "sayfa": sayfa,
            "toplam_sayfa": toplam,
            "metin": "",
            "kapsam_eksik": True,
            "devam": None,
        }
    ham = str(sayfalar[anahtar])
    kesildi = len(ham) > limit
    metin = ham[:limit]
    sonraki = {"sayfa": sayfa + 1, "limit": limit} if sayfa < toplam else None
    kapsam_eksik = kesildi or (toplam > 1 and sayfa < toplam) or (sayfa > 1)
    return {
        "durum": "kismi" if kesildi else "ok",
        "belge_id": belge.get("belge_id"),
        "yetki": belge.get("yetki", "bilinmiyor"),
        "sayfa": sayfa,
        "toplam_sayfa": toplam,
        "metin": metin,
        "kapsam_eksik": kapsam_eksik,
        "devam": sonraki,
    }


def tablo_grafik_uygun(tablo: dict[str, Any], *, beklenen_birim: Optional[str] = None) -> dict[str, Any]:
    """Sentetik/ayristirilmis tablodan otomatik grafik uretim kapisini denetler."""
    satirlar = tablo.get("satirlar") or []
    if not satirlar:
        return {"uygun": False, "sebep": "tablo bos"}
    for s in satirlar:
        if not s.get("etiket") or s.get("deger") is None:
            return {"uygun": False, "sebep": "etiket veya deger baglantisi kopuk"}
    pb = tablo.get("para_birimi")
    if beklenen_birim and pb != beklenen_birim:
        return {"uygun": False, "sebep": f"para birimi uyusmuyor: {pb} != {beklenen_birim}"}
    return {"uygun": True, "dipnot": tablo.get("dipnot", ""), "para_birimi": pb}


def durum_sinifla(meta: dict[str, Any], *, ref_tarih: Optional[str] = None) -> dict[str, Any]:
    """Sifreli, eski veya OCR bekleyen belgeleri acikca siniflar."""
    if meta.get("sifreli"):
        return {"durum": "sifreli", "aciklama": "Sifreli belge; icerik dogrulanamadi."}
    if meta.get("tarih") and ref_tarih:
        try:
            fark = (date.fromisoformat(ref_tarih[:10]) - date.fromisoformat(meta["tarih"][:10])).days
            if fark > 365:
                return {"durum": "eski_belge", "gun_farki": fark}
        except ValueError:
            pass
    if meta.get("taranmis") and not meta.get("ocr_acik", OCR_VARSAYILAN):
        return {"durum": "ocr_kapali", "aciklama": "Taranmis belge icin OCR varsayilan kapalidir."}
    return {"durum": "ok"}


def cli(args: list[str]) -> dict[str, Any]:
    """`brifing.py belge URL --sayfa N --limit M` arabirimi (cevrimdisi/izole sozlesme)."""
    url = args[0] if args else ""
    sayfa = 1
    limit = 25000
    i = 1
    while i < len(args):
        if args[i] == "--sayfa" and i + 1 < len(args):
            sayfa = int(args[i + 1]); i += 2
        elif args[i] == "--limit" and i + 1 < len(args):
            limit = int(args[i + 1]); i += 2
        else:
            i += 1
    bid = "doc-" + hashlib.sha256(url.encode("utf8")).hexdigest()[:12] if url else ""
    return {
        "durum": "izole_is_bekliyor" if url else "eksik_url",
        "belge_id": bid,
        "yetki": "bilinmiyor",
        "sayfa": sayfa,
        "limit": limit,
        "ocr_aktif": OCR_VARSAYILAN,
        "kapsam_eksik": True,
        "devam": None,
        "not": "Cekirdek MinerU import etmez; PDF ayristirma yalniz salt okunur belge.yml isinde yapilir.",
    }
