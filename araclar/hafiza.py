"""90 gunluk sinirli olay hafizasi ve duzeltme modeli (Gorev 11).

Yalniz kaynak olayindan turetilir; yayimlanmis haber yazisini yazar girdisi yapmaz.
Yerel sqlite3 FTS5 (`unicode61 remove_diacritics 2`) varsa kullanir, yoksa standart arama.
Veritabani dosyalari git'e yuklenmez (.gitignore icinde *.sqlite / *.db).
"""
from __future__ import annotations

import os
import re
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

ASAMALAR = ("teklif", "kabul", "yayim", "yururluk", "uygulama")
SAKLAMA_GUN = 90


def _katla(metin: str) -> str:
    return (
        str(metin or "")
        .lower()
        .replace("ı", "i")
        .replace("ß", "ss")
        .translate(str.maketrans("äöüâîûçğşéèáóíñ", "aouaiucgseeaoin"))
    )


def fts5_var_mi() -> bool:
    conn = sqlite3.connect(":memory:")
    try:
        conn.execute("CREATE VIRTUAL TABLE _t USING fts5(x, tokenize='unicode61 remove_diacritics 2')")
        return True
    except sqlite3.OperationalError:
        return False
    finally:
        conn.close()


def indeks_kur(kayitlar: list[dict[str, Any]], *, db_yol: str = "hafiza.sqlite", simdi: Optional[datetime] = None) -> dict[str, Any]:
    """Yalniz yayimlanmis ve 90 gun icindeki kaynak olaylarini indekse yazar (hazir taslak haric)."""
    an = simdi or datetime.now(timezone.utc)
    kesim = str((an - timedelta(days=SAKLAMA_GUN)).date())
    uygun = [k for k in kayitlar if k.get("yayimlandi") and str(k.get("tarih", ""))[:10] >= kesim]
    if os.path.exists(db_yol):
        os.remove(db_yol)
    fts_ok = fts5_var_mi()
    conn = sqlite3.connect(db_yol)
    try:
        conn.execute("CREATE TABLE olaylar (event_id TEXT PRIMARY KEY, tarih TEXT, alan TEXT, metin_katli TEXT)")
        if fts_ok:
            conn.execute("CREATE VIRTUAL TABLE olay_fts USING fts5(event_id UNINDEXED, metin, tokenize='unicode61 remove_diacritics 2')")
        for k in uygun:
            eid = str(k["event_id"])
            tar = str(k["tarih"])[:10]
            alan = str(k.get("alan") or "durum")
            katli = _katla(k.get("baslik", ""))
            conn.execute("INSERT OR REPLACE INTO olaylar VALUES (?, ?, ?, ?)", (eid, tar, alan, katli))
            if fts_ok:
                conn.execute("INSERT INTO olay_fts VALUES (?, ?)", (eid, katli))
        conn.commit()
    finally:
        conn.close()
    return {"db_yol": db_yol, "kayit_sayisi": len(uygun), "fts5": fts_ok}


def ara(sorgu: str, *, db_yol: str = "hafiza.sqlite", gunluk_mod: bool = True, fts5_zorla_kapali: bool = False, limit: int = 5) -> list[dict[str, Any]]:
    """Gunluk modda yalniz olasi eslesme kodu ve yeniden arastirilacak alani doner (eski URL/metin/rakam sizmaz)."""
    if not sorgu or not os.path.exists(db_yol):
        return []
    q = _katla(sorgu)
    toks = [t for t in re.findall(r"[a-z0-9]+", q) if len(t) >= 2]
    if not toks:
        return []
    try:
        conn = sqlite3.connect(db_yol)
        try:
            satirlar = []
            if not fts5_zorla_kapali and fts5_var_mi():
                try:
                    fts_q = " ".join(f'"{t}"' for t in toks)
                    ids = [r[0] for r in conn.execute("SELECT event_id FROM olay_fts WHERE olay_fts MATCH ? LIMIT ?", (fts_q, limit)).fetchall()]
                    if ids:
                        yer = ",".join("?" for _ in ids)
                        satirlar = conn.execute(f"SELECT event_id, tarih, alan FROM olaylar WHERE event_id IN ({yer})", ids).fetchall()
                except sqlite3.OperationalError:
                    satirlar = []
            if not satirlar:
                kosul = " AND ".join("metin_katli LIKE ?" for _ in toks)
                params = [f"%{t}%" for t in toks] + [limit]
                satirlar = conn.execute(f"SELECT event_id, tarih, alan FROM olaylar WHERE {kosul} LIMIT ?", params).fetchall()
        finally:
            conn.close()
    except sqlite3.DatabaseError:
        return []  # bozuk indeks ana yayini durdurmaz
    if gunluk_mod:
        return [{"event_id": r[0], "yeniden_arastir": r[2]} for r in satirlar]
    return [{"event_id": r[0], "tarih": r[1], "alan": r[2]} for r in satirlar]


def degisim_uret(onceki: dict[str, Any], yeni: dict[str, Any]) -> Optional[dict[str, Any]]:
    """Iki surum de guncel kaynakla dogrulanmadan degisim uretmez."""
    if not (onceki.get("dogrulandi") and yeni.get("dogrulandi")):
        return None
    oa = onceki.get("asama", "")
    ya = yeni.get("asama", "")
    if oa not in ASAMALAR or ya not in ASAMALAR or oa == ya:
        return None
    return {"onceki_asama": oa, "yeni_asama": ya, "aciklama": f"{oa} -> {ya}"}


def duzeltme_notu(alan: str, aciklama: str) -> dict[str, Any]:
    """Eski yanlis bilgiyi tekrar one cikarmadan yalniz neyin degistigini kaydeder."""
    return {"tur": "duzeltme", "alan": str(alan), "aciklama": str(aciklama).strip()}


def geri_cekme_kaydi(event_id: str, neden: str) -> dict[str, Any]:
    return {"event_id": str(event_id), "durum": "geri_cekildi", "neden": str(neden).strip()}


def cli(args: list[str]) -> dict[str, Any]:
    sorgu = " ".join(args).strip()
    sonuc = ara(sorgu, gunluk_mod=True)
    return {"sorgu": sorgu, "mod": "gunluk", "eslesmeler": sonuc}
