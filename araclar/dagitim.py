"""Atom feed uretimi ve opsiyonel sahte-guvenli bildirim katmani (Gorev 12).

ATOM_AKTIF varsayilan kapali (`0`). ElementTree ile gecerli Atom 1.0 XML uretir.
Gercek dis bildirim gonderilmez; yalniz acik yetki + hedef verilince gelecekte kullanilir.
"""
from __future__ import annotations

import os
import xml.etree.ElementTree as ET
from datetime import datetime
from typing import Any, Callable, Optional

import ag as AG

ATOM_NS = "http://www.w3.org/2005/Atom"
ATOM_AKTIF_VARSAYILAN = os.environ.get("ATOM_AKTIF", "0") == "1"
MAX_GIRIS = 30
TEMEL_URL = "https://akifulutas.github.io/the-daily-briefing/"
DIL_DOSYA = {"mix": "feed.xml", "tr": "feed-tr.xml", "de": "feed-de.xml", "en": "feed-en.xml"}


def _temel_dogrula(temel_url: str) -> str:
    taban = (temel_url or "").strip().rstrip("/") + "/"
    if not taban.startswith("https://"):
        raise ValueError(f"Atom temel URL https:// olmali: {temel_url!r}")
    return taban


def _zaman_dogrula(zaman: str) -> str:
    dt = datetime.fromisoformat(str(zaman).replace("Z", "+00:00"))
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError(f"Atom updated alani saat dilimi icermeli: {zaman!r}")
    return str(zaman)


def alternate_baglantilar(temel_url: str = TEMEL_URL) -> list[tuple[str, str]]:
    taban = _temel_dogrula(temel_url)
    return [
        ("The Daily Briefing (Mix)", taban + "feed.xml"),
        ("The Daily Briefing (Türkçe)", taban + "feed-tr.xml"),
        ("The Daily Briefing (Deutsch)", taban + "feed-de.xml"),
        ("The Daily Briefing (English)", taban + "feed-en.xml"),
    ]


def _giris_id(tarih: str, dilim: str, temel_url: str) -> str:
    """Kisa sayi ve ayni sayinin guncellemesi ikinci kayit olusturmasin diye tarih+dilim kimligi."""
    taban = _temel_dogrula(temel_url).rstrip("/")
    return f"{taban}/edition/{tarih}-{dilim}"


def atom_uret(sayilar: list[dict[str, Any]], *, dil: str = "tr", temel_url: str = TEMEL_URL) -> str:
    """Son 30 sayiyi dilim bazinda tekillestirerek ElementTree ile Atom 1.0 XML uretir."""
    if dil not in DIL_DOSYA:
        raise ValueError(f"Desteklenmeyen Atom dili: {dil!r}")
    taban = _temel_dogrula(temel_url)
    dosya = DIL_DOSYA[dil]
    alan_dil = "tr" if dil == "mix" else dil
    tekil: dict[str, dict[str, Any]] = {}
    for s in sayilar or []:
        anahtar = f"{s['tarih']}-{s['dilim']}"
        # Kisa sayi tam sayinin yerini almaz; guncelleme ayni anahtari yeniler
        if anahtar in tekil and s.get("kisa") and not tekil[anahtar].get("kisa"):
            continue
        tekil[anahtar] = s

    sirali = sorted(tekil.values(), key=lambda x: (x["tarih"], 1 if x["dilim"] == "aksam" else 0), reverse=True)[:MAX_GIRIS]
    ET.register_namespace("", ATOM_NS)
    feed = ET.Element(f"{{{ATOM_NS}}}feed")
    ET.SubElement(feed, f"{{{ATOM_NS}}}id").text = f"{taban}{dosya}"
    ET.SubElement(feed, f"{{{ATOM_NS}}}title").text = f"The Daily Briefing ({dil.upper()})"
    ET.SubElement(feed, f"{{{ATOM_NS}}}link", {"rel": "self", "href": f"{taban}{dosya}"})
    ET.SubElement(feed, f"{{{ATOM_NS}}}link", {"rel": "alternate", "href": taban})
    guncel = _zaman_dogrula(sirali[0].get("guncelleme", "2026-12-28T08:00:00+01:00")) if sirali else "2026-12-28T08:00:00+01:00"
    ET.SubElement(feed, f"{{{ATOM_NS}}}updated").text = guncel

    for s in sirali:
        entry = ET.SubElement(feed, f"{{{ATOM_NS}}}entry")
        ET.SubElement(entry, f"{{{ATOM_NS}}}id").text = _giris_id(s["tarih"], s["dilim"], taban)
        baslik = s["baslik"][alan_dil] if isinstance(s.get("baslik"), dict) else str(s.get("baslik") or s["tarih"])
        ozet = s["ozet"][alan_dil] if isinstance(s.get("ozet"), dict) else str(s.get("ozet") or "")
        arsiv = str(s.get("arsiv_dosya") or "")
        sorgu = "" if dil == "mix" else f"?lang={dil}"
        href = f"{taban}archive/{arsiv}{sorgu}" if arsiv else f"{taban}{sorgu}"
        ET.SubElement(entry, f"{{{ATOM_NS}}}title").text = baslik
        ET.SubElement(entry, f"{{{ATOM_NS}}}link", {"rel": "alternate", "href": href})
        ET.SubElement(entry, f"{{{ATOM_NS}}}updated").text = _zaman_dogrula(s.get("guncelleme") or guncel)
        ET.SubElement(entry, f"{{{ATOM_NS}}}summary").text = ozet

    return '<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(feed, encoding="unicode")


def ek_feed_dosyalari(sayilar: list[dict[str, Any]], *, temel_url: str = TEMEL_URL) -> dict[str, str]:
    """ATOM_AKTIF aciksa uretilecek dort Atom dosyasini dondurur."""
    return {dosya: atom_uret(sayilar, dil=dil, temel_url=temel_url) for dil, dosya in DIL_DOSYA.items()}


class BildirimIstemcisi:
    """Tekrar engelli, gizli deger maskeleyen ve basarisizligi yayina tasimayan bildirim istemcisi."""

    def __init__(self, gonderici: Optional[Callable[[str, dict[str, Any]], bool]] = None):
        self._gonderici = gonderici
        self._gonderilen: set[str] = set()

    def gonder(self, kimlik: str, hedef_url: str, basliklar: list[str]) -> dict[str, Any]:
        maskeli = AG.scrub_url_credentials(hedef_url)
        if kimlik in self._gonderilen:
            return {"ok": True, "durum": "tekrar_atlandi", "hedef_maskeli": maskeli, "yayin_korundu": True}
        if self._gonderici is None:
            return {"ok": False, "durum": "kapali", "hedef_maskeli": maskeli, "yayin_korundu": True}
        try:
            yuk = {"kimlik": kimlik, "basliklar": [str(b)[:140] for b in (basliklar or [])[:3]]}
            tamam = bool(self._gonderici(hedef_url, yuk))
            if tamam:
                self._gonderilen.add(kimlik)
            return {"ok": tamam, "durum": "gonderildi" if tamam else "reddedildi", "hedef_maskeli": maskeli, "yayin_korundu": True}
        except Exception as exc:
            return {
                "ok": False,
                "durum": "hata",
                "hata": AG.scrub_url_credentials(str(exc))[:200],
                "hedef_maskeli": maskeli,
                "yayin_korundu": True,
            }
