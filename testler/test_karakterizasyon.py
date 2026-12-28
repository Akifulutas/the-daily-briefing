"""Gorev 00 karakterizasyon testleri: mevcut davranisi ag ve git yazimi olmadan sabitler."""
import importlib
import json
import os
import re
import unittest
from collections import defaultdict
from unittest import mock

import testler.yardimci as Y
import brifing as B
import denetim as N
import uret as S


class TestKarakterizasyon(unittest.TestCase):
    def test_brifing_ice_aktarma_yan_etkisiz(self):
        with Y.ag_engelle(), Y.dis_komut_engelle():
            yeniden = importlib.reload(B)
            self.assertTrue(callable(yeniden.basla))
            self.assertTrue(callable(yeniden.uret))
            self.assertTrue(callable(yeniden._kisa_sayi))

    def test_sirala_basic_ve_dil_anahtarlari(self):
        with Y.sabit_saat(), Y.ag_engelle(), Y.dis_komut_engelle():
            I, P, _ = Y.sentetik_veri()
            tam = S.tamamla(I, P)
            no, sirali = S.sirala(tam)
            self.assertEqual(len(no), len(sirali))
            self.assertEqual(sorted(no.values()), list(range(1, len(sirali) + 1)))
            temel = S.basic(tam, sirali)
            self.assertIn("kriz-1", temel)
            self.assertIn("hayat-1", temel)

            cikti = S.uret(I, P, saat="08:00")
            ham_bayt, gz_bayt = Y.html_boyutlari(cikti)
            self.assertGreater(ham_bayt, 20000)
            self.assertGreater(gz_bayt, 5000)
            # Dil anahtarlari, temel gorunum, baglanti hedefleri, modlar, kacislama
            self.assertIn('name="sayi" content="2026-12-28T08:00"', cikti)
            self.assertIn('data-mod="basic"', cikti)
            self.assertIn('data-mod="pro"', cikti)
            self.assertIn('data-dil="mix"', cikti)
            self.assertIn('data-dil="tr"', cikti)
            self.assertIn('data-dil="de"', cikti)
            self.assertIn('data-dil="en"', cikti)
            for oid in ("kriz-1", "hayat-1"):
                self.assertIn(f'href="#haber-{no[oid]}"', cikti)
            m = re.search(r'<script type="application/json" id="metin">(.*?)</script>', cikti, re.S)
            self.assertIsNotNone(m)
            veri = json.loads(m[1].replace("<\\/", "</"))
            for d in ("tr", "de", "en"):
                self.assertIn("baslik", veri["t"][d])
                self.assertIn("s-piyasa", veri["t"][d])

    def test_html_kacislama_korunur(self):
        with Y.sabit_saat(), Y.ag_engelle(), Y.dis_komut_engelle():
            I, P, _ = Y.sentetik_veri()
            I["haberler"][0]["tr"][0] = "Güvenlik testi <script>alert(1)</script> için açıklama."
            I["haberler"][0]["de"][0] = "Sicherheitstest <script>alert(1)</script> Mitteilung."
            I["haberler"][0]["en"][0] = "Security test <script>alert(1)</script> notice."
            cikti = S.uret(I, P, saat="08:00")
            self.assertNotIn("<script>alert(1)</script>", cikti)
            self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", cikti)

    def test_denetle_gecerli_ve_tek_dilli_bozuk(self):
        with Y.sabit_saat(), Y.ag_engelle(), Y.dis_komut_engelle():
            I, P, K = Y.sentetik_veri()
            E, ozet = N.denetle(I, P, K, D=[], olaylar=[])
            hatalar = [x for x in E if x.startswith("HATA")]
            self.assertEqual(hatalar, [], f"Beklenmeyen hatalar: {hatalar}")
            self.assertIn("10 madde", ozet)

            I_bozuk = dict(I, haberler=list(I["haberler"]) + [Y.bozuk_tek_dilli_haber()])
            E2, _ = N.denetle(I_bozuk, P, K, D=[], olaylar=[])
            self.assertTrue(any("bozuk-1" in x and "uc dilden biri eksik" in x for x in E2))

    def test_kisa_sayi_9_ve_10_esigi(self):
        def sahte_dogrula(I_alt, K_alt):
            out = []
            for h in I_alt.get("haberler", []):
                for u, i in K_alt.get(h["id"], []):
                    out.append((h["id"], u, "VAR", i))
            return out

        with Y.sabit_saat(), Y.ag_engelle(), Y.dis_komut_engelle(), mock.patch.object(N, "dogrula", side_effect=sahte_dogrula):
            I9, P9, K9 = Y.kisa_sayi_varyanti(9)
            self.assertIsNone(B._kisa_sayi(I9, K9, P9))
            I10, P10, K10 = Y.kisa_sayi_varyanti(10)
            son = B._kisa_sayi(I10, K10, P10)
            self.assertIsNotNone(son)
            self.assertEqual(len(son["haberler"]), 10)
            self.assertEqual(len(son["ozet"]), 2)

    def test_iki_oturum_ayrimi(self):
        with Y.sabit_saat():
            a, b = Y.iki_oturum_durum()
            self.assertNotEqual(a["oturum"], b["oturum"])
            self.assertTrue(B.mesgul(a))
            self.assertTrue(B.mesgul(b))

    def test_galeri_20_tur_tam_mi(self):
        with open(os.path.join(Y.KOK, "sablon", "ornekler.json"), encoding="utf8") as f:
            ornekler = json.load(f)
        tipler = {o["tip"] for o in ornekler}
        self.assertEqual(tipler, set(S.GORSEL))
        self.assertEqual(len(S.GORSEL), 20)
        with open(os.path.join(Y.KOK, "docs", "galeri.html"), encoding="utf8") as f:
            galeri = f.read()
        for t in S.GORSEL:
            self.assertIn(f"{t}g", galeri, f"Galeride eksik tur: {t}")

    def test_ornekler_sayisal_kaynak_kullanilmiyor(self):
        """uret.py yalniz liste bicimindeki g['kaynak'] alanini isler; sayisal kaynak kalmamali."""
        with open(os.path.join(Y.KOK, "araclar", "uret.py"), encoding="utf8") as f:
            uret_src = f.read()
        self.assertIn('isinstance(g.get("kaynak"), list)', uret_src)
        with open(os.path.join(Y.KOK, "sablon", "ornekler.json"), encoding="utf8") as f:
            ornekler = json.load(f)
        self.assertEqual(len(ornekler), 22)
        for o in ornekler:
            g = o.get("gorsel", {})
            self.assertFalse(isinstance(g.get("kaynak"), int), f"Sayisal kaynak kaldi: {o['tip']}")
            for t in g.get("taraf", []):
                self.assertFalse(isinstance(t.get("kaynak"), int), f"Taraf sayisal kaynak kaldi: {o['tip']}")


if __name__ == "__main__":
    unittest.main()
