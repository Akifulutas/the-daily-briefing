"""Gorev 13: Cevrimdisi uctan uca son prova ve senaryo testleri.

Gercek ag, origin push, canli hesap veya dis bildirim kullanmaz; yalniz
gecici dizin ve yerel bare git deposu uzerinde calisir.
"""
from __future__ import annotations

import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from unittest import mock
from zoneinfo import ZoneInfo

TEST_DIZIN = os.path.dirname(os.path.abspath(__file__))
if TEST_DIZIN not in sys.path:
    sys.path.insert(0, TEST_DIZIN)

import yardimci as Y

TZ = ZoneInfo("Europe/Berlin")


def _git(*args, cwd):
    return subprocess.run(
        ["git", *args],
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
        env={
            **os.environ,
            "GIT_AUTHOR_NAME": "Test",
            "GIT_AUTHOR_EMAIL": "test@example.invalid",
            "GIT_COMMITTER_NAME": "Test",
            "GIT_COMMITTER_EMAIL": "test@example.invalid",
        },
    )


def _yerel_depo_hazirla(kok: str) -> tuple[str, str]:
    """origin (bare), main, veri, taslak ve gh-pages dallarini gecici dizinde kurar."""
    bare = os.path.join(kok, "origin.git")
    os.makedirs(bare)
    _git("init", "--bare", "-q", "-b", "main", bare, cwd=kok)

    tohum = os.path.join(kok, "tohum")
    os.makedirs(tohum)
    _git("init", "-q", "-b", "main", tohum, cwd=kok)
    with open(os.path.join(tohum, "README.md"), "w", encoding="utf8") as f:
        f.write("test\n")
    _git("add", ".", cwd=tohum)
    _git("commit", "-q", "-m", "init main", cwd=tohum)
    _git("remote", "add", "origin", bare, cwd=tohum)
    _git("push", "-q", "origin", "main", cwd=tohum)

    for dal, dosya, icerik in (
        ("veri", "zaman.txt", "2026-12-28T06:17:00Z\n"),
        ("taslak", "taslak/durum.json", "{}"),
        ("gh-pages", "index.html", "<html><body>onceki sayi</body></html>"),
    ):
        _git("checkout", "-q", "--orphan", dal, cwd=tohum)
        _git("rm", "-rf", "-q", ".", cwd=tohum)
        tam = os.path.join(tohum, dosya)
        os.makedirs(os.path.dirname(tam), exist_ok=True)
        with open(tam, "w", encoding="utf8") as f:
            f.write(icerik)
        if dal == "gh-pages":
            os.makedirs(os.path.join(tohum, "archive"), exist_ok=True)
            with open(os.path.join(tohum, "archive", "Briefing-2026-12-27-2000.html"), "w", encoding="utf8") as f:
                f.write("<html><body>eski arsiv</body></html>")
        _git("add", ".", cwd=tohum)
        _git("commit", "-q", "-m", f"init {dal}", cwd=tohum)
        _git("push", "-q", "origin", dal, cwd=tohum)
    return bare, tohum


