"""Golge olay ve iddia ayrimi (Gorev 04).

topla.grupla() islevini bozmadan calisir. OLAY_V2=0 varsayilan olarak kapalidir;
200 cift etiketli kiyas tamamlanmadan otomatik birlesme varsayilan acilmaz.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from collections import Counter
from typing import Any

import ag as AG
import topla as T

VARSAYILAN_ESIK = {
    "benzerlik": 0.34,
    "cekirdek_min": 2,
    "zaman_penceresi_saat": 72,
    "kritik_yayin_min": 2,
}

# Agsiz ve modelsiz cok dilli kanonik yer / kurum / kavram esleme
_KANONIK = (
    ("sirbistan", re.compile(r"\b(?:sırbistan|sirbistan|serbien|serbia)", re.I)),
    ("turkiye", re.compile(r"\b(?:türkiye|turkiye|türkei|turkey)", re.I)),
    ("almanya", re.compile(r"\b(?:almanya|deutschland|germany)", re.I)),
    ("van", re.compile(r"\bvan\b", re.I)),
    ("ege", re.compile(r"\b(?:ege|ägäis|aegean)", re.I)),
    ("berlin", re.compile(r"\bberlin", re.I)),
    ("aachen", re.compile(r"\baachen", re.I)),
    ("ecb", re.compile(r"\b(?:ecb|ezb|avrupa merkez bankası)", re.I)),
    ("fed", re.compile(r"\b(?:fed\b|federal reserve)", re.I)),
    ("tcmb", re.compile(r"\b(?:tcmb|türkiye cumhuriyet merkez bankası)", re.I)),
    ("bundesbank", re.compile(r"\bbundesbank", re.I)),
    ("deutschlandticket", re.compile(r"\bdeutschlandticket", re.I)),
    ("secim", re.compile(r"\b(?:seçim|secim|wahl|election)", re.I)),
    ("deprem", re.compile(r"\b(?:deprem|sarsıntı|erdbeben|earthquake)", re.I)),
    ("faiz", re.compile(r"\b(?:faiz|leitzins|zins|interest rate|rate cut)", re.I)),
    ("grev", re.compile(r"\b(?:grev|streik|strike)", re.I)),
    ("zam", re.compile(r"\b(?:zam|preiserhöhung|price hike)", re.I)),
)

_BELIRSIZ_KURUM_RE = re.compile(r"\b(?:merkez bankası|merkez bankasi|zentralbank|central bank)\b", re.I)
_YER_LISTE = ("sirbistan", "turkiye", "almanya", "van", "ege", "berlin", "aachen")
_KURUM_LISTE = ("ecb", "fed", "tcmb", "bundesbank")

_DURUM_RE = (
    ("iptal", re.compile(r"\b(?:iptal|abgesagt|cancelled|withdrawn|geri çekildi)\b", re.I)),
    ("baslangic", re.compile(r"\b(?:başladı|başlıyor|yürürlüğe|in kraft|started|began|took effect)\b", re.I)),
    ("kabul", re.compile(r"\b(?:kabul edildi|onaylandı|beschlossen|passed|approved)\b", re.I)),
    ("teklif", re.compile(r"\b(?:tasarı|teklif|entwurf|draft|proposal)\b", re.I)),
)
_YON_RE = (
    ("artis", re.compile(r"\b(?:arttı|yükseldi|zam|stieg|increase|hike|up)\b", re.I)),
    ("dusus", re.compile(r"\b(?:düştü|indi|indirdi|sank|cut|down|lower)\b", re.I)),
)
_MAG_RE = re.compile(r"\b([3-9][.,]\d)\b")
_SAAT_RE = re.compile(r"\b(\d{2}:\d{2})\b")
_DONEM_RE = re.compile(r"\b(20\d\d(?:-\d\d)?)\b")


def ozellik_cikar(baslik: str) -> dict[str, Any]:
    """Yer, kurum, donem, durum, yon, buyukluk ve saat alanlarini cevrimdisi cikarir."""
    met = str(baslik or "")
    kavram = {ad for ad, rx in _KANONIK if rx.search(met)}
    kurum = sorted(k for k in _KURUM_LISTE if k in kavram)
    yer = sorted(y for y in _YER_LISTE if y in kavram)
    durum = sorted(ad for ad, rx in _DURUM_RE if rx.search(met))
    yon = sorted(ad for ad, rx in _YON_RE if rx.search(met))
    belirsiz_kurum = bool(_BELIRSIZ_KURUM_RE.search(met)) and not kurum
    buyukluk = [m.replace(",", ".") for m in _MAG_RE.findall(met)]
    saatler = _SAAT_RE.findall(met)
    donem = sorted(set(_DONEM_RE.findall(met)))
    return {
        "kavram": sorted(kavram),
        "yer": yer,
        "kurum": kurum,
        "durum": durum,
        "yon": yon,
        "belirsiz_kurum": belirsiz_kurum,
        "buyukluk": buyukluk,
        "saatler": saatler,
        "donem": donem,
    }


def _belge_anahtari(r) -> str:
    return AG.url_anahtari(r[6]) or str(r[5])


def _olay_id_uret(belgeler: list, ozellikler: dict[str, Any]) -> str:
    """Baslik guncellemesi event_id degistirmesin diye belge URL/cekirdek uzerinden kararli kimlik."""
    ilk_url = sorted(_belge_anahtari(r) for r in belgeler)[0]
    cekirdek = "|".join([
        ilk_url,
        ",".join(ozellikler.get("yer", [])),
        ",".join(ozellikler.get("kurum", [])),
    ])
    return "ev-" + hashlib.sha1(cekirdek.encode("utf8")).hexdigest()[:12]


def _birlestirilebilir_mi(oz_a: dict[str, Any], oz_b: dict[str, Any], r_a, r_b, esik: dict[str, Any]) -> tuple[bool, str]:
    """Ortak cekirdek ve karsitliklari denetler; Van/Ege, ECB/Fed, iki ayri deprem ayrilir."""
    # Farkli belirgin yer -> ayri olay
    if oz_a["yer"] and oz_b["yer"] and set(oz_a["yer"]).isdisjoint(oz_b["yer"]):
        return False, "farkli_yer"
    # Farkli belirgin kurum -> ayri olay
    if oz_a["kurum"] and oz_b["kurum"] and set(oz_a["kurum"]).isdisjoint(oz_b["kurum"]):
        return False, "farkli_kurum"
    # Ayni yerde farkli buyukluk ve farkli saatli iki deprem -> ayri olay
    if "deprem" in oz_a["kavram"] and "deprem" in oz_b["kavram"]:
        if oz_a["buyukluk"] and oz_b["buyukluk"] and set(oz_a["buyukluk"]).isdisjoint(oz_b["buyukluk"]):
            return False, "farkli_sarsinti_buyuklugu"
        if oz_a["saatler"] and oz_b["saatler"] and set(oz_a["saatler"]).isdisjoint(oz_b["saatler"]):
            return False, "farkli_sarsinti_saati"
    # Zaman penceresi
    fark_saat = abs((r_a[0] - r_b[0]).total_seconds()) / 3600
    if fark_saat > esik["zaman_penceresi_saat"]:
        return False, "pencere_disi"
    # Ayni belge URL'si
    if _belge_anahtari(r_a) == _belge_anahtari(r_b):
        return True, "ayni_url"
    # Cok dilli kanonik kavram cekirdegi (dil farkliligi tek basina ayri olay gerekcesi degil)
    ortak_kavram = set(oz_a["kavram"]) & set(oz_b["kavram"])
    if len(ortak_kavram) >= esik["cekirdek_min"]:
        return True, "kanonik_cekirdek"
    # Token kesisimi
    ka, kb = T.kok(r_a[5]), T.kok(r_b[5])
    if ka and kb:
        jac = len(ka & kb) / max(1, min(len(ka), len(kb)))
        if jac >= esik["benzerlik"] and len(ka & kb) >= esik["cekirdek_min"]:
            return True, "kok_benzerligi"
    return False, "yetersiz_ortaklik"


def kumele(R: list, *, esik: dict[str, Any] | None = None) -> dict[str, Any]:
    """Belgeyi bir kez tutar, coklu masa etiketlerini korur, celiski ve birlestirme gunlugu uretir."""
    cfg = {**VARSAYILAN_ESIK, **(esik or {})}
    # Belgeyi URL anahtariyla tekillestir ama tum masa etiketlerini sakla
    tekil: dict[str, dict[str, Any]] = {}
    for r in R:
        k = _belge_anahtari(r)
        if k not in tekil:
            tekil[k] = {"kayit": r, "masalar": {r[1]}, "oz": ozellik_cikar(r[5])}
        else:
            tekil[k]["masalar"].add(r[1])

    kumeler: list[dict[str, Any]] = []
    gunluk_islem: list[dict[str, Any]] = []
    celiskiler: list[dict[str, Any]] = []

    for item in sorted(tekil.values(), key=lambda x: x["kayit"][0]):
        r, oz = item["kayit"], item["oz"]
        secilen = None
        sebep = ""
        for kume in kumeler:
            ok, neden = _birlestirilebilir_mi(kume["oz"], oz, kume["temsilci"], r, cfg)
            if ok:
                secilen = kume
                sebep = neden
                break
        if secilen is None:
            kumeler.append({
                "temsilci": r,
                "belgeler": [r],
                "masalar": set(item["masalar"]),
                "oz": {k: (list(v) if isinstance(v, list) else v) for k, v in oz.items()},
                "uyarilar": ["belirsiz_kurum"] if oz["belirsiz_kurum"] else [],
            })
        else:
            secilen["belgeler"].append(r)
            secilen["masalar"].update(item["masalar"])
            # Celiski kontrolu: iptal vs baslangic
            eski_d = set(secilen["oz"]["durum"])
            yeni_d = set(oz["durum"])
            if ("iptal" in eski_d and "baslangic" in yeni_d) or ("baslangic" in eski_d and "iptal" in yeni_d):
                celiskiler.append({
                    "tur": "durum_celiskisi",
                    "kayit_a": secilen["temsilci"][6],
                    "kayit_b": r[6],
                    "durumlar": sorted(eski_d | yeni_d),
                })
            for alan in ("kavram", "yer", "kurum", "durum", "yon", "buyukluk", "saatler", "donem"):
                secilen["oz"][alan] = sorted(set(secilen["oz"][alan]) | set(oz[alan]))
            if oz["belirsiz_kurum"] and "belirsiz_kurum" not in secilen["uyarilar"]:
                secilen["uyarilar"].append("belirsiz_kurum")
            gunluk_islem.append({"islem": "birlestir", "sebep": sebep, "eklenen": r[6], "hedef": secilen["temsilci"][6]})

    son_kumeler = []
    for k in kumeler:
        eid = _olay_id_uret(k["belgeler"], k["oz"])
        yayin_say = len({b[3] for b in k["belgeler"] if b[4] in "HDU"})
        kurum_say = len({b[3] for b in k["belgeler"] if b[4] == "K"})
        son_kumeler.append({
            "event_id": eid,
            "baslik": k["temsilci"][5],
            "masalar": sorted(k["masalar"]),
            "yayin": yayin_say,
            "kurum": kurum_say,
            "belgeler": k["belgeler"],
            "oz": k["oz"],
            "uyarilar": k["uyarilar"],
        })

    son_kumeler.sort(key=lambda x: (-x["yayin"] - x["kurum"], x["event_id"]))
    kritik_kuyruk = [k for k in son_kumeler[160:] if (k["yayin"] + k["kurum"]) >= cfg["kritik_yayin_min"]]
    return {
        "kumeler": son_kumeler,
        "ilk_160": son_kumeler[:160],
        "kritik_kuyruk": kritik_kuyruk,
        "gunluk": gunluk_islem,
        "celiskiler": celiskiler,
        "esik": cfg,
    }


def iz_denetle(R: list, sonuc: dict[str, Any]) -> dict[str, Any]:
    """Tekillerden kaybolan belge olup olmadigini dogrular."""
    girdi = {_belge_anahtari(r) for r in R}
    cikti = {_belge_anahtari(b) for k in sonuc["kumeler"] for b in k["belgeler"]}
    eksik = sorted(girdi - cikti)
    return {"eksiksiz": not eksik, "girdi_tekil": len(girdi), "cikti_tekil": len(cikti), "eksik": eksik}


def jsonl_yaz(sonuc: dict[str, Any], olaylar_tam_yol="olaylar_tam.jsonl", kuyruk_yol="kritik_kuyruk.json", gunluk_yol="olay_gunluk_v2.jsonl") -> None:
    """Tum coklu olaylari JSONL ve kritik kuyrugu JSON olarak yazar."""
    with open(olaylar_tam_yol, "w", encoding="utf8") as f:
        for k in sonuc["kumeler"]:
            if k["yayin"] + k["kurum"] >= 2 or len(k["belgeler"]) >= 2:
                sat = {
                    "event_id": k["event_id"],
                    "baslik": k["baslik"],
                    "masalar": k["masalar"],
                    "yayin": k["yayin"],
                    "kurum": k["kurum"],
                    "urls": [b[6] for b in k["belgeler"]],
                    "uyarilar": k["uyarilar"],
                }
                f.write(json.dumps(sat, ensure_ascii=False) + "\n")
    with open(kuyruk_yol, "w", encoding="utf8") as f:
        json.dump(
            [{"event_id": k["event_id"], "baslik": k["baslik"], "yayin": k["yayin"], "kurum": k["kurum"]} for k in sonuc["kritik_kuyruk"]],
            f,
            ensure_ascii=False,
        )
    with open(gunluk_yol, "w", encoding="utf8") as f:
        for sat in sonuc["gunluk"]:
            f.write(json.dumps(sat, ensure_ascii=False) + "\n")


def eski_yeni_kiyas(R: list) -> dict[str, Any]:
    """topla.grupla (eski) ile olay.kumele (yeni) arasindaki golge kiyas ozetini dondurur."""
    eski = T.grupla(R)
    yeni = kumele(R)
    return {
        "belge_sayisi": len(R),
        "eski_kume_sayisi": len(eski),
        "yeni_kume_sayisi": len(yeni["kumeler"]),
        "celiski_sayisi": len(yeni["celiskiler"]),
        "kritik_kuyruk_sayisi": len(yeni["kritik_kuyruk"]),
        "varsayilan_kurali": "200 cift etiketli kiyas ve ayri dogrulama olmadan otomatik birlesme varsayilan acilmaz (OLAY_V2=0).",
    }
