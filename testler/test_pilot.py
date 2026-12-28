"""Gorev 06 testleri: kaynak genisletme pilotu (kapali bayraklar, kesif adaptörleri, DWD, GitHub surum ayrimi)."""
import unittest
from datetime import datetime, timezone


class TestKaynakPilot(unittest.TestCase):
    def test_kayit_defteri_hepsi_varsayilan_kapali(self):
        import pilot as P
        kayit = P.pilot_kayit_defteri()
        self.assertTrue(len(kayit) >= 12)
        for ad in ("EPDK", "BTK", "Aachen", "ASEAG", "RKI", "BA", "DWD", "Quanta", "LWN", "vLLM"):
            self.assertIn(ad, kayit)
            self.assertFalse(kayit[ad]["aktif"], f"{ad} varsayilan kapali olmali")

    def test_dalga1_kesif_sayfasi_kanit_degil_belge_baglantisi_cikarir(self):
        import pilot as P
        html_ornek = '''
        <html><body>
          <a href="/duyuru/2026-12-28-tarife-karari">28.12.2026 Tarife Kurulu Kararı Yayımlandı</a>
          <a href="/hakkimizda">Hakkımızda</a>
        </body></html>'''
        cikti = P.kesif_ayristir("EPDK", html_ornek, "https://www.epdk.gov.tr/duyurular")
        self.assertEqual(len(cikti), 1)
        self.assertEqual(cikti[0]["nihai_url"], "https://www.epdk.gov.tr/duyuru/2026-12-28-tarife-karari")
        self.assertEqual(cikti[0]["tur"], "kesif_adayi")
        self.assertFalse(cikti[0]["kanit_olabilir"])
        self.assertEqual(cikti[0]["sahip"], "EPDK")

    def test_dwd_sarmal_saat_dilimi_bitis_bolge_ve_tekrar(self):
        import pilot as P
        sarmal = {
            "warnings": [
                {"id": "W1", "headline": "Sturmwarnung Aachen", "regionName": "Städteregion Aachen", "start": "2026-12-28T06:00:00Z", "end": "2026-12-28T18:00:00Z"},
                {"id": "W1", "headline": "Sturmwarnung Aachen", "regionName": "Städteregion Aachen", "start": "2026-12-28T06:00:00Z", "end": "2026-12-28T18:00:00Z"},
                {"id": "W2", "headline": "Alte Warnung", "regionName": "Städteregion Aachen", "start": "2026-12-26T06:00:00Z", "end": "2026-12-27T06:00:00Z"},
            ]
        }
        simdi = datetime(2026, 12, 28, 12, 0, tzinfo=timezone.utc)
        son = P.dwd_ayristir(sarmal, bolge="Aachen", simdi=simdi)
        self.assertEqual(len(son), 1)  # tekrar + suresi dolmus elendi
        self.assertEqual(son[0]["id"], "W1")
        self.assertEqual(son[0]["bolge"], "Städteregion Aachen")

    def test_github_surum_kararli_on_surum_ayna_ayrimi(self):
        import pilot as P
        atom = '''<feed>
          <entry><title>v0.8.0</title><link href="https://github.com/vllm-project/vllm/releases/tag/v0.8.0"/><updated>2026-12-28T05:00:00Z</updated></entry>
          <entry><title>v0.9.0-rc1</title><link href="https://github.com/vllm-project/vllm/releases/tag/v0.9.0-rc1"/><updated>2026-12-28T06:00:00Z</updated></entry>
          <entry><title>mirror-sync</title><link href="https://github.com/KiCad/kicad-source-mirror/releases/tag/9.0.1"/><updated>2026-12-28T04:00:00Z</updated></entry>
        </feed>'''
        son = P.github_surum_ayristir(atom)
        siniflar = {x["baslik"]: x["surum_turu"] for x in son}
        self.assertEqual(siniflar["v0.8.0"], "kararli")
        self.assertEqual(siniflar["v0.9.0-rc1"], "on_surum")
        self.assertEqual(siniflar["mirror-sync"], "ayna")

    def test_hatali_akis_sonraki_masayi_durdurmaz_ve_golge_rapor(self):
        import pilot as P
        rapor = P.pilot_calistir_golge(veri_haritasi={
            "EPDK": {"hata": "TIMEOUT"},
            "Quanta": {"html": "<rss><item><title>Quantum Test</title><link>https://quantamagazine.org/q1</link><pubDate>Mon, 28 Dec 2026 05:00:00 GMT</pubDate></item></rss>"},
        }, simdi=datetime(2026, 12, 28, 12, 0, tzinfo=timezone.utc))
        self.assertEqual(rapor["durumlar"]["EPDK"]["durum"], "hata")
        self.assertEqual(rapor["durumlar"]["Quanta"]["gecerli_kayit"], 1)
        self.assertEqual(rapor["durumlar"]["Quanta"]["son_72s"], 1)
        self.assertIn("geri_alma", rapor)


if __name__ == "__main__":
    unittest.main()
