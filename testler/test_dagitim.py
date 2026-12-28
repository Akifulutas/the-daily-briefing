"""Gorev 12 testleri: Atom feed uretimi (ElementTree), id tekilligi, 30 sayi siniri, XML karakterleri ve sahte bildirim."""
import unittest
import xml.etree.ElementTree as ET
from datetime import datetime, timezone


class TestAtomVeDagitim(unittest.TestCase):
    def test_atom_kimlik_sabah_aksam_tekil_ve_30_siniri(self):
        import dagitim as DG
        sayilar = []
        for i in range(35):
            gun = f"2026-11-{(i % 28) + 1:02d}"
            dilim = "sabah" if i % 2 == 0 else "aksam"
            sayilar.append({
                "tarih": gun, "dilim": dilim, "saat": "08:00" if dilim == "sabah" else "20:00",
                "baslik": {"tr": f"Bülten {i} & <Test>", "de": f"Ausgabe {i}", "en": f"Edition {i}"},
                "ozet": {"tr": "Özet metin.", "de": "Kurzfassung.", "en": "Summary."},
                "arsiv_dosya": f"Briefing-{gun}-{'0800' if dilim == 'sabah' else '2000'}.html",
                "guncelleme": "2026-12-28T08:00:00+01:00",
            })
        # Kisa sayi ve ayni dilim guncellemesi ikinci kayit olusturmamali
        sayilar.append(dict(sayilar[-1], baslik={"tr": "Güncellenmiş Bülten", "de": "Aktualisiert", "en": "Updated"}, kisa=False))
        sayilar.append(dict(sayilar[-1], baslik={"tr": "Kısa Sayı", "de": "Kurzausgabe", "en": "Short"}, kisa=True))

        xml_tr = DG.atom_uret(sayilar, dil="tr", temel_url="https://akifulutas.github.io/the-daily-briefing/")
        kok = ET.fromstring(xml_tr)
        ns = {"a": "http://www.w3.org/2005/Atom"}
        girisler = kok.findall("a:entry", ns)
        self.assertLessEqual(len(girisler), 30)
        ids = [g.find("a:id", ns).text for g in girisler]
        self.assertEqual(len(ids), len(set(ids)), "Ayni dilim icin tek kimlik olmali")
        # Dil surumu ?lang=tr baglantisi
        link_href = girisler[0].find("a:link", ns).attrib["href"]
        self.assertTrue(link_href.startswith("https://"))
        self.assertIn("lang=tr", link_href)
        # XML karakterleri guvenli ve gecerli parse edildi
        self.assertIn("+01:00", girisler[0].find("a:updated", ns).text)
        # Alternate baglantilari ve dort dosya
        alt = DG.alternate_baglantilar("https://akifulutas.github.io/the-daily-briefing/")
        self.assertEqual(len(alt), 4)
        dosyalar = DG.ek_feed_dosyalari(sayilar, temel_url="https://akifulutas.github.io/the-daily-briefing/")
        self.assertEqual(set(dosyalar.keys()), {"feed.xml", "feed-tr.xml", "feed-de.xml", "feed-en.xml"})
        self.assertNotIn("?lang=", ET.fromstring(dosyalar["feed.xml"]).find("a:entry/a:link", ns).attrib["href"])
        with self.assertRaises(ValueError):
            DG.atom_uret(sayilar, dil="tr", temel_url="http://example.org/")
        with self.assertRaises(ValueError):
            DG.atom_uret([dict(sayilar[0], guncelleme="2026-12-28T08:00:00")], dil="tr")

    def test_atom_kapaliyken_web_degismez_ve_sahte_bildirim(self):
        import dagitim as DG
        import brifing as B
        self.assertFalse(DG.ATOM_AKTIF_VARSAYILAN)
        with self.assertRaises(ValueError):
            B._bas("yok.html", "08:00", ek_dosyalar={"../disari.xml": "x"})
        gonderilen = []

        def sahte_gonder(hedef, yuk):
            gonderilen.append((hedef, yuk))
            return True

        istemci = DG.BildirimIstemcisi(gonderici=sahte_gonder)
        # Ilk gonderim ok, ayni kimlikte ikinci gonderim tekrar engelli
        r1 = istemci.gonder("2026-12-28-sabah", "https://ntfy.example/gizli?token=SECRET", ["B1", "B2"])
        r2 = istemci.gonder("2026-12-28-sabah", "https://ntfy.example/gizli?token=SECRET", ["B1", "B2"])
        self.assertTrue(r1["ok"])
        self.assertEqual(r2["durum"], "tekrar_atlandi")
        self.assertEqual(len(gonderilen), 1)
        self.assertNotIn("SECRET", r1["hedef_maskeli"])

        # Basarisiz bildirim yayini bozmaz
        bozuk = DG.BildirimIstemcisi(gonderici=lambda h, y: (_ for _ in ()).throw(RuntimeError("ag kapali")))
        rb = bozuk.gonder("2026-12-28-aksam", "https://discord.example/hook?key=XYZ", ["B1"])
        self.assertFalse(rb["ok"])
        self.assertTrue(rb["yayin_korundu"])
        self.assertNotIn("XYZ", rb["hata"])


if __name__ == "__main__":
    unittest.main()
