"""Gorev 10 testleri: topluluk/video/gelistirici kanallari (HN, GitHub, CCC, Bluesky/Mastodon, YouTube RSS, VTT)."""
import unittest


class TestToplulukVeVideo(unittest.TestCase):
    def test_kanal_onceligi_ve_varsayilan_kapali_dokunulmazlik(self):
        import topluluk as TP
        self.assertEqual(TP.KANAL_ONCELIK, ("hn", "github", "ccc", "bluesky", "mastodon", "youtube"))
        # Tum kanallar kapaliyken ana yayin degismemeli
        self.assertEqual(TP.topla_topluluk({}, bayraklar={}), {"hn": [], "github": [], "video": [], "not": "kanallar_kapali"})

    def test_hn_en_cok_bes_konu_ve_bes_gecerli_yorum(self):
        import topluluk as TP
        yorumlar = [
            {"id": 1, "by": "bot_user[bot]", "text": "Automated summary"},
            {"id": 2, "deleted": True, "text": ""},
            {"id": 3, "by": "dev1", "text": "Belirgin bellek düşüşü ölçtük."},
            {"id": 4, "by": "dev1", "text": "Belirgin bellek düşüşü ölçtük."},  # tekrar
            {"id": 5, "by": "dev2", "text": "Ubuntu 24.04 kurulumu sorunsuz."},
            {"id": 6, "by": "dev3", "text": "Eski eklentilerle çakışma var."},
            {"id": 7, "by": "dev4", "text": "Test süresi yarıya indi."},
            {"id": 8, "by": "dev5", "text": "Lisans değişikliği incelenmeli."},
            {"id": 9, "by": "dev6", "text": "Altinci yorum alinmamali."},
        ]
        son = TP.hn_yorum_suz(yorumlar, en_cok=5)
        self.assertEqual(len(son), 5)
        # Kullanici adlari disari gereksiz yere tasinmaz
        self.assertTrue(all("yazar" not in s and "by" not in s for s in son))
        self.assertTrue(all(s["tur"] == "topluluk_gorusu" and not s["olgu_kaniti"] for s in son))

    def test_github_surum_lisans_readme_ve_ayni_kisi_kopya(self):
        import topluluk as TP
        g = TP.github_ozet({"full_name": "ornek/arac", "license": {"spdx_id": "MIT"}, "body": "v2.0 kararli"}, "# Baslik\n\nPDF okuma araci.")
        self.assertEqual(g["lisans"], "MIT")
        self.assertIn("PDF okuma araci", g["readme_ozet"])
        # Ayni kisinin iki kanaldaki kopyasi tekillenir
        tekil = TP.kopya_ele([
            {"kisi_hash": "k1", "metin": "Bu yeni derleyici bellek tüketimini ciddi azaltıyor."},
            {"kisi_hash": "k1", "metin": "Bu yeni derleyici bellek tüketimini ciddi azaltıyor."},
        ])
        self.assertEqual(len(tekil), 1)

    def test_video_vtt_meta_koruma_ve_basliktan_haber_yasagi(self):
        import topluluk as TP
        vtt = (
            "WEBVTT\n\nNOTE metadata\n\n"
            "00:00:01.000 --> 00:00:03.000\n<v Konusmaci A><c>Faiz</c> sabit tutuldu.\n\n"
            "00:00:03.000 --> 00:00:05.000\nFaiz sabit tutuldu.\n\n"
            "00:00:05.000 --> 00:00:07.000\nGelecek toplantı Şubat'ta.\n"
        )
        sat = TP.vtt_ayristir(vtt, dil="tr", kaynak_turu="otomatik", makine_cevirisi=True)
        self.assertEqual(len(sat), 2)
        self.assertEqual(sat[0]["zaman"], "00:00:01.000")
        self.assertEqual(sat[0]["konusmaci"], "Konusmaci A")
        self.assertEqual(sat[0]["dil"], "tr")
        self.assertEqual(sat[0]["kaynak_turu"], "otomatik")
        self.assertTrue(sat[0]["makine_cevirisi"])
        # Baglanti veya altyazi yoksa basliktan haber cikarma reddedilir
        self.assertFalse(TP.video_haber_uygun({"baslik": "Önemli Açıklama", "url": "", "altyazi": ""})["uygun"])
        self.assertFalse(TP.video_haber_uygun({"baslik": "Önemli Açıklama", "url": "https://yt.example/1", "altyazi": ""})["uygun"])
        # Dis ses isleme kapali
        self.assertFalse(TP.DIS_SES_ISLEME_AKTIF)

    def test_topluluk_yorumu_ana_olguya_kanit_olamaz(self):
        import topluluk as TP
        son = TP.olgu_kanit_kapisi({"tur": "topluluk_gorusu", "metin": "Bence oran düşecek."})
        self.assertFalse(son["kabul"])


if __name__ == "__main__":
    unittest.main()
