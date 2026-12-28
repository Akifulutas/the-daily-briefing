"""Gorev 07 testleri: 6 editoryel profil semasi, asamali secim, olumsuz senaryolar ve istege bagli alt bloklar."""
import unittest


class TestProfiller(unittest.TestCase):
    def test_alti_profil_sema_ve_ayri_asamalar(self):
        import profiller as PR
        p = PR.profiller()
        self.assertEqual(len(p), 6)
        self.assertEqual(set(p), {"hayat_ve_hak", "teknoloji_ai", "bilim_arastirma", "ekonomi_finans", "derin_okuma", "kriz_ve_dunya"})
        adaylar = [
            {"id": "z1", "event_id": "e1", "zorunlu": True, "yayin": 2, "ilgi_puan": None, "etki_puan": 90, "baslik": "Acil güvenlik uyarısı"},
            {"id": "z2", "event_id": "e2", "zorunlu": False, "yayin": 6, "ilgi_puan": 200, "etki_puan": 50, "baslik": "Yaygın haber"},
        ]
        son = PR.secim_asamalari(adaylar, kota=1)
        # Zorunlu haber kota yuzunden dusmemeli
        self.assertIn("z1", [x["id"] for x in son["zorunlu_gundem"]])
        self.assertTrue(son["eksik_ilgi_kaydi"], "Eksik ilgi verisi kaydedilmeli")
        # Olculen ilgi ile bagimsiz yayin yayginligi ayri tutulur
        self.assertNotEqual(son["ayrim"]["ilgi_alani"], son["ayrim"]["yayginlik_alani"])

    def test_olumsuz_senaryolar(self):
        import profiller as PR
        # 1) Zorunlu haber kota nedeniyle disarida birakilirsa red
        hata1 = PR.secim_denetle(
            adaylar=[{"id": "a", "event_id": "e1", "zorunlu": True}],
            secilen=[{"id": "b", "event_id": "e2", "zorunlu": False}],
        )
        self.assertTrue(any("zorunlu" in x.lower() for x in hata1))
        # 2) Ayni olay tekrar secilirse red
        hata2 = PR.secim_denetle(
            adaylar=[],
            secilen=[{"id": "a", "event_id": "e1"}, {"id": "b", "event_id": "e1"}],
        )
        self.assertTrue(any("tekrar" in x.lower() for x in hata2))
        # 3) Basin bulteni olumlu sonuc sayilirsa red
        hata3 = PR.blok_denetle({"id": "h1", "profil": "bilim_arastirma", "kaynak_turu": "basin_bulteni", "etiket_sonuc": "olumlu_sonuc"})
        self.assertTrue(any("bülteni" in x.lower() or "bulten" in x.lower() for x in hata3))
        # 4) Temelsiz topluluk genellemesi red
        hata4 = PR.blok_denetle({"id": "h2", "profil": "teknoloji_ai", "topluluk": ["Herkes bu modele bayılıyor.", "Alle lieben es.", "Everyone loves it."], "topluluk_iddia_refs": []})
        self.assertTrue(any("topluluk" in x.lower() for x in hata4))

    def test_eksik_opsiyonel_alan_ana_haberi_dusurmez_ana_iddia_dusurur(self):
        import profiller as PR
        ok = PR.haber_profil_karari({"id": "h1", "profil": "hayat_ve_hak", "ana_iddia_dogrulandi": True, "etki": None, "arkaplan": None})
        self.assertTrue(ok["yayinlanabilir"])
        ret = PR.haber_profil_karari({"id": "h2", "profil": "hayat_ve_hak", "ana_iddia_dogrulandi": False, "etki": ["x", "x", "x"]})
        self.assertFalse(ret["yayinlanabilir"])
        # Kritik uyari gizlenmez
        uy = PR.haber_profil_karari({"id": "h3", "profil": "hayat_ve_hak", "ana_iddia_dogrulandi": True, "kritik_uyari": True})
        self.assertTrue(uy["basic_gorunur"])


if __name__ == "__main__":
    unittest.main()
