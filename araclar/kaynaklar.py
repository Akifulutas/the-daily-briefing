"""Kayipsiz kaynak kayit defteri ve kaynak saglik izleme (Gorev 05).

Erisim sagligi (HTTP/bos/kesik/bekleme/regressed) ile editoryel guvenilirlik
(tur/sahip/tuzuk) ayri tutulur. Ham icerik, ozel sorgu veya parola saklanmaz.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import topla as T

SAGLIK_DOSYA = "kaynak_saglik.json"
MAX_GUNLUK_GUN = 30
SEMA_SURUMU = 1


def defter_oku(metin: Optional[str] = None) -> list[dict[str, Any]]:
    """topla.F satirlarini kayipsiz okur; ayni URL farkli masalarda silinmez."""
    ham = T.F if metin is None else metin
    kayitlar = []
    for idx, satir in enumerate(ham.splitlines(), 1):
        p = satir.split()
        if len(p) < 6:
            continue
        masa, saat_s, tur, sahip, ad = p[:5]
        url = p[-1]
        parser = p[5][1:] if len(p) > 6 and p[5].startswith("@") else "rss"
        saat = int(saat_s)
        ritim = "gunluk" if saat <= 36 else ("haftalik" if saat >= 120 else "olay_bazli")
        kayitlar.append({
            "satir_no": idx,
            "anahtar": f"{masa}:{ad}",
            "masa": masa,
            "saat": saat,
            "ritim": ritim,
            "tur": tur,
            "sahip": sahip,
            "ad": ad,
            "parser": parser,
            "url": url,
            "aktif": True,
        })
    return kayitlar


def saglik_yukle(yol: str = SAGLIK_DOSYA) -> dict[str, Any]:
    if not os.path.exists(yol):
        return {"schema_version": SEMA_SURUMU, "kaynaklar": {}}
    try:
        with open(yol, encoding="utf8") as f:
            veri = json.load(f)
        if not isinstance(veri, dict):
            return {"schema_version": SEMA_SURUMU, "kaynaklar": {}}
        veri.setdefault("schema_version", SEMA_SURUMU)
        veri.setdefault("kaynaklar", {})
        return veri
    except (OSError, ValueError):
        return {"schema_version": SEMA_SURUMU, "kaynaklar": {}}


def saglik_kaydet(veri: dict[str, Any], yol: str = SAGLIK_DOSYA) -> None:
    with open(yol, "w", encoding="utf8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=1, sort_keys=True)


def _ritim(saat: int) -> str:
    if saat <= 36:
        return "gunluk"
    if saat >= 120:
        return "haftalik"
    return "olay_bazli"


def _guvenilirlik_etiketi(tur: str) -> str:
    """Sagliktan ayri olarak kaynak turune dayali baslangic guvenilirlik etiketi."""
    return {"K": "resmi_kurum", "D": "kamu_medyasi", "U": "uzman_yayin", "H": "haber_medyasi", "I": "ilgi_sinyali"}.get(tur, "bilinmiyor")


def saglik_guncelle(mevcut: dict[str, Any], sonuclar: list[dict[str, Any]], *, simdi: Optional[datetime] = None) -> dict[str, Any]:
    """Iki ardisik turda ilk/son basari, ardisik hata, regressed ve 30 gunluk sinirli toplami korur."""
    an = simdi or datetime.now(timezone.utc)
    an_iso = an.isoformat()
    gun = str(an.date())
    eski_map = dict((mevcut or {}).get("kaynaklar", {}))
    yeni_map = dict(eski_map)
    kesim = str((an - timedelta(days=MAX_GUNLUK_GUN)).date())

    for s in sonuclar:
        anahtar = f"{s['masa']}:{s['ad']}"
        eski = dict(eski_map.get(anahtar, {}))
        durum = s.get("durum", "hata")
        onceki = eski.get("son_durum", "")
        degisim = eski.get("degisim_zamani", "")
        if durum != onceki:
            degisim = an_iso

        saat = int(s.get("h", 24))
        ritim = s.get("ritim") or _ritim(saat)
        basarili = durum == "ok"
        regressed = bool(onceki == "ok" and not basarili)
        ardisik = 0 if basarili else int(eski.get("ardisik_hata", 0)) + 1
        ilk_basari = eski.get("ilk_basari", "")
        son_basari = eski.get("son_basari", "")
        if basarili:
            ilk_basari = ilk_basari or an_iso
            son_basari = an_iso

        bekle_sn = float(s.get("bekle_sn") or 0.0)
        bekleme_sonu = (an + timedelta(seconds=bekle_sn)).isoformat() if bekle_sn > 0 else eski.get("bekleme_sonu", "")

        son_kayit = s.get("son_kayit") or eski.get("son_kayit", "")
        yas_saat = None
        if son_kayit:
            try:
                yas_saat = round((an - datetime.fromisoformat(son_kayit.replace("Z", "+00:00"))).total_seconds() / 3600, 1)
            except ValueError:
                yas_saat = None

        gunluk = {k: v for k, v in (eski.get("gunluk") or {}).items() if k >= kesim}
        g_sat = dict(gunluk.get(gun, {"ok": 0, "hata": 0, "kayit": 0}))
        g_sat["ok" if basarili else "hata"] += 1
        g_sat["kayit"] += int(s.get("kayit", 0))
        gunluk[gun] = g_sat

        yeni_map[anahtar] = {
            "ad": s["ad"],
            "masa": s["masa"],
            "sahip": s.get("sahip", "bilinmiyor"),
            "ritim": ritim,
            "guvenilirlik": _guvenilirlik_etiketi(s.get("tur", "")),
            "ilk_basari": ilk_basari,
            "son_basari": son_basari,
            "ardisik_hata": ardisik,
            "bekleme_sonu": bekleme_sonu,
            "son_kayit": son_kayit,
            "son_kayit_yasi_saat": yas_saat,
            "kayit_sayisi": int(s.get("kayit", 0)),
            "son_durum": durum,
            "onceki_durum": onceki,
            "son_hata_kodu": "" if basarili else str(s.get("hata_kodu", "UPSTREAM_BROKEN")),
            "regressed": regressed,
            "degisim_zamani": degisim,
            "gunluk": gunluk,
        }

    return {"schema_version": SEMA_SURUMU, "guncellendi": an_iso, "kaynaklar": yeni_map}


def alarm_listesi(saglik: dict[str, Any], *, simdi: Optional[datetime] = None) -> list[dict[str, Any]]:
    """Yayin ritmine (gunluk/haftalik/olay_bazli) gore yalniz gercek sorunlari alarm olarak uretir."""
    alarmlar = []
    for anahtar, k in sorted((saglik or {}).get("kaynaklar", {}).items()):
        kod = k.get("son_hata_kodu", "")
        if k.get("son_durum") != "ok":
            alarmlar.append({
                "anahtar": anahtar,
                "tur": "regressed" if k.get("regressed") else "erisim_hatasi",
                "kod": kod or "UPSTREAM_BROKEN",
                "ardisik_hata": k.get("ardisik_hata", 0),
                "ritim": k.get("ritim"),
            })
            continue
        # Gecerli bos gun haftalik/olay_bazli kaynaklarda alarm degildir
        if k.get("kayit_sayisi", 0) > 0 and not k.get("son_kayit"):
            alarmlar.append({"anahtar": anahtar, "tur": "tarih_yok", "kod": "MISSING_DATE", "ritim": k.get("ritim")})
            continue
        yas = k.get("son_kayit_yasi_saat")
        if yas is not None:
            esik = {"gunluk": 36, "olay_bazli": 120, "haftalik": 240}.get(k.get("ritim", "gunluk"), 48)
            if yas > esik:
                alarmlar.append({"anahtar": anahtar, "tur": "bayat", "kod": "STALE", "yas_saat": yas, "ritim": k.get("ritim")})
    return alarmlar
