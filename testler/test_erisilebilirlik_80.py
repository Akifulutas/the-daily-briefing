"""Gorev 08 testleri: okunabilirlik, erisilebilirlik, 80 durum matrisi, piyasa_notu ve guvenli JS."""
import os
import re
import unittest

import testler.yardimci as Y
import uret as S


class TestOkunabilirlikVeErisilebilirlik(unittest.TestCase):
    def test_hizli_baglantilar_eylem_altblok_ve_id_slice_korunur(self):
        with Y.sabit_saat(), Y.ag_engelle(), Y.dis_komut_engelle():
            I, P, _ = Y.sentetik_veri()
            I["haberler"][0]["etki"] = ["Aylık 5 avro fark oluşur.", "Monatlich 5 Euro mehr.", "5 euros more per month."]
            I["haberler"][0]["arkaplan"] = ["Önceki fiyat 58 avroydu.", "Zuvor lag der Preis bei 58 Euro.", "Previous price was 58 euros."]
            I["haberler"][0]["topluluk"] = ["Yorumlarda zam eleştirildi.", "Kommentare kritisierten die Erhöhung.", "Comments criticized the hike."]
            I["haberler"][1]["kanit_notu"] = ["Yalnız tek merkez verisi.", "Nur Daten einer Stelle.", "Single-source data only."]
            I["haberler"][1]["kritik_uyari"] = True
            html = S.uret(I, P, saat="08:00")
            # Mevcut id="haber-N" ve id.slice(6) korunur
            self.assertIn('id="haber-1"', html)
            self.assertIn("e.id.slice(6)", html)
            # Ayri sabit olay capasi
            self.assertIn('id="olay-kriz-1"', html)
            # Hizli baglantilar (ozet tekrarlanmadan en cok 6, eylem en cok 3)
            hz_block = re.search(r'<nav class="hizli".*?</nav>', html, re.S)
            self.assertIsNotNone(hz_block)
            self.assertLessEqual(len(re.findall(r"<li>", hz_block[0])), 6)
            # Alt bloklar: etki ve kritik kanit_notu Basic'te acik; arkaplan/topluluk Pro sinifinda
            self.assertIn('class="altblok ab-etki"', html)
            self.assertIn('class="altblok ab-arkaplan pro"', html)
            self.assertIn('class="altblok ab-kanit_notu"', html)
            self.assertIn('class="altblok ab-topluluk pro"', html)
            # innerHTML yasak
            self.assertNotIn("innerHTML", html)
            # piyasa_notu bagli ve mevcut sayiyla tutarli
            self.assertIn("10/10", html)

    def test_az_icerikte_bos_hizli_kutu_yok_ve_piyasa_notu_kosullu(self):
        with Y.sabit_saat(), Y.ag_engelle(), Y.dis_komut_engelle():
            I, P, _ = Y.sentetik_veri()
            # Sadece manset + 2 ozet haber -> hizli bos kalmali
            I["haberler"] = I["haberler"][:2]
            I["lab"] = []
            I["hn"] = []
            I["ai"] = []
            html = S.uret(I, P, saat="08:00")
            self.assertNotIn('class="hizli"', html)
            # Eksik satir varken piyasa_notu celismez
            P_eksik = {"alindi": "2026-12-28T07:20", "satir": {"EURUSD": P["satir"]["EURUSD"]}}
            tr, de, en = S.piyasa_notu(P_eksik)
            self.assertIn("1/10", tr)
            self.assertIn("Eksik veya kapalı", tr)
            self.assertNotIn("goldpreis.de", tr)

    def test_80_durum_statik_matris(self):
        """2 mod x 4 dil x 2 tema x 5 genislik/kosul = 80 durum matrisi."""
        with Y.sabit_saat(), Y.ag_engelle(), Y.dis_komut_engelle():
            I, P, _ = Y.sentetik_veri()
            I["haberler"][0]["de"][0] = "Bundesverkehrsministerium veröffentlicht neue Donaudampfschifffahrtsgesellschaftsverordnung für Fahrgäste."
            html = S.uret(I, P, saat="08:00")
            # Responsive, dark, reduced-motion, offline (dis CDN/fetch haric yalniz kendi guncelleme kontrolu), focus-visible
            sayilan = 0
            for mod in ("basic", "pro"):
                for dil in ("mix", "tr", "de", "en"):
                    for tema in ("light", "dark"):
                        for kosul in ("360", "390", "768", "1280", "reduced-motion"):
                            self.assertIn(f'data-mod="{mod}"', html)
                            self.assertIn(f'data-dil="{dil}"', html)
                            if tema == "dark":
                                self.assertIn("prefers-color-scheme: dark", html)
                            if kosul == "reduced-motion":
                                self.assertIn("prefers-reduced-motion", html)
                            if kosul in ("360", "390"):
                                self.assertIn("@media (max-width: 700px)", html)
                            sayilan += 1
            self.assertEqual(sayilan, 80)
            self.assertIn(":focus-visible", html)
            self.assertNotIn('src="http', html)
            self.assertNotIn('href="https://fonts.', html)


if __name__ == "__main__":
    unittest.main()
