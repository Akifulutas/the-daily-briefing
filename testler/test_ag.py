"""Gorev 01 testleri: URL anahtari, guvenli ag istemcisi, icerik turu, duvar algilama ve Retry-After."""
import io
import unittest
from email.message import Message
from unittest import mock
from urllib.error import HTTPError

import testler.yardimci as Y
import topla as T


class _SahteYanit:
    def __init__(self, body, status=200, headers=None, url="https://example.org/haber"):
        self._buf = io.BytesIO(body if isinstance(body, bytes) else body.encode("utf8"))
        self.status = status
        self.code = status
        msg = Message()
        for k, v in (headers or {}).items():
            msg[k] = v
        self.headers = msg
        self._url = url

    def read(self, n=-1):
        return self._buf.read(n)

    def geturl(self):
        return self._url

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class TestAgVeUrl(unittest.TestCase):
    def test_mevcut_bug_goster_id_42_ve_43_cakismamali(self):
        u1 = "https://example.org/a?utm_source=x&id=42"
        u2 = "https://example.org/a?utm_source=x&id=43"
        self.assertNotEqual(T.temiz(u1), T.temiz(u2))

    def test_url_anahtari_takip_ve_korunan_parametreler(self):
        import ag
        # Takip bastan, ortada, sonda
        a = ag.url_anahtari("https://Example.ORG:443/haber/?utm_source=rss&id=42&fbclid=aaa#bolum")
        b = ag.url_anahtari("https://example.org/haber?id=42&gclid=bbb")
        self.assertEqual(a, b)
        # Tekrarli id, bos deger, sira korunur
        c = ag.url_anahtari("https://example.org/a?id=1&id=2&bos=&ref=resmi&lang=de&date=2026-12-28&sig=abc")
        d = ag.url_anahtari("https://example.org/a?id=2&id=1&bos=&ref=resmi&lang=de&date=2026-12-28&sig=abc")
        self.assertNotEqual(c, d)
        self.assertIn("id=1", c)
        self.assertIn("id=2", c)
        self.assertIn("bos=", c)
        self.assertIn("ref=resmi", c)
        self.assertIn("lang=de", c)
        self.assertIn("date=2026-12-28", c)
        self.assertIn("sig=abc", c)
        # Kullaniciya sunulan URL ayrilir
        self.assertEqual(ag.sunum_url("https://example.org/a?utm_medium=mail&id=42#top"), "https://example.org/a?id=42")
        # Farkli port
        self.assertNotEqual(ag.url_anahtari("https://example.org:8443/a"), ag.url_anahtari("https://example.org/a"))

    def test_ssrf_ozel_ag_port_ve_maskeleme(self):
        import ag
        for kotu in (
            "file:///etc/passwd",
            "ftp://example.org/a",
            "http://127.0.0.1/a",
            "http://127.1/a",
            "http://2130706433/a",
            "http://0x7f000001/a",
            "http://169.254.169.254/latest/meta-data/",
            "http://metadata.google.internal/",
            "http://service.internal/x",
            "http://user:pass@example.org/a",
            "https://example.org:8080/a",
        ):
            with self.assertRaises(ag.AgHatasi, msg=f"Engellenmeliydi: {kotu}") as ctx:
                ag.guvenli_url_dogrula(kotu)
            self.assertEqual(ctx.exception.kod, ag.UNSAFE_URL)
        self.assertTrue(ag.host_matches("https://www.tagesschau.de/x", "tagesschau.de"))
        self.assertFalse(ag.host_matches("https://tagesschau.de.evil.test/x", "tagesschau.de"))
        self.assertFalse(ag.host_matches("https://tagesschau.de@evil.test/x", "tagesschau.de"))
        self.assertEqual(
            ag.scrub_url_credentials("https://ali:gizli@ornek.de/api?api_key=XYZ&ok=1#token=999"),
            "https://***@ornek.de/api?api_key=***&ok=1#token=***",
        )

    def test_icerik_turu_ve_pdf_html_durmasi(self):
        import ag
        pdf_bayt = b"%PDF-1.4\n% 5 0 obj << /Type /Catalog >> endobj\n"
        self.assertEqual(ag.tur_belirle("application/pdf", pdf_bayt, "https://www.resmigazete.gov.tr/20261228-6.pdf"), "pdf")
        self.assertEqual(ag.tur_belirle("text/html", pdf_bayt, "https://example.org/doc"), "pdf")
        self.assertEqual(ag.tur_belirle("application/rss+xml", b"<rss><channel></channel></rss>", "https://e.org/f"), "rss")
        self.assertEqual(ag.tur_belirle("application/json", b'{"ok":true}', "https://e.org/j"), "json")
        self.assertEqual(ag.tur_belirle("text/html", b"<html><body>Merhaba</body></html>", "https://e.org/p"), "html")
        self.assertEqual(ag.tur_belirle("application/octet-stream", b"\x00\x01\x02\x03\xff\xfe", "https://e.org/b"), "binary")
        istemci = ag.AgIstemci(opener=lambda req, timeout: _SahteYanit(pdf_bayt, headers={"Content-Type": "application/pdf"}), cozumleyici=lambda h, p: ["93.184.216.34"])
        with self.assertRaises(ag.AgHatasi) as ctx:
            istemci.metin_al("https://example.org/belge.pdf")
        self.assertEqual(ctx.exception.kod, ag.PDF_BINARY)

    def test_duvar_algilama_ve_kisa_duyuru(self):
        import ag
        # Just a moment... ve unicode ellipsis (…)
        self.assertTrue(ag.duvar_mi("Just a moment... - Example", "Checking your browser before accessing example.com."))
        self.assertTrue(ag.duvar_mi("Just a moment…", "Performing security verification"))
        self.assertTrue(ag.duvar_mi("Access Denied | Site", "You do not have permission"))
        self.assertTrue(ag.duvar_mi("Article", "Please sign in to continue."))
        # Gercek kisa resmi duyuru yalniz kisa diye reddedilmemeli
        self.assertFalse(ag.duvar_mi("Resmî Duyuru", "1 Ocak itibarıyla başvuru süresi 15 gün uzatıldı."))
        # Tam metin icinde login baglantisi olan normal haber
        uzun = "Parlamento yeni bütçeyi onayladı. " * 12 + " Abone olmak için sign in yapabilirsiniz."
        self.assertFalse(ag.duvar_mi("Yeni Bütçe Kabul Edildi", uzun))

    def test_hatali_kodlama_boyut_siniri_ve_metin_kesme(self):
        import ag
        # cp1254 / iso-8859-1 superset
        raw_tr = "İstanbul için düzenleme yürürlüğe girdi.".encode("cp1254")
        self.assertIn("İstanbul", ag.coz(raw_tr, "iso-8859-1"))
        # Boyut siniri
        buyuk = b"a" * 200
        istemci = ag.AgIstemci(max_bayt=100, opener=lambda req, timeout: _SahteYanit(buyuk, headers={"Content-Type": "text/plain"}), cozumleyici=lambda h, p: ["93.184.216.34"])
        with self.assertRaises(ag.AgHatasi) as ctx:
            istemci.al("https://example.org/buyuk")
        self.assertEqual(ctx.exception.kod, ag.TOO_LARGE)
        # Onizlemede bas/orta/son, kanitta kapsam korunur
        metin = "BAS_" + ("x" * 200) + "_ORTA_" + ("y" * 200) + "_SON"
        on = ag.metin_kes(metin, 120, mod="onizleme")
        self.assertIn("BAS_", on)
        self.assertIn("_ORTA_", on)
        self.assertIn("_SON", on)
        kn = ag.metin_kes(metin, 120, mod="kanit")
        self.assertEqual(kn, metin)

    def test_retry_after_iki_tur_ve_engel_yok_yedek(self):
        import ag
        zaman = [1000.0]
        cagri = [0]

        def sahte_opener(req, timeout):
            cagri[0] += 1
            if cagri[0] == 1:
                hdr = Message()
                hdr["Retry-After"] = "30"
                raise HTTPError(req.full_url, 429, "Too Many Requests", hdr, io.BytesIO(b"limit"))
            return _SahteYanit("ok")

        istemci = ag.AgIstemci(opener=sahte_opener, saat=lambda: zaman[0], uyku=lambda s: None, cozumleyici=lambda h, p: ["93.184.216.34"])
        with self.assertRaises(ag.AgHatasi) as ctx:
            istemci.al("https://limit.example/a")
        self.assertEqual(ctx.exception.kod, ag.RATE_LIMITED)
        self.assertEqual(ctx.exception.bekle_sn, 30)
        # Bekleme suresi dolmadan yeni cagri yapilmamali
        with self.assertRaises(ag.AgHatasi) as ctx2:
            istemci.al("https://limit.example/b")
        self.assertEqual(ctx2.exception.kod, ag.RATE_LIMITED)
        self.assertEqual(cagri[0], 1)
        # HTTP-date Retry-After ayristirma
        self.assertGreater(ag.retry_after_saniye("Mon, 28 Dec 2026 16:00:00 GMT", simdi=1798473500.0), 0)
        # Gecici 503 hatasinda en cok 1 tekrar deneme (toplam 2)
        s503 = [0]

        def op503(req, timeout):
            s503[0] += 1
            raise HTTPError(req.full_url, 503, "Unavailable", Message(), io.BytesIO(b"down"))

        istemci2 = ag.AgIstemci(opener=op503, uyku=lambda s: None, cozumleyici=lambda h, p: ["93.184.216.34"])
        with self.assertRaises(ag.AgHatasi):
            istemci2.al("https://down.example/a")
        self.assertEqual(s503[0], 2)

    def test_yonlendirme_ozel_ag_ve_kapali_adaptor(self):
        import ag

        def sahte_redir(req, timeout):
            return _SahteYanit("", status=302, headers={"Location": "http://127.0.0.1/secret"})

        istemci = ag.AgIstemci(opener=sahte_redir, cozumleyici=lambda h, p: ["93.184.216.34"])
        with self.assertRaises(ag.AgHatasi) as ctx:
            istemci.al("https://example.org/start")
        self.assertEqual(ctx.exception.kod, ag.UNSAFE_URL)

        kapali = ag.AgIstemci(guvenli_cikis_hazir=False)
        with self.assertRaises(ag.AgHatasi) as ctx2:
            kapali.al("https://example.org/start")
        self.assertEqual(ctx2.exception.kod, ag.UNSAFE_URL)


if __name__ == "__main__":
    unittest.main()
