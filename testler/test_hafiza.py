"""Gorev 11 testleri: 90 gunluk olay hafizasi, SQLite FTS5 / fallback, gunluk modda sizinti engeli ve duzeltme."""
import os
import unittest
from datetime import datetime, timedelta, timezone

import testler.yardimci as Y


class TestHafizaVeDuzeltme(unittest.TestCase):
    def test_indeks_90_gun_ve_gunluk_mod_eski_metin_sizdirmaz(self):
        import hafiza as HF
        bugun = datetime(2026, 12, 28, tzinfo=timezone.utc)
        eski_100 = (bugun - timedelta(days=100)).date().isoformat()
        yeni_10 = (bugun - timedelta(days=10)).date().isoformat()
        kayitlar = [
            {"event_id": "ev-eski", "tarih": eski_100, "baslik": "Eski Deutschlandticket haberi", "alan": "fiyat", "yayimlandi": True, "url": "https://eski.example/1", "rakam": "49"},
            {"event_id": "ev-yeni", "tarih": yeni_10, "baslik": "Deutschlandticket fiyatı ve yürürlük", "alan": "fiyat", "yayimlandi": True, "url": "https://eski.example/2", "rakam": "58"},
            {"event_id": "ev-taslak", "tarih": yeni_10, "baslik": "Deutschlandticket taslak deneme", "alan": "fiyat", "yayimlandi": False},
        ]
        with Y.gecici_calisma():
            db = HF.indeks_kur(kayitlar, db_yol="hafiza.sqlite", simdi=bugun)
            self.assertTrue(os.path.exists("hafiza.sqlite"))
            # Gunluk mod: yalniz event_id ve yeniden arastirilacak alan; URL/metin/rakam sizmaz
            son = HF.ara("Deutschlandticket", db_yol="hafiza.sqlite", gunluk_mod=True)
            self.assertEqual([x["event_id"] for x in son], ["ev-yeni"])
            self.assertNotIn("url", son[0])
            self.assertNotIn("rakam", son[0])
            self.assertNotIn("baslik", son[0])
            self.assertEqual(son[0]["yeniden_arastir"], "fiyat")
            # FTS5 aksansiz Turkce/Almanca eslesme
            son2 = HF.ara("deutschlandticket yururluk", db_yol="hafiza.sqlite", gunluk_mod=True)
            self.assertEqual(len(son2), 1)
            # FTS5 kapali yedek arama
            son_yd = HF.ara("Deutschlandticket", db_yol="hafiza.sqlite", gunluk_mod=True, fts5_zorla_kapali=True)
            self.assertEqual(len(son_yd), 1)

    def test_yasam_dongusu_degisim_ve_duzeltme(self):
        import hafiza as HF
        self.assertEqual(HF.ASAMALAR, ("teklif", "kabul", "yayim", "yururluk", "uygulama"))
        # Her iki surum guncel kaynakla dogrulanmadan degisim uretilmez
        d_ret = HF.degisim_uret({"asama": "teklif", "dogrulandi": False}, {"asama": "yururluk", "dogrulandi": True})
        self.assertIsNone(d_ret)
        d_ok = HF.degisim_uret({"asama": "kabul", "dogrulandi": True}, {"asama": "yururluk", "dogrulandi": True})
        self.assertEqual(d_ok["onceki_asama"], "kabul")
        self.assertEqual(d_ok["yeni_asama"], "yururluk")
        # Duzeltme eski yanlisi one cikarmadan neyin degistigini yazar
        dz = HF.duzeltme_notu("yururluk", "Baslangic tarihi 1 Subat olarak guncellendi.")
        self.assertIn("guncellendi", dz["aciklama"])
        # Geri cekme
        gc = HF.geri_cekme_kaydi("ev-yeni", "Kaynak geri cekti")
        self.assertEqual(gc["durum"], "geri_cekildi")

    def test_bozuk_indeks_ana_yayini_durdurmaz_ve_gitignore(self):
        import hafiza as HF
        with Y.gecici_calisma():
            with open("bozuk.sqlite", "wb") as f:
                f.write(b"NOT_A_VALID_SQLITE_FILE")
            self.assertEqual(HF.ara("test", db_yol="bozuk.sqlite", gunluk_mod=True), [])
        with open(os.path.join(Y.KOK, ".gitignore"), encoding="utf8") as f:
            gi = f.read()
        self.assertIn("*.sqlite", gi)
        self.assertIn("*.db", gi)


if __name__ == "__main__":
    unittest.main()
