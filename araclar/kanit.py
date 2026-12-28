"""Kanit, bagimsiz koken, risk sinifi ve sayisal/tarihsel tutarlilik katmani.

Yalniz Python standart kitapligi kullanir. Eski kanit.tsv okuyucusunu korur ve
kanit_meta.json (schema_version=1) ile satir yer degisiminden bagimsiz iliski kurar.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any, Optional
from urllib.parse import urlsplit

import topla as T

SEMA_SURUMU = 1

# Ayni yayin grubu / ajans takma adlari (surumlu kayit)
AJANS_TAKMA = {
    "anadolu ajansı": "AA",
    "anadolu ajansi": "AA",
    "aa.com.tr": "AA",
    "deutsche presse-agentur": "dpa",
    "dpa": "dpa",
    "reuters": "Reuters",
    "associated press": "AP",
    "ap news": "AP",
    "afp": "AFP",
    "agence france-presse": "AFP",
    "ard": "ARD",
    "tagesschau": "ARD",
    "wdr": "ARD",
}

RISKLI_SINIFLAR = frozenset({"kriz", "para", "hak", "saglik", "savas", "siyaset"})

_RISK_KURALLARI = (
    ("savas", re.compile(r"\b(?:savaş|savas|saldırı|saldiri|füze|fuze|hava saldırısı|ceasefire|airstrike|krieg|angriff|rakete|invasion|missile)\b", re.I)),
    ("saglik", re.compile(r"\b(?:aşı|asi|ilaç|ilac|yan etki|virüs|virus|hastane|salgın|impfstoff|studie.*gesund|vaccine|clinical trial|outbreak|fda|ema)\b", re.I)),
    ("para", re.compile(r"\b(?:faiz|enflasyon|vergi|ücret|ucret|maaş|maas|bütçe|butce|zam|tarife|tcmb|ecb|fed|leitzins|inflation|steuer|lohn|gehalt|interest rate|budget|tariff|salary)\b", re.I)),
    ("hak", re.compile(r"\b(?:vize|oturum|bafög|bafoeg|bilet|başvuru|basvuru|tazminat|tüketici|tuketici|geri çağır|yasa|yönetmelik|gesetz|antrag|frist|rückruf|visa|deadline|recall|lawsuit|regulation)\b", re.I)),
    ("siyaset", re.compile(r"\b(?:seçim|secim|oylama|parlamento|meclis|hükümet|hukumet|cumhurbaşkan|bakan|wahl|bundestag|regierung|abstimmung|election|parliament|vote|minister|president)\b", re.I)),
)

_DURUM_KALIP = (
    ("iptal", re.compile(r"\b(?:iptal|geri çekildi|durduruldu|abgesagt|zurückgezogen|aufgehoben|cancelled|withdrawn|revoked)\b", re.I)),
    ("yururluk", re.compile(r"\b(?:yürürlüğe girdi|yürürlükte|in kraft|gilt ab|took effect|entered into force|in force)\b", re.I)),
    ("yayim", re.compile(r"\b(?:resmî gazetede yayımlandı|yayımlandı|veröffentlicht|im bundesgesetzblatt|published in)\b", re.I)),
    ("kabul", re.compile(r"\b(?:kabul edildi|onaylandı|beschlossen|gebilligt|verabschiedet|approved|passed|adopted)\b", re.I)),
    ("teklif", re.compile(r"\b(?:tasarı|teklif|öneri|entwurf|vorschlag|gesetzentwurf|proposal|draft|bill)\b", re.I)),
)


@dataclass
class Belge:
    id: str
    url: str
    sahip: str = "bilinmiyor"
    tur: str = "bilinmiyor"
    ajans: str = ""
    konum: str = ""
    kendi_karari: bool = False
    tarih: str = ""


@dataclass
class BagimsizKoken:
    anahtar: str
    tur: str  # "sahip" | "ajans"
    belge_ids: list[str] = field(default_factory=list)


@dataclass
class Iddia:
    id: str
    haber_id: str
    metin: str
    belge_refs: list[str] = field(default_factory=list)
    risk: str = "normal"
    istisna_turu: str = ""
    istisna_gerekce: str = ""
    istisna_kapsam: str = ""
    icerik_turu: str = "olgu"  # "olgu" | "tahmin" | "gorus"


@dataclass
class DogrulamaKaydi:
    iddia_id: str
    durum: str  # "onay" | "yetersiz" | "inceleme" | "ret"
    gerekce: str
    bagimsiz_sayi: int = 0
    kokenler: list[str] = field(default_factory=list)


def kaynak_kaydi(satirlar: Optional[str] = None) -> dict[str, dict[str, str]]:
    """topla.F icinden alan adi -> {sahip, tur, ad, masa} eslemesini kayipsiz uretir."""
    harita: dict[str, dict[str, str]] = {}
    ham = T.F if satirlar is None else satirlar
    for satir in ham.splitlines():
        p = satir.split()
        if len(p) < 6:
            continue
        masa, _saat, tur, sahip, ad = p[:5]
        url = p[-1]
        host = (urlsplit(url).hostname or "").lower().removeprefix("www.")
        if host:
            harita.setdefault(host, {"sahip": sahip, "tur": tur, "ad": ad, "masa": masa})
    return harita


def _normalize_ajans(ad: str) -> str:
    k = re.sub(r"\s+", " ", str(ad or "")).strip().lower()
    return AJANS_TAKMA.get(k, str(ad or "").strip())


def sahip_bul(url: str, kayit: Optional[dict[str, dict[str, str]]] = None) -> str:
    """Bilinen topla.F sahipleriyle esler; bilinmeyen alan adi icin 'bilinmiyor' doner."""
    harita = kaynak_kaydi() if kayit is None else kayit
    host = (urlsplit(str(url or "")).hostname or "").lower().removeprefix("www.")
    if not host:
        return "bilinmiyor"
    if host in harita:
        return harita[host]["sahip"]
    for alan, bilgi in harita.items():
        if host.endswith("." + alan):
            return bilgi["sahip"]
    return "bilinmiyor"


def risk_sinifi(haber: dict[str, Any]) -> str:
    """Risk sinifini haber bolumunden bagimsiz olarak belirler."""
    if haber.get("risk") in (*RISKLI_SINIFLAR, "normal"):
        return haber["risk"]
    if haber.get("bolum") == "kriz":
        return "kriz"
    metin = " ".join(
        " ".join(haber.get(d, [])) if isinstance(haber.get(d), list) else str(haber.get(d) or "")
        for d in ("tr", "de", "en")
    )
    for sinif, kalip in _RISK_KURALLARI:
        if kalip.search(metin):
            return sinif
    return "normal"


def _koken_anahtari(b: Belge) -> str:
    if b.ajans:
        return "ajans:" + _normalize_ajans(b.ajans).lower()
    if b.sahip and b.sahip != "bilinmiyor":
        return "sahip:" + _normalize_ajans(b.sahip).lower()
    return "bilinmiyor:" + b.id


def bagimsizlik_karari(iddia: Iddia, belgeler: dict[str, Belge]) -> dict[str, Any]:
    """Riskli iddiada en az 2 bagimsiz koken arar. Kendi karari istisnasi gerekce+kapsam ister."""
    secili = [belgeler[r] for r in iddia.belge_refs if r in belgeler]
    eksik_ref = [r for r in iddia.belge_refs if r not in belgeler]
    if eksik_ref:
        return {"durum": "inceleme", "gerekce": f"eksik belge referansi: {eksik_ref}", "bagimsiz_sayi": 0, "kokenler": []}
    if not secili:
        return {"durum": "yetersiz", "gerekce": "belge yok", "bagimsiz_sayi": 0, "kokenler": []}

    bilinen_koken: dict[str, BagimsizKoken] = {}
    bilinmeyen_var = False
    for b in secili:
        anahtar = _koken_anahtari(b)
        if anahtar.startswith("bilinmiyor:"):
            bilinmeyen_var = True
            continue
        tur = "ajans" if anahtar.startswith("ajans:") else "sahip"
        k = bilinen_koken.setdefault(anahtar, BagimsizKoken(anahtar=anahtar, tur=tur))
        k.belge_ids.append(b.id)

    bagimsiz = sorted(bilinen_koken)
    # Tek resmi karar istisnasi (tahmin/gorus icin gecersizdir)
    if iddia.istisna_turu == "kendi_karari":
        if iddia.icerik_turu != "olgu":
            return {"durum": "yetersiz", "gerekce": "tahmin veya gorus icin kendi_karari istisnasi uygulanamaz", "bagimsiz_sayi": len(bagimsiz), "kokenler": bagimsiz}
        if not iddia.istisna_gerekce.strip() or not iddia.istisna_kapsam.strip():
            return {"durum": "inceleme", "gerekce": "kendi_karari istisnasinda gerekce veya kapsam eksik", "bagimsiz_sayi": len(bagimsiz), "kokenler": bagimsiz}
        if any(b.tur == "K" and b.kendi_karari for b in secili):
            return {"durum": "onay", "gerekce": f"kendi_karari: {iddia.istisna_kapsam}", "bagimsiz_sayi": max(1, len(bagimsiz)), "kokenler": bagimsiz}
        return {"durum": "inceleme", "gerekce": "belge kurumun kendi karari olarak isaretli degil", "bagimsiz_sayi": len(bagimsiz), "kokenler": bagimsiz}

    if iddia.risk in RISKLI_SINIFLAR:
        if len(bagimsiz) >= 2:
            return {"durum": "onay", "gerekce": "en az iki bagimsiz koken", "bagimsiz_sayi": len(bagimsiz), "kokenler": bagimsiz}
        if bilinmeyen_var:
            return {"durum": "inceleme", "gerekce": "bilinmeyen kaynak sahibi varsayilan bagimsiz sayilmadi", "bagimsiz_sayi": len(bagimsiz), "kokenler": bagimsiz}
        return {"durum": "yetersiz", "gerekce": "ayni sahip/ajans veya tek kaynak yetersiz", "bagimsiz_sayi": len(bagimsiz), "kokenler": bagimsiz}

    if len(bagimsiz) >= 1:
        return {"durum": "onay", "gerekce": "normal riskte bir bilinen kaynak yeterli", "bagimsiz_sayi": len(bagimsiz), "kokenler": bagimsiz}
    return {"durum": "inceleme", "gerekce": "kaynak sahibi bilinmiyor", "bagimsiz_sayi": 0, "kokenler": []}


def meta_yukle(yol: str = "kanit_meta.json") -> dict[str, Any]:
    """kanit_meta.json dosyasini yukler; yinelenen kimlik veya gecersiz referansta ValueError atar."""
    with open(yol, encoding="utf8") as f:
        veri = json.load(f)
    if not isinstance(veri, dict) or veri.get("schema_version") != SEMA_SURUMU:
        raise ValueError(f"Gecersiz kanit_meta schema_version: {veri.get('schema_version') if isinstance(veri, dict) else type(veri)}")
    belge_ids: set[str] = set()
    for b in veri.get("belgeler", []):
        bid = str(b.get("id") or "").strip()
        if not bid or not b.get("url"):
            raise ValueError(f"Belge id veya url eksik: {b}")
        if bid in belge_ids:
            raise ValueError(f"Yinelenen belge kimligi: {bid}")
        belge_ids.add(bid)
    iddia_ids: set[str] = set()
    for c in veri.get("iddialar", []):
        cid = str(c.get("id") or "").strip()
        if not cid or not c.get("haber_id"):
            raise ValueError(f"Iddia id veya haber_id eksik: {c}")
        if cid in iddia_ids:
            raise ValueError(f"Yinelenen iddia kimligi: {cid}")
        iddia_ids.add(cid)
        for ref in c.get("belge_refs", []):
            if ref not in belge_ids:
                raise ValueError(f"Gecersiz belge referansi: {cid} -> {ref}")
    return veri


def _decimal_parcala(metin: str) -> list[dict[str, Any]]:
    """Metindeki sayilari Decimal, birim ve isaretle cikarir."""
    sonuc = []
    # %2, 2%, 2 %, 2 puan, 2 yüzde puan, 120 baz puan, 150 bin, 150.000, 150,000
    kalip = re.compile(
        r"(?P<on_isaret>[+\-−])?\s*(?P<on_birim>[%€$])?\s*"
        r"(?P<sayi>\d+(?:[.,]\d+)*)"
        r"(?:\s*(?P<carpan>bin|milyon|milyar|thousand|million|billion|tsd\.?|mio\.?|mrd\.?))?"
        r"(?:\s*(?P<son_birim>yüzde\s+puan|prozentpunkt(?:e|en)?|percentage\s+points?|baz\s+puan|basispunkt(?:e|en)?|basis\s+points?|bp|pp|puan|%|€|\$|eur|usd|try|tl))?",
        re.I,
    )
    for m in kalip.finditer(metin):
        ham = m.group("sayi")
        if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", ham):
            norm = ham.replace(".", "")
        elif re.fullmatch(r"\d{1,3}(?:,\d{3})+", ham):
            norm = ham.replace(",", "")
        else:
            norm = ham.replace(",", ".")
        try:
            d = Decimal(norm)
        except InvalidOperation:
            continue
        carpan = (m.group("carpan") or "").lower()
        if carpan in ("bin", "thousand", "tsd", "tsd."):
            d *= Decimal("1000")
        elif carpan in ("milyon", "million", "mio", "mio."):
            d *= Decimal("1000000")
        elif carpan in ("milyar", "billion", "mrd", "mrd."):
            d *= Decimal("1000000000")
        if m.group("on_isaret") in ("-", "−"):
            d = -d
        b_ham = (m.group("son_birim") or m.group("on_birim") or "").lower().strip()
        if any(x in b_ham for x in ("yüzde puan", "prozentpunkt", "percentage point", "puan")) and "baz" not in b_ham and "basis" not in b_ham:
            birim = "puan"
        elif any(x in b_ham for x in ("baz puan", "basispunkt", "basis point", "bp")):
            birim = "bp"
        elif b_ham == "pp":
            birim = "puan"
        elif b_ham == "%":
            birim = "%"
        elif b_ham in ("€", "eur"):
            birim = "EUR"
        elif b_ham in ("$", "usd"):
            birim = "USD"
        elif b_ham in ("try", "tl"):
            birim = "TRY"
        else:
            birim = ""
        sonuc.append({"deger": d, "birim": birim, "ham": m.group(0).strip()})
    return sonuc


def sayi_denetle(metin: str, kanit_metni: str) -> list[dict[str, Any]]:
    """Decimal eslesmesi ve % vs puan ayrimini kontrol eder."""
    ms = _decimal_parcala(metin)
    ks = _decimal_parcala(kanit_metni)
    if not ms:
        return []
    rapor = []
    for x in ms:
        tam = [y for y in ks if y["deger"] == x["deger"]]
        if not tam:
            rapor.append({"durum": "uyusmaz", "metin": x["ham"], "deger": str(x["deger"]), "birim": x["birim"]})
            continue
        if x["birim"] and all(y["birim"] and y["birim"] != x["birim"] for y in tam):
            rapor.append({"durum": "birim_celiskisi", "metin": x["ham"], "beklenen": tam[0]["birim"], "bulunan": x["birim"]})
            continue
        rapor.append({"durum": "ok", "metin": x["ham"], "deger": str(x["deger"]), "birim": x["birim"]})
    return rapor


def tarih_denetle(tarih_a: str, tarih_b: str) -> list[dict[str, Any]]:
    """ISO tarih karsilastirmasinda ay/gun takasi celiskisini yakalar."""
    try:
        da = date.fromisoformat(tarih_a[:10])
        db = date.fromisoformat(tarih_b[:10])
    except ValueError:
        return [{"durum": "gecersiz_tarih", "a": tarih_a, "b": tarih_b}]
    if da == db:
        return [{"durum": "ok", "tarih": str(da)}]
    if da.year == db.year and da.month == db.day and da.day == db.month:
        return [{"durum": "tarih_celiskisi", "sebep": "ay_gun_takasi", "a": str(da), "b": str(db)}]
    return [{"durum": "farkli_tarih", "a": str(da), "b": str(db)}]


def durum_farki(metin_a: str, metin_b: str) -> dict[str, Any]:
    """Kabul / yururluk / teklif / iptal gibi hukuki asama farkini inceleme kuyruguna dusurur."""
    def bul(m):
        return {k for k, rx in _DURUM_KALIP if rx.search(m)}
    sa, sb = bul(metin_a), bul(metin_b)
    if sa and sb and sa != sb:
        return {"durum": "inceleme", "metin_durum": sorted(sa), "kanit_durum": sorted(sb)}
    return {"durum": "ok", "metin_durum": sorted(sa), "kanit_durum": sorted(sb)}


def diller_arasi_sayi_kontrol(haber: dict[str, Any]) -> list[dict[str, Any]]:
    """TR/DE/EN ile istege bagli alt bloklarda sayisal ceviri uyusmazligini yakalar."""
    alanlar = ("tr", "de", "en")
    kumeler = {}
    for d in alanlar:
        parca = haber.get(d, [])
        metin = " ".join(parca) if isinstance(parca, list) else str(parca or "")
        kumeler[d] = {x["deger"] for x in _decimal_parcala(metin)}
    farklar = []
    if kumeler["tr"] or kumeler["de"] or kumeler["en"]:
        birlesim = set().union(*kumeler.values())
        for d in alanlar:
            eksik = sorted(str(v) for v in (birlesim - kumeler[d]))
            if eksik:
                farklar.append({"id": haber.get("id"), "dil": d, "eksik_sayilar": eksik})
    return farklar


def golge_rapor(I: dict[str, Any], K: dict[str, list[tuple[str, str]]], meta: Optional[dict[str, Any]] = None) -> list[dict[str, Any]]:
    """02 golge raporu: yaptirim uygulamadan risk, bagimsizlik ve ceviri farklarini dondurur."""
    kayit = kaynak_kaydi()
    belge_map: dict[str, Belge] = {}
    iddia_list: list[Iddia] = []
    if meta:
        for b in meta.get("belgeler", []):
            belge_map[b["id"]] = Belge(
                id=b["id"], url=b["url"], sahip=b.get("sahip") or sahip_bul(b["url"], kayit),
                tur=b.get("tur", "bilinmiyor"), ajans=b.get("ajans", ""), konum=b.get("konum", ""),
                kendi_karari=bool(b.get("kendi_karari")), tarih=b.get("tarih", ""),
            )
        for c in meta.get("iddialar", []):
            iddia_list.append(Iddia(
                id=c["id"], haber_id=c["haber_id"], metin=c.get("metin", ""),
                belge_refs=list(c.get("belge_refs", [])), risk=c.get("risk", "normal"),
                istisna_turu=c.get("istisna_turu", ""), istisna_gerekce=c.get("istisna_gerekce", ""),
                istisna_kapsam=c.get("istisna_kapsam", ""), icerik_turu=c.get("icerik_turu", "olgu"),
            ))
    rapor = []
    for h in I.get("haberler", []):
        rs = risk_sinifi(h)
        h_iddialar = [c for c in iddia_list if c.haber_id == h["id"]]
        if not h_iddialar:
            b_refs = []
            for idx, (_, u) in enumerate(h.get("kaynak", [])):
                bid = f"{h['id']}:s{idx}"
                belge_map[bid] = Belge(id=bid, url=u, sahip=sahip_bul(u, kayit))
                b_refs.append(bid)
            h_iddialar = [Iddia(id=f"{h['id']}:ana", haber_id=h["id"], metin=" ".join(h.get("tr", [])), belge_refs=b_refs, risk=rs)]
        for c in h_iddialar:
            kar = bagimsizlik_karari(c, belge_map)
            rapor.append({"haber_id": h["id"], "iddia_id": c.id, "risk": c.risk, "tur": "bagimsizlik", **kar})
        for fark in diller_arasi_sayi_kontrol(h):
            rapor.append({"haber_id": h["id"], "iddia_id": f"{h['id']}:dil", "risk": rs, "tur": "ceviri_sayisi", "durum": "inceleme", **fark})
    return rapor
