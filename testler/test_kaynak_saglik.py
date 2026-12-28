"""Gorev 05 testleri: kayipsiz topla.F kayit defteri, kaynak sagligi, regressed, ritim ve --json."""
import json
import os
import subprocess
import sys
import unittest
from datetime import datetime, timedelta, timezone

import testler.yardimci as Y
import topla as T


class TestKaynakSaglikVeDefter(unittest.TestCase):
    def test_kayipsiz_f_kayitlari_ve_coklu_masa(self):
        import kaynaklar as KR
        defter = KR.defter_oku()
        # Baslangic kesiti: 152 satir, 151 benzersiz URL, 127 grup (yalniz kesit olcumu)
        self.assertEqual(len(defter), 152)
        self.assertEqual(len({k["url"] for k in defter}), 151)
        self.assertEqual(len({k["sahip"] for k in defter}), 127)
        # BleepingComputer iki masada (TEK ve GUV) kayipsiz tutulur
        bc = [k for k in defter if "bleepingcomputer.com" in k["url"]]
        self.assertEqual(sorted(k["masa"] for k in bc), ["GUV", "TEK"])
        # Yeni kaynak eklenince sabit toplam zorunlulugu yok
        ek = T.F + "\nBILIM 72 U Quanta Quanta https://www.quantamagazine.org/feed/"
        self.assertEqual(len(KR.defter_oku(ek)), 153)

    def test_saglik_iki_ardisik_tur_ve_regressed(self):
        import kaynaklar as KR
        t1 = datetime(2026, 12, 28, 6, 0, tzinfo=timezone.utc)
        t2 = t1 + timedelta(hours=1)
        t3 = t2 + timedelta(hours=1)
        with Y.gecici_calisma():
            # Tur 1: ok
            s1 = KR.saglik_guncelle({}, [
                {"ad": "A", "masa": "DE", "sahip": "ARD", "tur": "D", "h": 24, "durum": "ok", "kayit": 10, "son_kayit": t1.isoformat(), "hata_kodu": ""},
            ], simdi=t1)
            KR.saglik_kaydet(s1)
            # Veri dali sifirlama simulasyonu: dosyadan geri yukle
            yuklu = KR.saglik_yukle()
            self.assertEqual(yuklu["kaynaklar"]["DE:A"]["ilk_basari"], t1.isoformat())
            self.assertEqual(yuklu["kaynaklar"]["DE:A"]["son_basari"], t1.isoformat())

            # Tur 2: 403 -> regressed True, ilk/son basari korunur
            s2 = KR.saglik_guncelle(yuklu, [
                {"ad": "A", "masa": "DE", "sahip": "ARD", "tur": "D", "h": 24, "durum": "hata", "kayit": 0, "son_kayit": "", "hata_kodu": "PLATFORM_BLOCKED", "bekle_sn": 3600},
            ], simdi=t2)
            kay = s2["kaynaklar"]["DE:A"]
            self.assertTrue(kay["regressed"])
            self.assertEqual(kay["ardisik_hata"], 1)
            self.assertEqual(kay["son_basari"], t1.isoformat())
            self.assertEqual(kay["onceki_durum"], "ok")
            self.assertEqual(kay["son_hata_kodu"], "PLATFORM_BLOCKED")
            self.assertIn("guvenilirlik", kay)  # saglik != editoryel guvenilirlik ayrimi

            # Tur 3: toparlanma -> ardisik_hata sifirlanir, regressed False
            s3 = KR.saglik_guncelle(s2, [
                {"ad": "A", "masa": "DE", "sahip": "ARD", "tur": "D", "h": 24, "durum": "ok", "kayit": 12, "son_kayit": t3.isoformat(), "hata_kodu": ""},
            ], simdi=t3)
            self.assertFalse(s3["kaynaklar"]["DE:A"]["regressed"])
            self.assertEqual(s3["kaynaklar"]["DE:A"]["ardisik_hata"], 0)

    def test_ritim_alarmlari_ve_403_429_503_bos_gun(self):
        import kaynaklar as KR
        simdi = datetime(2026, 12, 28, 12, 0, tzinfo=timezone.utc)
        eski_2gun = (simdi - timedelta(hours=50)).isoformat()
        sonuc = [
            {"ad": "Gunluk403", "masa": "DE", "sahip": "X", "tur": "H", "h": 24, "durum": "hata", "kayit": 0, "son_kayit": "", "hata_kodu": "PLATFORM_BLOCKED"},
            {"ad": "HaftalikBos", "masa": "MUH", "sahip": "Y", "tur": "K", "h": 168, "durum": "ok", "kayit": 0, "son_kayit": eski_2gun, "hata_kodu": ""},
            {"ad": "Olay429", "masa": "GUV", "sahip": "Z", "tur": "K", "h": 96, "durum": "hata", "kayit": 0, "son_kayit": "", "hata_kodu": "RATE_LIMITED", "bekle_sn": 60},
            {"ad": "Tarihsiz", "masa": "DE", "sahip": "W", "tur": "H", "h": 24, "durum": "ok", "kayit": 5, "son_kayit": "", "hata_kodu": ""},
        ]
        s = KR.saglik_guncelle({}, sonuc, simdi=simdi)
        alarmlar = KR.alarm_listesi(s, simdi=simdi)
        adlar = {a["anahtar"] for a in alarmlar}
        self.assertIn("DE:Gunluk403", adlar)
        self.assertNotIn("MUH:HaftalikBos", adlar)  # haftalik ritimde 50 saat bos gun normal
        self.assertIn("GUV:Olay429", adlar)
        self.assertIn("DE:Tarihsiz", adlar)

    def test_brifing_json_zarfi_ve_gizli_maskeleme(self):
        import brifing as B
        zarf = B.json_zarf("durum_test", ok=False, hata_kodu="PLATFORM_BLOCKED", hata_ileti="https://u:s3cret@a.de/?token=XYZ")
        self.assertTrue(zarf["schema_version"] == 1 and not zarf["ok"])
        metin = json.dumps(zarf)
        self.assertNotIn("s3cret", metin)
        self.assertNotIn("XYZ", metin)
        # CLI --json stdout tek JSON nesnesi
        r = subprocess.run([sys.executable, os.path.join(Y.ARAC, "brifing.py"), "--json", "ornek", "cubuk"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)
        veri = json.loads(r.stdout)
        self.assertTrue(veri["ok"])
        self.assertEqual(veri["action"], "ornek")


if __name__ == "__main__":
    unittest.main()
