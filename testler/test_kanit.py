"""Gorev 02 testleri: kanit modelleri, bagimsiz koken, risk sinifi ve Decimal sayi baglama."""
import json
import os
import unittest

import testler.yardimci as Y


class TestKanitVeBagimsizlik(unittest.TestCase):
    def test_ayni_sahip_ve_ajans_ikinci_kaynak_sayilmaz(self):
        import kanit as K
        kayit = K.kaynak_kaydi()
        # ARD: tagesschau.de + wdr.de ayni sahip
        b1 = K.Belge("b1", "https://www.tagesschau.de/a", sahip=K.sahip_bul("https://www.tagesschau.de/a", kayit), ajans="ARD")
        b2 = K.Belge("b2", "https://www1.wdr.de/b", sahip=K.sahip_bul("https://www1.wdr.de/b", kayit), ajans="ARD")
        iddia = K.Iddia("i1", "kriz-1", "metin", ["b1", "b2"], risk="kriz")
        son = K.bagimsizlik_karari(iddia, {"b1": b1, "b2": b2})
        self.assertEqual(son["durum"], "yetersiz")
        self.assertEqual(son["bagimsiz_sayi"], 1)

        # Iki ayri kurulus
        b3 = K.Belge("b3", "https://www.spiegel.de/c", sahip=K.sahip_bul("https://www.spiegel.de/c", kayit))
        iddia2 = K.Iddia("i2", "kriz-1", "metin", ["b1", "b3"], risk="kriz")
        self.assertEqual(K.bagimsizlik_karari(iddia2, {"b1": b1, "b3": b3})["durum"], "onay")

        # Bilinmeyen alan adi varsayilan olarak bagimsiz sayilmamali
        b_bil1 = K.Belge("bu1", "https://bilinmeyen-a.example/x", sahip=K.sahip_bul("https://bilinmeyen-a.example/x", kayit))
        b_bil2 = K.Belge("bu2", "https://bilinmeyen-b.example/y", sahip=K.sahip_bul("https://bilinmeyen-b.example/y", kayit))
        self.assertEqual(b_bil1.sahip, "bilinmiyor")
        self.assertEqual(K.bagimsizlik_karari(K.Iddia("i3", "kriz-1", "x", ["bu1", "bu2"], risk="kriz"), {"bu1": b_bil1, "bu2": b_bil2})["durum"], "inceleme")

        # Ayni ajans iki alan adi (dpa)
        ba = K.Belge("ba", "https://www.spiegel.de/1", sahip="Spiegel", ajans="dpa")
        bb = K.Belge("bb", "https://www.faz.net/2", sahip="FAZ", ajans="dpa")
        self.assertEqual(K.bagimsizlik_karari(K.Iddia("i4", "kriz-1", "x", ["ba", "bb"], risk="kriz"), {"ba": ba, "bb": bb})["durum"], "yetersiz")

    def test_tek_resmi_karar_ve_eklenen_tahmin(self):
        import kanit as K
        b_resmi = K.Belge("r1", "https://www.bundesregierung.de/karar", sahip="Bundesregierung", tur="K", kendi_karari=True)
        # Gerekce/kapsam yoksa inceleme
        i_eksik = K.Iddia("ir0", "hak-1", "Karar", ["r1"], risk="hak", istisna_turu="kendi_karari")
        self.assertEqual(K.bagimsizlik_karari(i_eksik, {"r1": b_resmi})["durum"], "inceleme")
        # Gerekce + kapsam varsa tek resmi karar yeterli
        i_ok = K.Iddia("ir1", "hak-1", "Karar", ["r1"], risk="hak", istisna_turu="kendi_karari", istisna_gerekce="Resmî karar metni", istisna_kapsam="yalniz karar tarihi ve tutari")
        self.assertEqual(K.bagimsizlik_karari(i_ok, {"r1": b_resmi})["durum"], "onay")
        # Ayni karara eklenmis tahmin tek kaynak istisnasi alamaz
        i_tahmin = K.Iddia("ir2", "hak-1", "Enflasyon artacak", ["r1"], risk="para", istisna_turu="kendi_karari", istisna_gerekce="Resmî karar metni", istisna_kapsam="tahmin", icerik_turu="tahmin")
        self.assertEqual(K.bagimsizlik_karari(i_tahmin, {"r1": b_resmi})["durum"], "yetersiz")

    def test_kanit_meta_sema_ve_hata_kontrolleri(self):
        import kanit as K
        with Y.gecici_calisma():
            with open("kanit_meta.json", "w", encoding="utf8") as f:
                json.dump({
                    "schema_version": 1,
                    "belgeler": [{"id": "b1", "url": "https://www.bundesbank.de/x", "sahip": "Bundesbank", "konum": "page:3"}],
                    "iddialar": [{"id": "c1", "haber_id": "h1", "metin": "Faiz %2", "belge_refs": ["b1"], "risk": "para"}],
                }, f)
            meta = K.meta_yukle("kanit_meta.json")
            self.assertEqual(meta["schema_version"], 1)
            # Yinelenen kimlik acik hata
            with open("bozuk_dup.json", "w", encoding="utf8") as f:
                json.dump({"schema_version": 1, "belgeler": [{"id": "b1", "url": "https://a.de"}, {"id": "b1", "url": "https://b.de"}], "iddialar": []}, f)
            with self.assertRaises(ValueError):
                K.meta_yukle("bozuk_dup.json")
            # Gecersiz referans acik hata
            with open("bozuk_ref.json", "w", encoding="utf8") as f:
                json.dump({"schema_version": 1, "belgeler": [], "iddialar": [{"id": "c1", "haber_id": "h1", "metin": "x", "belge_refs": ["yok"]}]}, f)
            with self.assertRaises(ValueError):
                K.meta_yukle("bozuk_ref.json")

    def test_decimal_birim_puan_tarih_ve_ceviri_denetimi(self):
        import kanit as K
        # 12 ile 120 ayni sayilmaz
        self.assertEqual(K.sayi_denetle("Faiz 120 baz puan", "Faiz 12 baz puan")[0]["durum"], "uyusmaz")
        # %2 ile 2 puan karismamali
        self.assertEqual(K.sayi_denetle("Artış %2 oldu", "Artış 2 puan oldu")[0]["durum"], "birim_celiskisi")
        # Ay/gun karismamali (03.05 vs 05.03)
        self.assertTrue(any(x["durum"] == "tarih_celiskisi" for x in K.tarih_denetle("2026-05-03", "2026-03-05")))
        # Kabul vs yururluk celiskisi editor kuyruguna duser
        self.assertEqual(K.durum_farki("Tasarı kabul edildi", "Düzenleme yürürlüğe girdi")["durum"], "inceleme")
        # Yanlis ceviri: TR 150 bin, EN 15,000
        h = {"id": "c1", "bolum": "hayat", "tr": ["150 bin kişi yararlanacak."], "de": ["150.000 Personen profitieren."], "en": ["15,000 people will benefit."]}
        uyus = K.diller_arasi_sayi_kontrol(h)
        self.assertTrue(uyus, "Yanlis ceviri sayisi yakalanmaliydi")
        # risk sinifi bolumden bagimsiz
        self.assertEqual(K.risk_sinifi({"bolum": "teknoloji", "tr": ["Yeni düzenleme ile maaş ödemesi değişiyor."]}), "para")
        self.assertEqual(K.risk_sinifi({"bolum": "dunya", "tr": ["Aşı sonrası yan etki çalışması yayımlandı."]}), "saglik")


if __name__ == "__main__":
    unittest.main()
