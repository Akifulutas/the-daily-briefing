"""Topluluk, video ve gelistirici haber adaptörleri (Gorev 10).

Yalniz acik ve izinli kanallar kullanilir; cerez, tarayici profili, Agent-Reach cekirdek
kurulumu veya dis ses isleme yoktur. Topluluk yorumu hicbir kosulda ana olguya kanit olamaz.
"""
from __future__ import annotations

import html
import re
from typing import Any

KANAL_ONCELIK = ("hn", "github", "ccc", "bluesky", "mastodon", "youtube")
DIS_SES_ISLEME_AKTIF = False

_VTT_ZAMAN_RE = re.compile(r"^((?:\d{2,}:)?\d{2}:\d{2}\.\d{3})[ \t]+-->[ \t]+((?:\d{2,}:)?\d{2}:\d{2}\.\d{3})")
_KONUSMACI_RE = re.compile(r"<v\s+([^>]+)>")
_ETIKET_RE = re.compile(r"<[^>]+>")
_BOT_RE = re.compile(r"\[bot\]$|(?:^|_)bot(?:$|_)|automod|remindme", re.I)


def hn_yorum_suz(yorumlar: list[dict[str, Any]], *, en_cok: int = 5) -> list[dict[str, Any]]:
    """Tekrar, bot ve silinen yorumlari eler; kullanici adlarini saklamaz; olgu kaniti isaretlemez."""
    gorulen: set[str] = set()
    cikti = []
    for y in yorumlar or []:
        if len(cikti) >= en_cok:
            break
        if y.get("deleted") or y.get("dead"):
            continue
        yazar = str(y.get("by") or "")
        if yazar and _BOT_RE.search(yazar):
            continue
        metin = html.unescape(re.sub(r"<[^>]+>", " ", str(y.get("text") or "")))
        metin = re.sub(r"\s+", " ", metin).strip()
        if len(metin) < 12:
            continue
        im = metin.casefold()
        if im in gorulen:
            continue
        gorulen.add(im)
        cikti.append({
            "id": y.get("id"),
            "metin": metin[:500],
            "tur": "topluluk_gorusu",
            "olgu_kaniti": False,
        })
    return cikti


def github_ozet(repo_bilgi: dict[str, Any], readme_metin: str = "") -> dict[str, Any]:
    """GitHub surum notu, lisans ve README'den kisa gelistirici ozeti uretir."""
    temiz_readme = re.sub(r"^#+\s*", "", str(readme_metin or ""), flags=re.M)
    temiz_readme = re.sub(r"\s+", " ", temiz_readme).strip()[:400]
    lisans = ((repo_bilgi.get("license") or {}).get("spdx_id")) or "belirtilmemis"
    return {
        "repo": repo_bilgi.get("full_name", ""),
        "lisans": lisans,
        "surum_notu": str(repo_bilgi.get("body") or "").strip()[:300],
        "readme_ozet": temiz_readme,
    }


def kopya_ele(gonderiler: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Ayni kisinin iki kanaldaki kopya paylasimlarini tekiller."""
    gorulen: set[tuple[str, str]] = set()
    cikti = []
    for g in gonderiler or []:
        anahtar = (str(g.get("kisi_hash") or ""), re.sub(r"\s+", " ", str(g.get("metin") or "")).strip().casefold())
        if anahtar in gorulen:
            continue
        gorulen.add(anahtar)
        cikti.append(g)
    return cikti


def vtt_ayristir(vtt: str, *, dil: str = "", kaynak_turu: str = "manuel", makine_cevirisi: bool = False) -> list[dict[str, Any]]:
    """WebVTT altyazisini zaman damgasi, dil, konusmaci, manuel/otomatik ve ceviri bayragiyla ayristirir."""
    cikti = []
    aktif_zaman = ""
    aktif_son = ""
    icinde = False
    bas = True
    meta = False
    son_metin = ""
    for satir in (vtt or "").splitlines():
        s = satir.strip()
        if not s:
            icinde, bas, meta = False, True, False
            continue
        if bas:
            bas = False
            meta = s in ("NOTE", "STYLE", "REGION") or s.startswith(("NOTE ", "NOTE\t"))
        if meta:
            continue
        m_z = _VTT_ZAMAN_RE.match(s)
        if m_z:
            icinde = True
            aktif_zaman, aktif_son = m_z[1], m_z[2]
            continue
        if not icinde:
            continue
        m_k = _KONUSMACI_RE.search(s)
        konusmaci = m_k[1].strip() if m_k else ""
        temiz = html.unescape(_ETIKET_RE.sub("", s)).strip()
        if not temiz or temiz == son_metin:
            continue
        son_metin = temiz
        cikti.append({
            "zaman": aktif_zaman,
            "bitis": aktif_son,
            "dil": dil,
            "konusmaci": konusmaci,
            "kaynak_turu": kaynak_turu,
            "makine_cevirisi": bool(makine_cevirisi),
            "metin": temiz,
        })
    return cikti


def video_haber_uygun(video: dict[str, Any]) -> dict[str, Any]:
    """Baglanti veya altyazi/resmi metin yoksa basliktan haber cikarmayi reddeder."""
    if not str(video.get("url") or "").strip():
        return {"uygun": False, "sebep": "video baglantisi eksik"}
    if not (str(video.get("resmi_metin") or "").strip() or str(video.get("altyazi") or "").strip()):
        return {"uygun": False, "sebep": "altyazi veya resmi metin yok; basliktan haber cikarilmaz"}
    return {"uygun": True, "oncelik": "resmi_metin" if video.get("resmi_metin") else "altyazi"}


def olgu_kanit_kapisi(kayit: dict[str, Any]) -> dict[str, Any]:
    """Topluluk yorumunu ana olguya kanit sayan her denemeyi reddeder."""
    if kayit.get("tur") == "topluluk_gorusu" or kayit.get("olgu_kaniti") is False:
        return {"kabul": False, "sebep": "topluluk gorusu ana olguya kanit olamaz"}
    return {"kabul": True}


def topla_topluluk(girdi: dict[str, Any], *, bayraklar: dict[str, bool] | None = None) -> dict[str, Any]:
    """Tum kanallar kapaliyken ana yayini hic degistirmez; acik kanalda hata yalitimli calisir."""
    acik = bayraklar or {}
    if not any(acik.get(k) for k in KANAL_ONCELIK):
        return {"hn": [], "github": [], "video": [], "not": "kanallar_kapali"}
    hn_cikti = []
    if acik.get("hn"):
        for konu in (girdi.get("hn") or [])[:5]:
            hn_cikti.append({"id": konu.get("id"), "yorumlar": hn_yorum_suz(konu.get("yorumlar", []), en_cok=5)})
    gh_cikti = [github_ozet(x.get("repo", {}), x.get("readme", "")) for x in (girdi.get("github") or [])] if acik.get("github") else []
    vid_cikti = [v for v in (girdi.get("video") or []) if video_haber_uygun(v)["uygun"]] if acik.get("youtube") else []
    return {"hn": hn_cikti, "github": gh_cikti, "video": vid_cikti, "not": "ok"}
