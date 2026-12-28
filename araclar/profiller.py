"""Alti editoryel profil, asamali secim ve istege bagli alt blok dogrulamasi (Gorev 07).

Bu modul The-Daily-Briefing.md okunmadan da bagimsiz sema dogrulamasi yapar.
"""
from __future__ import annotations

from typing import Any

ALT_BLOKLAR = ("etki", "arkaplan", "kanit_notu", "topluluk", "degisim")

_PROFILLER = {
    "hayat_ve_hak": {
        "zorunlu_alanlar": ["etki"],
        "istege_bagli": ["arkaplan", "degisim", "topluluk"],
        "gorunum_basic": ["etki"],
        "risk_varsayilan": "hak",
        "kural": "Somut etki, kapsam disi kalanlar ve asama (tasari/kabul/yururluk/ilk odeme) acikca yazilir.",
    },
    "teknoloji_ai": {
        "zorunlu_alanlar": [],
        "istege_bagli": ["arkaplan", "etki", "topluluk", "kanit_notu", "degisim"],
        "gorunum_basic": ["etki"],
        "risk_varsayilan": "normal",
        "kural": "Sirketin kendi olcumu ile bagimsiz olcum ayrilir; topluluk gorusu olgu sayilmaz.",
    },
    "bilim_arastirma": {
        "zorunlu_alanlar": ["kanit_notu"],
        "istege_bagli": ["arkaplan", "etki", "degisim"],
        "gorunum_basic": ["kanit_notu"],
        "risk_varsayilan": "saglik",
        "kural": "Calisma turu (on baski/hayvan/insan), orneklem ve sinirlar belirtilir; basin bulteni sonuc degildir.",
    },
    "ekonomi_finans": {
        "zorunlu_alanlar": [],
        "istege_bagli": ["etki", "arkaplan", "degisim"],
        "gorunum_basic": ["etki"],
        "risk_varsayilan": "para",
        "kural": "Baz cizgisi, birim, donem ve gerceklesen/tahmin ayrimi zorunludur.",
    },
    "derin_okuma": {
        "zorunlu_alanlar": [],
        "istege_bagli": ["arkaplan", "etki", "topluluk"],
        "gorunum_basic": [],
        "risk_varsayilan": "normal",
        "kural": "Yazarin iddiasi olgu gibi sunulmaz; sorun, cozum ve cikarim ayrilir.",
    },
    "kriz_ve_dunya": {
        "zorunlu_alanlar": [],
        "istege_bagli": ["arkaplan", "etki", "degisim", "topluluk"],
        "gorunum_basic": ["etki"],
        "risk_varsayilan": "kriz",
        "kural": "En az iki bagimsiz kaynak; celiskili sayilar aktörlere atfedilir.",
    },
}


def profiller() -> dict[str, dict[str, Any]]:
    return {k: dict(v) for k, v in _PROFILLER.items()}


def secim_asamalari(adaylar: list[dict[str, Any]], *, kota: int = 60) -> dict[str, Any]:
    """Zorunlu gundem, ilk 60, gozden kacan 12 ve etki puani ayri asamalar olarak hesaplanir."""
    zorunlu = [a for a in adaylar if a.get("zorunlu")]
    kalan = [a for a in adaylar if not a.get("zorunlu")]
    eksik_ilgi = [a["id"] for a in adaylar if a.get("ilgi_puan") is None]
    ilk_60 = sorted(kalan, key=lambda a: -(a.get("etki_puan") or 0))[: max(0, kota)]
    # Ilk 60 disindaki yuksek etkili/dusuk yayinli gozden kacan adaylar
    secilen_ids = {a["id"] for a in zorunlu + ilk_60}
    gozden_kacan_12 = [a for a in kalan if a["id"] not in secilen_ids and (a.get("yayin") or 0) <= 3][:12]
    return {
        "zorunlu_gundem": zorunlu,
        "ilk_60": ilk_60,
        "gozden_kacan_12": gozden_kacan_12,
        "eksik_ilgi_kaydi": eksik_ilgi,
        "ayrim": {"ilgi_alani": "ilgi_puan", "yayginlik_alani": "yayin"},
    }


def secim_denetle(adaylar: list[dict[str, Any]], secilen: list[dict[str, Any]]) -> list[str]:
    """Zorunlu haberin kota nedeniyle dusmesini ve ayni olayin tekrar secilmesini reddeder."""
    hatalar = []
    secilen_ids = {x.get("id") for x in secilen}
    for a in adaylar:
        if a.get("zorunlu") and a.get("id") not in secilen_ids:
            hatalar.append(f"HATA zorunlu haber kota nedeniyle dusurulemez: {a.get('id')}")
    gorulen_olay: set[str] = set()
    for s in secilen:
        eid = s.get("event_id")
        if eid:
            if eid in gorulen_olay:
                hatalar.append(f"HATA ayni olay tekrar secilmis: {eid}")
            gorulen_olay.add(eid)
    return hatalar


def blok_denetle(haber: dict[str, Any]) -> list[str]:
    """Basin bulteninin olumlu sonuc sayilmasini ve temelsiz topluluk genellemesini reddeder."""
    hatalar = []
    if haber.get("kaynak_turu") == "basin_bulteni" and haber.get("etiket_sonuc") == "olumlu_sonuc":
        hatalar.append(f"HATA {haber.get('id')}: basin bulteni dogrudan olumlu sonuc sayilamaz")
    topluluk = haber.get("topluluk")
    if topluluk:
        if not (isinstance(topluluk, (list, tuple)) and len(topluluk) == 3 and all(topluluk)):
            hatalar.append(f"HATA {haber.get('id')}: topluluk alani uc dilli olmali")
        if not haber.get("topluluk_iddia_refs"):
            hatalar.append(f"HATA {haber.get('id')}: temelsiz topluluk genellemesi (iddia ref yok)")
    for alan in ALT_BLOKLAR:
        val = haber.get(alan)
        if val is not None and not (isinstance(val, (list, tuple)) and len(val) == 3 and all(isinstance(x, str) and x.strip() for x in val)):
            hatalar.append(f"HATA {haber.get('id')}: {alan} uc dilli bos olmayan dizi olmali")
    return hatalar


def haber_profil_karari(haber: dict[str, Any]) -> dict[str, Any]:
    """Eksik opsiyonel alan ana haberi dusurmez; desteksiz ana iddia yayini durdurur."""
    ana_ok = bool(haber.get("ana_iddia_dogrulandi", True))
    kritik = bool(haber.get("kritik_uyari", False))
    profil = _PROFILLER.get(haber.get("profil", "hayat_ve_hak"), _PROFILLER["hayat_ve_hak"])
    if not ana_ok:
        return {"yayinlanabilir": False, "basic_gorunur": False, "sebep": "ana_iddia_desteksiz"}
    gorunen_alt = [a for a in profil["gorunum_basic"] if haber.get(a)]
    return {
        "yayinlanabilir": True,
        "basic_gorunur": True if kritik else bool(ana_ok),
        "basic_alt_bloklar": gorunen_alt,
        "kritik_gizlenmez": kritik,
    }
