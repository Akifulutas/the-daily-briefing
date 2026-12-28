"""Gorev 03 testleri: surumlu girdi ozeti, tek karar fonksiyonu, yaris/bozuk HTML, T-90s ve Berlin DST."""
import os
import unittest
from collections import defaultdict
from datetime import datetime
from zoneinfo import ZoneInfo

import testler.yardimci as Y
import brifing as B
import denetim as N

BERLIN = ZoneInfo("Europe/Berlin")


class TestTekKarar(unittest.TestCase):
    def test_imza_de_en_ve_kanit_konumu_degisimini_yakalar(self):
        I, P, K = Y.sentetik_veri()
        meta1 = {"schema_version": 1, "belgeler": [{"id": "b1", "url": "https://tagesschau.example/bilet-karari", "konum": "page:2"}], "iddialar": []}
        o0 = N.imza(I, K, meta=meta1, P=P)
        # Yalniz DE degisikligi
        I_de = {**I, "haberler": [dict(h) for h in I["haberler"]]}
        I_de["haberler"][0] = dict(I_de["haberler"][0], de=["Geänderter deutscher Satz für Test.", I_de["haberler"][0]["de"][1]])
        self.assertNotEqual(o0, N.imza(I_de, K, meta=meta1, P=P))
        # Yalniz EN degisikligi
        I_en = {**I, "haberler": [dict(h) for h in I["haberler"]]}
        I_en["haberler"][0] = dict(I_en["haberler"][0], en=["Changed English sentence for test.", I_en["haberler"][0]["en"][1]])
        self.assertNotEqual(o0, N.imza(I_en, K, meta=meta1, P=P))
        # Kanit konumu degisikligi
        meta2 = {"schema_version": 1, "belgeler": [{"id": "b1", "url": "https://tagesschau.example/bilet-karari", "konum": "page:7"}], "iddialar": []}
        self.assertNotEqual(o0, N.imza(I, K, meta=meta2, P=P))
        # Rutin piyasa fiyat yenilemesi ozeti bozmamali (ayri sozlesme)
        P_yeni = {**P, "alindi": "2026-12-28T07:55"}
        self.assertEqual(o0, N.imza(I, K, meta=meta1, P=P_yeni))

    def test_karar_ver_rapor_yok_eski_ve_ikinci_kaynak(self):
        with Y.sabit_saat():
            I, P, K = Y.sentetik_veri()
            oz = N.imza(I, K, P=P)
            # Rapor yok -> tam onay yok
            r_yok = N.karar_ver(I, P, K, None, hedef_ozet=oz, mod="tam")
            self.assertFalse(r_yok["onay"])
            # Eski / uyusmayan ozet -> ret
            r_eski = N.karar_ver(I, P, K, [], hedef_ozet="0000eski0000", rapor_ozet="farkli123456", mod="tam")
            self.assertFalse(r_eski["onay"])
            self.assertIn("ozet", r_eski["sebep"].lower())
            # Krizde ikinci kaynak acilamadi -> ret
            kriz_u2 = I["haberler"][0]["kaynak"][1][1]
            D_eksik = [("kriz-1", kriz_u2, "ACILAMADI", "HTTP Error 403")]
            r_kriz = N.karar_ver(I, P, K, D_eksik, hedef_ozet=oz, rapor_ozet=oz, mod="tam")
            self.assertFalse(r_kriz["onay"])
            # Gecersiz ozet hedefi -> ret
            I_bad = {**I, "ozet": [{"haber": "yok-boyle", "etiket": ["A", "A", "A"], "metin": ["B", "B", "B"]}, I["ozet"][1]]}
            r_bad = N.karar_ver(I_bad, P, K, [], hedef_ozet=N.imza(I_bad, K, P=P), rapor_ozet=N.imza(I_bad, K, P=P), mod="tam")
            self.assertFalse(r_bad["onay"])

    def test_hazir_html_bozukluk_ve_girdi_ozeti_etiketi(self):
        import uret as S
        with Y.sabit_saat():
            I, P, K = Y.sentetik_veri()
            oz = N.imza(I, K, P=P)
            html_ok = S.uret(I, P, saat="08:00", girdi_ozeti=oz)
            self.assertTrue(N.hazir_html_gecerli(html_ok, oz))
            self.assertFalse(N.hazir_html_gecerli(html_ok, "baska-ozet"))
            self.assertFalse(N.hazir_html_gecerli("<html>bozuk", oz))

    def test_t_eksi_90_ve_berlin_yaz_kis_saati(self):
        # T - 90 sn siniri: kalan() == 90 -> yayinla hemen yayinlar; 91 -> siraya koyar
        kis = datetime(2026, 12, 28, 7, 58, 30, tzinfo=BERLIN)
        with Y.sabit_saat(kis):
            self.assertEqual(int(B.kalan()), 90)
        # Yaz saati gecisi (29 Mart 2026: 02:00 CET -> 03:00 CEST)
        yaz_oncesi = datetime(2026, 3, 29, 1, 30, 0, tzinfo=BERLIN)
        with Y.sabit_saat(yaz_oncesi):
            self.assertEqual(B.dilim(), "2026-03-29-sabah")
            self.assertEqual(B.hedef().hour, 8)
            self.assertEqual(B.hedef().utcoffset().total_seconds(), 7200)
        # Kis saati gecisi (25 Ekim 2026: 03:00 CEST -> 02:00 CET)
        kis_gecis = datetime(2026, 10, 25, 19, 30, 0, tzinfo=BERLIN)
        with Y.sabit_saat(kis_gecis):
            self.assertEqual(B.dilim(), "2026-10-25-aksam")
            self.assertEqual(B.hedef().hour, 20)
            self.assertEqual(B.hedef().utcoffset().total_seconds(), 3600)

    def test_uzak_degisiklikte_taslak_korunur_ve_dogrula_paths(self):
        with open(os.path.join(Y.KOK, ".github", "workflows", "dogrula.yml"), encoding="utf8") as f:
            yml = f.read()
        self.assertIn("taslak/kanit_meta.json", yml)
        # gonder/uzak_degisti kontrolu
        self.assertTrue(B.uzak_girdi_degisti("abc123", "def456"))
        self.assertFalse(B.uzak_girdi_degisti("abc123", "abc123"))


if __name__ == "__main__":
    unittest.main()
