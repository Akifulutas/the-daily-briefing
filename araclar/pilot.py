"""Kaynak genisletme pilot adaptörleri (Gorev 06).

Tum pilot kaynaklar varsayilan KAPALIDIR (`aktif: False`). Her kaynak kendi bayragiyla
acilir/kapatilir. Kesif sayfalari hicbir kosulda kanit sayilmaz; once gercek belge acilir.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from typing import Any, Optional
from urllib.parse import urljoin

import ag as AG
import topla as T

_PILOT_DEFTER = {
    # Dalga 1: kesif sayfasi -> tarihli ozgun belge baglantisi
    "EPDK": {"dalga": 1, "aktif": False, "masa": "EKO", "tur": "K", "sahip": "EPDK", "yontem": "kesif", "url": "https://www.epdk.gov.tr/", "bayrak": "PILOT_EPDK"},
    "BTK": {"dalga": 1, "aktif": False, "masa": "HAK", "tur": "K", "sahip": "BTK", "yontem": "kesif", "url": "https://www.btk.gov.tr/", "bayrak": "PILOT_BTK"},
    "Aachen": {"dalga": 1, "aktif": False, "masa": "NRW", "tur": "K", "sahip": "StadtAachen", "yontem": "kesif", "url": "https://www.aachen.de/", "bayrak": "PILOT_AACHEN"},
    "ASEAG": {"dalga": 1, "aktif": False, "masa": "NRW", "tur": "K", "sahip": "ASEAG", "yontem": "kesif", "url": "https://www.aseag.de/", "bayrak": "PILOT_ASEAG"},
    # Dalga 2: kurum / teknik / bilim adaptörleri
    "RKI": {"dalga": 2, "aktif": False, "masa": "BILIM", "tur": "K", "sahip": "RKI", "yontem": "rss", "url": "https://www.rki.de/", "bayrak": "PILOT_RKI"},
    "BA": {"dalga": 2, "aktif": False, "masa": "HAK", "tur": "K", "sahip": "Bundesagentur", "yontem": "kesif", "url": "https://www.arbeitsagentur.de/", "bayrak": "PILOT_BA"},
    "DWD": {"dalga": 2, "aktif": False, "masa": "NRW", "tur": "K", "sahip": "DWD", "yontem": "dwd", "url": "https://www.dwd.de/", "bayrak": "PILOT_DWD"},
    "Quanta": {"dalga": 2, "aktif": False, "masa": "BILIM", "tur": "U", "sahip": "Quanta", "yontem": "rss", "url": "https://www.quantamagazine.org/feed/", "bayrak": "PILOT_QUANTA"},
    "LWN": {"dalga": 2, "aktif": False, "masa": "TEK", "tur": "U", "sahip": "LWN", "yontem": "rss", "url": "https://lwn.net/headlines/rss", "bayrak": "PILOT_LWN"},
    "vLLM": {"dalga": 2, "aktif": False, "masa": "AI", "tur": "K", "sahip": "vLLM", "yontem": "github_atom", "url": "https://github.com/vllm-project/vllm/releases.atom", "bayrak": "PILOT_VLLM"},
    # Kapali aday RSS / Atom havuzu
    "Krebs": {"dalga": 3, "aktif": False, "masa": "GUV", "tur": "U", "sahip": "Krebs", "yontem": "rss", "url": "https://krebsonsecurity.com/feed/", "bayrak": "PILOT_KREBS"},
    "Schneier": {"dalga": 3, "aktif": False, "masa": "GUV", "tur": "U", "sahip": "Schneier", "yontem": "rss", "url": "https://www.schneier.com/feed/atom/", "bayrak": "PILOT_SCHNEIER"},
    "SemiAnalysis": {"dalga": 3, "aktif": False, "masa": "MUH", "tur": "U", "sahip": "SemiAnalysis", "yontem": "rss", "url": "https://semianalysis.com/feed/", "bayrak": "PILOT_SEMIANALYSIS"},
    "RustReleases": {"dalga": 3, "aktif": False, "masa": "MUH", "tur": "K", "sahip": "Rust", "yontem": "github_atom", "url": "https://github.com/rust-lang/rust/releases.atom", "bayrak": "PILOT_RUST"},
    "KiCadReleases": {"dalga": 3, "aktif": False, "masa": "MUH", "tur": "K", "sahip": "KiCad", "yontem": "github_atom", "url": "https://github.com/KiCad/kicad-source-mirror/releases.atom", "bayrak": "PILOT_KICAD"},
}

_TARIH_METIN_RE = re.compile(r"\b(\d{4}-\d{2}-\d{2}|\d{1,2}\.\d{1,2}\.\d{4})\b")


def pilot_kayit_defteri() -> dict[str, dict[str, Any]]:
    return {k: dict(v) for k, v in _PILOT_DEFTER.items()}


def kesif_ayristir(ad: str, html_metin: str, temel_url: str) -> list[dict[str, Any]]:
    """Kesif sayfasindan yalniz tarihli ozgun belge baglantilarini cikarir; kanit olarak kullanilamaz."""
    bilgi = _PILOT_DEFTER.get(ad, {"sahip": ad, "tur": "K", "masa": "DUNYA"})
    gorulen: set[str] = set()
    cikti = []
    for href, metin in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', html_metin or "", re.S | re.I):
        baslik = T.duz(metin)
        if not _TARIH_METIN_RE.search(baslik) and not _TARIH_METIN_RE.search(href):
            continue
        tam_url = AG.sunum_url(urljoin(temel_url, href))
        anahtar = AG.url_anahtari(tam_url)
        if not tam_url.startswith(("http://", "https://")) or anahtar in gorulen:
            continue
        gorulen.add(anahtar)
        m_tarih = _TARIH_METIN_RE.search(baslik) or _TARIH_METIN_RE.search(href)
        tarih_s = m_tarih[1] if m_tarih else ""
        if "." in tarih_s:
            g, a, y = tarih_s.split(".")
            tarih_s = f"{y}-{a.zfill(2)}-{g.zfill(2)}"
        cikti.append({
            "kaynak": ad,
            "sahip": bilgi["sahip"],
            "masa": bilgi["masa"],
            "baslik": baslik[:180],
            "tarih": tarih_s,
            "nihai_url": tam_url,
            "icerik_turu": "html",
            "tur": "kesif_adayi",
            "kanit_olabilir": False,
        })
    return cikti


def dwd_ayristir(sarmal: dict[str, Any], *, bolge: str = "", simdi: Optional[datetime] = None) -> list[dict[str, Any]]:
    """DWD sabit sarmalini saat dilimi, bitis, bolge ve tekrar denetimiyle ayristirir."""
    an = simdi or datetime.now(timezone.utc)
    gorulen: set[str] = set()
    cikti = []
    for w in (sarmal or {}).get("warnings", []):
        wid = str(w.get("id") or "").strip()
        if not wid or wid in gorulen:
            continue
        b_ad = str(w.get("regionName") or "")
        if bolge and bolge.casefold() not in b_ad.casefold():
            continue
        bitis_s = str(w.get("end") or "")
        bitis = T.when(bitis_s) if bitis_s else None
        if bitis is not None and bitis < an:
            continue
        gorulen.add(wid)
        cikti.append({
            "id": wid,
            "baslik": str(w.get("headline") or "").strip(),
            "bolge": b_ad,
            "baslangic": str(w.get("start") or ""),
            "bitis": bitis_s,
            "sahip": "DWD",
            "kanit_olabilir": True,
        })
    return cikti


def github_surum_ayristir(atom_xml: str) -> list[dict[str, Any]]:
    """GitHub Atom surum akisini kararli / on_surum / ayna olarak siniflar."""
    gorulen: set[str] = set()
    cikti = []
    for dt, baslik, url, _ in T.rss(atom_xml or ""):
        u = AG.sunum_url(url)
        k = AG.url_anahtari(u)
        if not u or k in gorulen:
            continue
        gorulen.add(k)
        alt = (baslik + " " + u).lower()
        if "mirror" in alt:
            tur = "ayna"
        elif re.search(r"(?:^|[-_.])(rc|alpha|beta|pre|nightly|dev)\d*", alt):
            tur = "on_surum"
        else:
            tur = "kararli"
        cikti.append({
            "baslik": baslik,
            "tarih": dt.isoformat() if dt else "",
            "nihai_url": u,
            "surum_turu": tur,
            "icerik_turu": "rss",
        })
    return cikti


def pilot_calistir_golge(veri_haritasi: dict[str, dict[str, Any]], *, simdi: Optional[datetime] = None) -> dict[str, Any]:
    """Hata yalitimli golge pilot calistirmasi; HTTP, gecerli kayit ve son 72s ayri sayilir."""
    an = simdi or datetime.now(timezone.utc)
    durumlar: dict[str, dict[str, Any]] = {}
    for ad, veri in veri_haritasi.items():
        if veri.get("hata"):
            durumlar[ad] = {"durum": "hata", "hata": veri["hata"], "http": veri.get("http", 0), "gecerli_kayit": 0, "son_72s": 0}
            continue
        try:
            xml = veri.get("html") or ""
            ogeler = list(T.rss(xml))
            gecerli = [(d, t, u) for d, t, u, _ in ogeler if d and t and u]
            son_72 = [x for x in gecerli if an - timedelta(hours=72) <= x[0] <= an + timedelta(hours=1)]
            durumlar[ad] = {
                "durum": "ok" if gecerli else "bos",
                "http": veri.get("http", 200),
                "gecerli_kayit": len(gecerli),
                "son_72s": len(son_72),
            }
        except Exception as exc:
            durumlar[ad] = {"durum": "hata", "hata": type(exc).__name__, "http": veri.get("http", 0), "gecerli_kayit": 0, "son_72s": 0}
    return {
        "durumlar": durumlar,
        "geri_alma": "Tum pilot kaynak bayraklarini (PILOT_*=0) kapat; topla.F degismedi.",
        "not": "Yalniz 14 sayilik golgede olculmus ek katkisi olan kaynak etkinlestirilmelidir.",
    }
