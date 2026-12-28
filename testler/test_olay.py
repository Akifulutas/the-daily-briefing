"""Gorev 04 testleri: golge olay kumeleme, cok dilli tek olay, karsitliklar, event_id kararligi ve belge izi."""
import os
import unittest
from datetime import datetime, timezone

import testler.yardimci as Y
import topla as T


def _kayit(saat_fark, desk, ad, sahip, tur, baslik, url):
    z = datetime(2026, 12, 28, 6, 0, tzinfo=timezone.utc)
    from datetime import timedelta
    return (z + timedelta(minutes=saat_fark), desk, ad, sahip, tur, baslik, url, "")


class TestOlayVeIddia(unittest.TestCase):
    def test_sirbistan_uc_dil_tek_olay_ve_van_ege_ayri(self):
        import olay as O
        R = [
            _kayit(0, "TR", "AA", "AA", "D", "Sırbistan erken seçimi sonuçlandı, katılım %58", "https://aa.example/s1"),
            _kayit(10, "DE", "Tagesschau", "ARD", "D", "Serbien Wahl entschieden, Beteiligung bei 58 Prozent", "https://ts.example/s2"),
            _kayit(20, "DUNYA", "BBC", "BBC", "D", "Serbia election decided with 58 percent turnout", "https://bbc.example/s3"),
            _kayit(30, "TR", "NTV", "NTV", "H", "Van merkezli 5.1 büyüklüğünde deprem meydana geldi", "https://ntv.example/v1"),
            _kayit(35, "TR", "TRT", "TRT", "D", "Ege Denizi merkezli 5.1 büyüklüğünde deprem kaydedildi", "https://trt.example/e1"),
        ]
        son = O.kumele(R)
        sirb = [k for k in son["kumeler"] if any("s1" in r[6] for r in k["belgeler"])]
        self.assertEqual(len(sirb), 1)
        self.assertEqual(len(sirb[0]["belgeler"]), 3)
        self.assertEqual(sorted(sirb[0]["masalar"]), ["DE", "DUNYA", "TR"])
        # Van ve Ege farkli merkez: ayri olay olmali
        van_k = [k for k in son["kumeler"] if any("v1" in r[6] for r in k["belgeler"])][0]
        ege_k = [k for k in son["kumeler"] if any("e1" in r[6] for r in k["belgeler"])][0]
        self.assertNotEqual(van_k["event_id"], ege_k["event_id"])

    def test_ayni_gun_iki_karar_iki_sarsinti_ve_celiski(self):
        import olay as O
        R = [
            _kayit(0, "EKO", "ECB", "ECB", "K", "ECB faiz kararını açıkladı, mevduat oranı sabit", "https://ecb.example/d1"),
            _kayit(5, "EKO", "Fed", "Fed", "K", "Fed faiz kararını açıkladı, 25 baz puan indirdi", "https://fed.example/d2"),
            _kayit(10, "TR", "AA", "AA", "D", "Ege Denizi 4.8 deprem 06:10'da kaydedildi", "https://aa.example/q1"),
            _kayit(40, "TR", "AA", "AA", "D", "Ege Denizi 5.4 deprem 09:45'te kaydedildi", "https://aa.example/q2"),
            _kayit(50, "DE", "Spiegel", "Spiegel", "H", "Deutschlandticket yeni zam iptal edildi", "https://sp.example/t1"),
            _kayit(55, "DE", "Zeit", "Zeit", "H", "Deutschlandticket yeni zam yürürlüğe başladı", "https://zt.example/t2"),
            _kayit(60, "DUNYA", "Ajans", "Reuters", "H", "Merkez bankası faiz indirimi mesajı verdi", "https://rt.example/mb1"),
            _kayit(65, "DUNYA", "Ajans2", "Reuters", "H", "Central bank signals possible rate cut", "https://rt.example/mb2"),
        ]
        son = O.kumele(R)
        k_bul = lambda parca: next(k for k in son["kumeler"] if any(parca in r[6] for r in k["belgeler"]))
        # ECB ve Fed ayri karar
        self.assertNotEqual(k_bul("d1")["event_id"], k_bul("d2")["event_id"])
        # Ege'de iki ayri buyuklukte/saatte sarsinti
        self.assertNotEqual(k_bul("q1")["event_id"], k_bul("q2")["event_id"])
        # Iptal vs baslangic celiskisi isaretlenir
        self.assertTrue(any(c["tur"] == "durum_celiskisi" for c in son["celiskiler"]))
        # Isimsiz merkez bankasi ayni ajans olsa da ayri uyari veya tek kume?
        # Ajans cevirisi ayni koken, ama isimsiz merkez bankasi otomatik birlesmede dikkat ister
        self.assertIn("belirsiz_kurum", k_bul("mb1")["uyarilar"])

    def test_baslik_guncellemesi_event_id_degistirmez_ve_iz_tam(self):
        import olay as O
        R1 = [_kayit(0, "DE", "Tagesschau", "ARD", "D", "Berlin metro grevi başladı, seferler aksıyor", "https://ts.example/g1")]
        R2 = [_kayit(0, "DE", "Tagesschau", "ARD", "D", "Berlin metro grevi: son durum ve akşam seferleri", "https://ts.example/g1")]
        s1 = O.kumele(R1)
        s2 = O.kumele(R2)
        self.assertEqual(s1["kumeler"][0]["event_id"], s2["kumeler"][0]["event_id"])
        self.assertTrue(O.iz_denetle(R2, s2)["eksiksiz"])

    def test_eski_yeni_kiyas_ve_160_siniri_ile_dosya_listesi(self):
        import olay as O
        R = [_kayit(i, "DUNYA", f"Y{i}", f"S{i}", "H", f"Benzersiz olay basligi {i} ekonomi karar", f"https://s{i}.example/a{i}") for i in range(165)]
        kiyas = O.eski_yeni_kiyas(R)
        self.assertIn("eski_kume_sayisi", kiyas)
        self.assertIn("yeni_kume_sayisi", kiyas)
        self.assertIn("200", kiyas["varsayilan_kurali"])
        # Kritik kuyruk + yeni dosyalar topla.DOSYA ve topla.yml izin listesinde
        self.assertIn("olaylar_tam.jsonl", T.DOSYA)
        self.assertIn("kritik_kuyruk.json", T.DOSYA)
        with open(os.path.join(Y.KOK, ".github", "workflows", "topla.yml"), encoding="utf8") as f:
            yml = f.read()
        self.assertIn("olaylar_tam.jsonl", yml)
        self.assertIn("kritik_kuyruk.json", yml)


if __name__ == "__main__":
    unittest.main()