class TestSonProva(unittest.TestCase):
    def test_uctan_uca_cevrimdisi_yasam_dongusu_ve_istisnalar(self):
        import brifing as B
        import denetim as N
        import kanit as KA
        import kaynaklar as KY
        import kiyas as KI
        import olay as O
        import uret as U

        with tempfile.TemporaryDirectory() as tmp:
            bare, _ = _yerel_depo_hazirla(tmp)
            cal = os.path.join(tmp, "calisma")
            os.makedirs(cal)
            eski_cal, eski_depo, eski_adr = B.CAL, B.DEPO, os.environ.get("BRIFING_REPO")
            eski_cwd = os.getcwd()
            try:
                B.CAL = cal
                B.DEPO = os.path.join(cal, "depo")
                os.environ["BRIFING_REPO"] = bare
                os.chdir(cal)

                # 1) Saatlik toplama benzetimi: olay, saglik ve piyasa
                t_a = datetime(2026, 12, 28, 7, 5, tzinfo=TZ)
                with mock.patch.object(B, "simdi", return_value=t_a), Y.ag_engelle():
                    ham = [
                        (datetime(2026, 12, 28, 6, 0, tzinfo=TZ), "DUNYA", "BBC", "BBC", "H", "Serbia election decided with 58 percent turnout", "https://bbc.example/serbia", ""),
                        (datetime(2026, 12, 28, 6, 5, tzinfo=TZ), "DE", "Tagesschau", "ARD", "D", "Serbien Wahl entschieden, Beteiligung bei 58 Prozent", "https://ard.example/serbien", ""),
                        (datetime(2026, 12, 28, 6, 10, tzinfo=TZ), "TR", "DW-TR", "DW", "D", "Sırbistan erken seçimi sonuçlandı, katılım %58", "https://dw.example/sirbistan", ""),
                    ]
                    kume = O.kumele(ham)
                    iz = O.iz_denetle(ham, kume)
                    self.assertTrue(iz["eksiksiz"])
                    self.assertEqual(len(iz["eksik"]), 0)
                    O.jsonl_yaz(kume, os.path.join(cal, "olaylar_tam.jsonl"), os.path.join(cal, "kritik_kuyruk.json"))
                    saglik = KY.saglik_guncelle({}, [{"masa": "DUNYA", "ad": "BBC", "url": "https://bbc.example/rss", "durum": 200, "kayit_sayisi": 12}], simdi=t_a)
                    KY.saglik_kaydet(saglik, os.path.join(cal, "kaynak_saglik.json"))

                    # kiyas CLI cevrimdisi calisir (JSON ISO tarih dizeleriyle)
                    ham_json = [[r[0].isoformat(), *r[1:]] for r in ham]
                    ham_yol = os.path.join(cal, "ham.json")
                    aday_yol = os.path.join(cal, "aday.json")
                    with open(ham_yol, "w", encoding="utf8") as f:
                        json.dump(ham_json, f, ensure_ascii=False)
                    with open(aday_yol, "w", encoding="utf8") as f:
                        json.dump([
                            {"id": "k1", "bolum": "kriz", "zorunlu": True, "yayin_say": 4, "etki_puani": 5},
                            {"id": "h1", "bolum": "hayat", "yayin_say": 2, "etki_puani": 3},
                        ], f, ensure_ascii=False)
                    kiyas_proc = subprocess.run(
                        [sys.executable, os.path.join(Y.KOK, "araclar", "kiyas.py"), "--ham", ham_yol, "--aday", aday_yol, "--json"],
                        capture_output=True, text=True, check=True,
                    )
                    kiyas_rapor = json.loads(kiyas_proc.stdout)
                    self.assertEqual(kiyas_rapor["secici"]["zorunlu_gundem"], 1)
                    self.assertIn("kumeleme", kiyas_rapor)

                    # 2) A baslatir, taslak ve kanit uretir, ardindan yarida kalir
                    B.depo()
                    B.yaz_durum("A", "basladi", yeni=True)
                    B.gonder("Taslak: 2026-12-28-sabah A basladi")
                    I, P, K = Y.sentetik_veri("2026-12-28")
                    meta = {"schema_version": 1, "belgeler": {}, "iddialar": {}}
                    with open("icerik.json", "w", encoding="utf8") as f:
                        json.dump(I, f, ensure_ascii=False)
                    with open("piyasa.json", "w", encoding="utf8") as f:
                        json.dump(P, f, ensure_ascii=False)
                    with open("kanit.tsv", "w", encoding="utf8") as f:
                        for hid, satirlar in K.items():
                            for u, alinti in satirlar:
                                f.write(f"{hid}\t{u}\t{alinti}\n")
                    with open("kanit_meta.json", "w", encoding="utf8") as f:
                        json.dump(meta, f, ensure_ascii=False)
                    oz_a = N.girdi_ozeti(I, K, meta=meta, P=P)
                    ilk_taslak_sha = B.dal("taslak")
                    B.gonder("Taslak: 2026-12-28-sabah A yazim")

                    # 3) Eszamanli degisim: eski beklenen SHA ile gonderim reddedilmeli ve yerel taslak korunmali
                    with open("not.txt", "w", encoding="utf8") as f:
                        f.write("yerel korunacak")
                    self.assertFalse(B.gonder("Eski is", beklenen_uzak_sha=ilk_taslak_sha))
                    self.assertTrue(os.path.exists("not.txt"))

                    # 4) B'ye devir (>20 dk sonra, farkli oturum)
                    d_eski = B.durum()
                    d_eski["zaman"] = (t_a - timedelta(minutes=25)).isoformat()[:16]
                    d_eski["oturum"] = "oturum-A"
                    self.assertFalse(B.mesgul(d_eski))

                    # 5) PDF, sosyal kanal ve hafiza yokken karar + hazir HTML + piyasa yenilemesi
                    sonuc = [[hid, u, "VAR", "ok"] for hid, satirlar in K.items() for u, _ in satirlar]
                    karar_eski = N.karar_ver(I, P, K, sonuc, meta=meta, hedef_ozet=oz_a, rapor_ozet="ESKI_OZET", mod="tam")
                    self.assertFalse(karar_eski["onay"])  # iptal/eski dogrulama reddedilir

                    karar_ok = N.karar_ver(I, P, K, sonuc, meta=meta, hedef_ozet=oz_a, rapor_ozet=oz_a, mod="tam")
                    self.assertTrue(karar_ok["onay"], karar_ok.get("hatalar"))

                    html_ad, _ = B.uret("08:00", girdi_ozeti=oz_a)
                    with open(html_ad, encoding="utf8") as f:
                        hazir_html = f.read()
                    self.assertTrue(N.hazir_html_gecerli(hazir_html, oz_a))

                    # Piyasa yenilemesi girdi_ozeti sozlesmesini bozmaz
                    P_yeni = copy.deepcopy(P)
                    P_yeni["alindi"] = "2026-12-28T07:56"
                    self.assertTrue(N.piyasa_sozlesme_gecerli(P_yeni))
                    self.assertEqual(N.girdi_ozeti(I, K, meta=meta, P=P), N.girdi_ozeti(I, K, meta=meta, P=P_yeni))

                    # Son an veri kesintisi: bos/eksik yeni piyasa gelince sozlesme eskiyi korur
                    self.assertFalse(N.piyasa_sozlesme_gecerli({}))

                    # 6) Kisa sayi (arsive girmez) -> tam sayi -> duzeltme (eski arsiv korunur)
                    kisa_ad = B._bas(html_ad, "08:00", ara=True)
                    self.assertIsNotNone(kisa_ad)
                    tam_ad = B._bas(html_ad, "08:00", ara=False)
                    self.assertIsNotNone(tam_ad)
                    I_duz = copy.deepcopy(I)
                    I_duz["haberler"][0]["tr"][0] = "Düzeltilmiş ilk cümle metni yayında."
                    oz_duz = N.girdi_ozeti(I_duz, K, meta=meta, P=P)
                    duz_yol = os.path.join(cal, "duzeltme.html")
                    with open(duz_yol, "w", encoding="utf8") as f:
                        f.write(U.uret(I_duz, P, "08:00", girdi_ozeti=oz_duz))
                    duz_ad = B._bas(duz_yol, "08:00", ara=False, yeniden=True)
                    self.assertEqual(duz_ad, tam_ad)
                    arsiv_liste = subprocess.run(
                        ["git", "ls-tree", "--name-only", "origin/gh-pages:archive"],
                        cwd=os.path.join(cal, "depo"),
                        capture_output=True,
                        text=True,
                        check=True,
                    ).stdout.splitlines()
                    self.assertIn("Briefing-2026-12-27-2000.html", arsiv_liste)
                    self.assertIn("Briefing-2026-12-28-0800.html", arsiv_liste)

                    # 7) Gec gelen haber -> girdi_ozeti degisir, eski hazir onaylanmaz
                    I_gec = copy.deepcopy(I)
                    I_gec["haberler"][0]["tr"][0] = "Gec gelen guncelleme haberi eklendi."
                    self.assertNotEqual(N.girdi_ozeti(I_gec, K, meta=meta, P=P), oz_a)
                    self.assertFalse(N.hazir_html_gecerli(hazir_html, N.girdi_ozeti(I_gec, K, meta=meta, P=P)))

                # 8) Berlin yaz/kis saati gecisi (2026-03-29 ve 2026-10-25)
                for yil, ay, gun in ((2026, 3, 29), (2026, 10, 25)):
                    with mock.patch.object(B, "simdi", return_value=datetime(yil, ay, gun, 7, 15, tzinfo=TZ)):
                        h = B.hedef()
                        self.assertEqual((h.hour, h.minute), (8, 0))
            finally:
                B.CAL = eski_cal
                B.DEPO = eski_depo
                if eski_adr is None:
                    os.environ.pop("BRIFING_REPO", None)
                else:
                    os.environ["BRIFING_REPO"] = eski_adr
                os.chdir(eski_cwd)


if __name__ == "__main__":
    unittest.main()
