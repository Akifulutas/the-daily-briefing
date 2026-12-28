"""Gorev 09 testleri: izole PDF/belge kanit katmani, MinerU import yasagi, sentetik middle/tablo ve sinir durumlari."""
import os
import unittest


class TestBelgeKaniti(unittest.TestCase):
    def test_cekirdek_mineru_import_etmez_ve_belge_yml_salt_okunur(self):
        import glob
        for py in glob.glob(os.path.join(os.path.dirname(os.path.dirname(__file__)), "araclar", "*.py")):
            with open(py, encoding="utf8") as f:
                src = f.read()
            self.assertNotIn("import mineru", src)
            self.assertNotIn("from mineru", src)
        yml_yol = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".github", "workflows", "belge.yml")
        with open(yml_yol, encoding="utf8") as f:
            yml = f.read()
        self.assertIn("contents: read", yml)
        self.assertNotIn("contents: write", yml)
        self.assertIn("MINERU_OCR: \"0\"", yml)

    def test_cli_ve_kit_varsayilan_farki_ile_kismi_sonuc(self):
        import belge as BL
        self.assertNotEqual(BL.CLI_VARSAYILAN_SAYFA_LIMIT, BL.KIT_VARSAYILAN_SAYFA_LIMIT)
        belge = {
            "belge_id": "doc-test-1",
            "url": "https://www.resmigazete.gov.tr/eskiler/2026/12/20261228-6.pdf",
            "yetki": "resmi_kurum",
            "hash": "sha256:aaa",
            "sayfalar": {str(i): f"Sayfa {i} metni" for i in range(1, 15)},
        }
        son = BL.sayfa_oku(belge, sayfa=11, limit=25000)
        self.assertEqual(son["sayfa"], 11)
        self.assertEqual(son["belge_id"], "doc-test-1")
        self.assertEqual(son["yetki"], "resmi_kurum")
        self.assertTrue(son["kapsam_eksik"])
        self.assertNotEqual(son["durum"], "bulunamadi")
        self.assertIsNotNone(son["devam"])

    def test_onbellek_gecersizligi_ve_konum_alani(self):
        import belge as BL
        c = BL.BelgeOnbellek()
        c.yaz("https://example.org/r.pdf", "hash1", {"metin": "eski"})
        self.assertEqual(c.oku("https://example.org/r.pdf", "hash1")["metin"], "eski")
        self.assertIsNone(c.oku("https://example.org/r.pdf", "hash2"))  # yeni belge -> gecersiz
        # Fragment yerine konum alani
        k = BL.konum_dogrula({"url": "https://example.org/r.pdf#page=99", "konum": "page:11/block:3"}, hedef_sayfa=11)
        self.assertTrue(k["ok"])
        k2 = BL.konum_dogrula({"url": "https://example.org/r.pdf#page=11", "konum": "page:4/block:1"}, hedef_sayfa=11)
        self.assertFalse(k2["ok"])

    def test_sentetik_tablo_ogrenci_bag_kopuk_sifreli_eski_ocr_para_birimi(self):
        import belge as BL
        # Ogrenci etiketi baglantisi kopuksa otomatik grafik reddedilir
        tablo_kopuk = {"baslik": "Tarife", "para_birimi": "EUR", "satirlar": [{"etiket": None, "deger": 40}], "dipnot": "Öğrenci tarifesi"}
        self.assertFalse(BL.tablo_grafik_uygun(tablo_kopuk)["uygun"])
        # Para birimi uyumsuz
        tablo_pb = {"baslik": "Tarife", "para_birimi": "TRY", "satirlar": [{"etiket": "Öğrenci", "deger": 40}]}
        self.assertFalse(BL.tablo_grafik_uygun(tablo_pb, beklenen_birim="EUR")["uygun"])
        # Sifreli belge
        self.assertEqual(BL.durum_sinifla({"sifreli": True})["durum"], "sifreli")
        # Eski belge
        self.assertEqual(BL.durum_sinifla({"tarih": "2020-01-01"}, ref_tarih="2026-12-28")["durum"], "eski_belge")
        # Eksik OCR (taranmis sayfa, ocr kapali)
        self.assertEqual(BL.durum_sinifla({"metin_uzunluk": 12, "taranmis": True, "ocr_acik": False})["durum"], "ocr_kapali")
        # Tablo dipnotu korundu
        tablo_ok = {"baslik": "Tarife", "para_birimi": "EUR", "satirlar": [{"etiket": "Öğrenci", "deger": 40}], "dipnot": "Yalnız NRW"}
        r = BL.tablo_grafik_uygun(tablo_ok, beklenen_birim="EUR")
        self.assertTrue(r["uygun"])
        self.assertEqual(r["dipnot"], "Yalnız NRW")


if __name__ == "__main__":
    unittest.main()
