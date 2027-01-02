"""Hatti ag ve GitHub olmadan sinar: python3 -m unittest discover -s testler
Uzak depo gecici bir ciplak depodur; canli dallara hicbir sey yazilmaz."""
import contextlib, io, json, os, subprocess, sys, tempfile, unittest
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from unittest import mock

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GECICI = tempfile.TemporaryDirectory()
os.environ.update(BRIFING_CALISMA=os.path.join(GECICI.name, "calisma"), BRIFING_REPO="file://" + os.path.join(GECICI.name, "uzak.git"),
                  GIT_CONFIG_GLOBAL="/dev/null", GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid")
sys.path.insert(0, os.path.join(KOK, "araclar"))
import brifing as B, denetim as N, topla as T, uret as S
N.time = mock.Mock(); T.time = mock.Mock(wraps=T.time, sleep=lambda n: None)        # yeniden denemeler testte beklemesin

GUN = "2026-12-28"; KISA = 'class="sayfa" data-kisa'
class Gun(datetime):        # testler yazildigi gunden sonra da gecsin
    @classmethod
    def now(c, tz=None): return datetime.fromisoformat(f"{GUN}T19:00").replace(tzinfo=tz)
N.datetime = Gun
def saat(s): return lambda: datetime.fromisoformat(f"{GUN}T{s}").replace(tzinfo=T.B)
def sessiz(f, *a, **k):
    c = io.StringIO()
    with contextlib.redirect_stdout(c): r = f(*a, **k)
    return r, c.getvalue()


def haber(i, bolum="kriz", **ek):
    u = [f"https://a{i}.example/haber", f"https://b{i}.example/haber"]
    return dict(id=f"h{i}", bolum=bolum, yer="dunya", tr=[f"Kurul bugün {100 + i} yeni istasyon için ortak karar aldı.", "Bu karar ile bölgedeki hat uzuyor ve yolcular daha kısa sürede şehre ulaşıyor; çalışmalar bu yıl başlıyor, ilk bölüm için tarih daha sonra duyurulacak."],
                de=[f"Der Rat hat heute {100 + i} neue Stationen beschlossen.", "Die Strecke wird länger und die Fahrt in die Stadt ist kürzer; der Bau beginnt noch in diesem Jahr."],
                en=[f"The council approved {100 + i} new stations today.", "The line is longer and the trip to the city is shorter; work starts this year."], kaynak=[["Bir", u[0]], ["Iki", u[1]]], **ek)


def sayi(n=12):
    L = [haber(i, "kriz" if i < 4 else "dunya") for i in range(n)]
    K = "".join(f"{h['id']}\t{u}\tcouncil approved {100 + i} new stations\n" for i, h in enumerate(L) for _, u in h["kaynak"])
    return dict(tarih=GUN, ozet=[dict(haber=f"h{i}", etiket=["Konu", "Thema", "Topic"], metin=["Kısa metin", "Kurzer Text", "Short text"]) for i in (1, 2)], haberler=L), K


def sayfa(u, *a, **k):      # kaynak sitelerin yerine gecer
    if "example/haber" not in u: raise OSError("ag kapali")
    i = int(u.split("//")[1].split(".")[0][1:]); return f"<title>New stations council line</title><p>The council approved {100 + i} new stations for the city line.</p>"


class Komutlar(unittest.TestCase):
    """oku, kanit, taze: ajanin GitHub'i beklemeden kullandigi komutlar"""
    def setUp(s):
        s.g = tempfile.TemporaryDirectory(); s.dizin = os.getcwd(); os.chdir(s.g.name); y = mock.patch.object(T, "get", sayfa); y.start(); s.addCleanup(y.stop)
    def tearDown(s): os.chdir(s.dizin); s.g.cleanup()

    def test_kanit_kayitli_sayfada_hatayi_gosterir(s):
        I, K = sayi(4); K = K.replace("approved 102 new", "approved 999 new"); I["haberler"][3]["tr"][0] = "Kurul bugün 777 yeni istasyon için ortak karar aldı."
        with open("icerik.json", "w", encoding="utf8") as f: json.dump(I, f)
        with open("kanit.tsv", "w", encoding="utf8") as f: f.write(K)
        _, c = sessiz(T.oku, [u for h in I["haberler"] for _, u in h["kaynak"]]); s.assertIn("council approved 100 new stations", c)
        n, c = sessiz(B.kanit); s.assertEqual(n, 3, c); s.assertIn("YOK h2", c); s.assertIn("SAYI h3: 777", c)

    def test_kanit_acilmayan_siteyi_soyler(s):
        I, _ = sayi(1); I["haberler"][0]["kaynak"] = [["Ekonomim", "https://www.ekonomim.com/x"]]
        with open("icerik.json", "w", encoding="utf8") as f: json.dump(I, f)
        open("kanit.tsv", "w").close(); _, c = sessiz(B.kanit); s.assertIn("KAYNAK h0", c)

    def test_taze_yalniz_yeni_basliklari_verir(s):
        n = T.NOW; akis = lambda l: dict(err="", o=[(n - T.H(hours=5), "TR", "A", "a", "H", "Eski haber basligi", "https://a/1", ""), (n - T.H(hours=1), "TR", l.split()[3], l.split()[3], "H", "Yeni deprem haberi Van", "https://a/2", "")])
        with mock.patch.object(T, "feed", akis): _, c = sessiz(T.taze, 2)
        s.assertIn("Yeni deprem haberi Van", c); s.assertNotIn("Eski haber", c)
        with mock.patch.object(T, "feed", lambda l: dict(err="ERISILEMEDI", o=[])): _, c = sessiz(T.taze, 2)
        s.assertIn("arama araciyla", c)

    def test_servis_basliklari_elenir_haber_kalir(s):
        for b in ("Fall 2 filminin konusu ne?", "Süper Loto sonuçları açıklandı", "Günlük burç yorumları"): s.assertTrue(T.SERVIS.search(b), b)
        for b in ("Van'da deprem: son dakika", "Milli Piyango özelleştirme ihalesi iptal edildi", "Film festivali ödülleri verildi"): s.assertFalse(T.SERVIS.search(b), b)


class Hat(unittest.TestCase):
    """basla -> denetle -> yayinla -> saatinde, gercek git ile"""
    def setUp(s):
        g = GECICI.name; subprocess.run(f"rm -rf {g}/uzak.git {g}/calisma {g}/ilk", shell=True, check=True)
        subprocess.run(f"""set -e; git init -q --bare -b main {g}/uzak.git; git init -q -b main {g}/ilk; cd {g}/ilk; echo x > oku; git add -A; git commit -qm ilk
            git push -q {g}/uzak.git HEAD:main HEAD:gh-pages; git checkout -q --orphan veri; echo '{{"alindi":"{GUN}T18:59","satir":{{"EURUSD":{{"tarih":"{GUN}","saat":"28.12 18:59","deger":1.07,"birim":"USD","gun":0.1,"hafta":0.2,"ay":0.3,"seri":[1,2,3,4,5]}}}}}}' > piyasa.json; echo {GUN}T17:59:00+00:00 > zaman.txt; echo ok > topla_out.txt; git add -A; git commit -qm veri; git push -q {g}/uzak.git veri""", shell=True, check=True)
        s.dizin = os.getcwd(); os.makedirs(B.CAL); os.chdir(B.CAL)
        s.yama = [mock.patch.object(T, "ag", lambda: False), mock.patch.object(T, "get", sayfa), mock.patch.object(B, "_bekci_ac", lambda: None), mock.patch.object(B, "_veri_bekle", lambda: None), mock.patch.object(B, "simdi", saat("19:00"))]
        for y in s.yama: y.start()
        y = mock.patch.object(N, "ASGARI", {}); y.start(); s.addCleanup(y.stop)

    def tearDown(s):
        for y in reversed(s.yama): y.stop()
        os.chdir(s.dizin)

    def yaz(s, I, K):
        with open("icerik.json", "w", encoding="utf8") as f: json.dump(I, f)
        with open("kanit.tsv", "w", encoding="utf8") as f: f.write(K)

    def uzak(s, *a): return subprocess.run(["git", "-C", os.path.join(GECICI.name, "uzak.git"), *a], capture_output=True, text=True).stdout

    def test_dogrulama_isi_ayni_icerikte_de_tetiklenir(s):
        sessiz(B.basla, "A"); I, K = sayi(); s.yaz(I, K); d = N.oku("durum.json"); B.yaz_durum(d["hesap"], "yazim")
        B.gonder("Taslak: kendiliginden [skip ci]"); sessiz(B.kaydet, "denetim")      # bekci ayni icerigi az once yazdi
        dosya = s.uzak("show", "--name-only", "--format=", "taslak").split(); s.assertIn("taslak/kanit.tsv", dosya)
        with open("uzak.tsv", "w", encoding="utf8") as f: f.write(s.uzak("show", "taslak:taslak/kanit.tsv"))
        s.assertEqual(N.imza(I, N.kanitlar("uzak.tsv")), N.imza(I, N.kanitlar()))       # isaret satiri kanit sayilmaz

    def sirala(s):
        sessiz(B.basla, "A"); I, K = sayi(); s.yaz(I, K)
        with mock.patch.object(B, "_sonuc", lambda I, K: N.dogrula(I, K)): _, c = sessiz(B.yayinla)
        s.assertIn("HAZIR", c); s.assertIn("0 hata", c)

    def yayin(s):
        with mock.patch.object(B, "simdi", saat("19:59:20")), mock.patch.object(B.time, "sleep", lambda n: None): return sessiz(B.saatinde)[1]

    def test_tam_sayi(s):
        s.sirala(); s.assertIn("tam sayi", s.yayin())
        s.assertIn(f"archive/Briefing-{GUN}-2000.html", s.uzak("ls-tree", "-r", "--name-only", "gh-pages")); s.assertIn(f'name="sayi" content="{GUN}T20:00"', s.uzak("show", "gh-pages:index.html"))
        with s.assertRaises(SystemExit) as x: sessiz(B.basla, "B")
        s.assertEqual(x.exception.code, 10)

    def test_duzeltme_yarida_kalirsa_siradaki_tam_sayi_cikar(s):
        s.sirala(); sessiz(B.kaydet, "denetim"); c = s.yayin(); s.assertIn("tam sayi", c); s.assertNotIn("(ara)", s.uzak("log", "-1", "--format=%s", "gh-pages"))

    def test_ek_sayi_siradaki_sayiyi_yakmaz(s):
        with mock.patch.object(B, "simdi", saat("17:45")): _, c = sessiz(B.basla, "A", "ek")
        s.assertIn("EK SAYI: en gec 18:45", c); s.assertEqual(json.loads(s.uzak("show", "taslak:taslak/durum.json"))["dilim"], f"{GUN}-ek1745")
        I, K = sayi(); s.yaz(I, K)
        with mock.patch.object(B, "simdi", saat("18:30")), mock.patch.object(B, "_sonuc", lambda I, K: N.dogrula(I, K)): _, c = sessiz(B.yayinla)
        s.assertIn("YAYINLANDI", c); s.assertIn(f'content="{GUN}T18:30"', s.uzak("show", "gh-pages:index.html")); s.assertEqual(s.uzak("log", "-1", "--format=%s", "gh-pages").strip(), f"Ek sayi: {GUN}-ek1745 18:30")
        with open("notlar.md", "w", encoding="utf8") as f: f.write("Deneme notu")
        with mock.patch.object(B, "simdi", saat("18:31")): sessiz(B.rapor); _, c = sessiz(B.rapor)
        r = s.uzak("show", f"raporlar:{GUN}-ek1745/rapor.md"); s.assertIn("Deneme notu", r); s.assertIn("0 hata", r); s.assertIn("Ek sayi", r)
        s.assertNotIn("oku", s.uzak("ls-tree", "--name-only", "raporlar").split())
        s.sirala(); s.assertFalse(os.path.exists("ek.txt")); s.assertIn("tam sayi", s.yayin()); s.assertIn(f'content="{GUN}T20:00"', s.uzak("show", "gh-pages:index.html"))       # olagan 20:00

    def test_ek_sayi_olagan_taslagi_ezmez(s):
        s.sirala(); once = s.uzak("rev-parse", "taslak")
        with mock.patch.object(B, "simdi", saat("18:00")), s.assertRaises(SystemExit) as x: sessiz(B.basla, "A", "ek")
        s.assertEqual(x.exception.code, 11); s.assertEqual(once, s.uzak("rev-parse", "taslak"))
        os.remove("ek.txt")
        with s.assertRaises(SystemExit) as x: sessiz(B.basla, "A", "ek")       # 19:00: vakit yok
        s.assertEqual(x.exception.code, 12)

    def test_yarim_taslaktan_kisa_sayi(s):
        sessiz(B.basla, "A"); I, K = sayi(); I["haberler"][5]["tr"][0] = "Kurul bugün 987 yeni istasyon için ortak karar aldı."      # sayfada olmayan sayi
        I["haberler"][6]["tr"][0] = "Kurul bugün 654 yeni istasyon için ortak karar aldı."; I["haberler"][6]["hesap"] = ["654"]; s.yaz(I, K); sessiz(B.kaydet, "yazim")
        c = s.yayin(); s.assertIn("11/12 madde dogrulandi", c); h = s.uzak("show", "gh-pages:index.html"); s.assertIn(KISA, h); s.assertNotIn("987", h); s.assertIn("654", h)
        s.assertNotIn("archive/", s.uzak("ls-tree", "-r", "--name-only", "gh-pages"))

    def test_onceki_sayi_konulari_devralana_gecer(s):
        s.sirala(); s.yayin()
        ertesi = lambda t: mock.patch.object(B, "simdi", lambda: datetime.fromisoformat(f"2026-12-29T{t}").replace(tzinfo=T.B))
        with ertesi("07:00"): sessiz(B.basla, "A"); _, c = sessiz(B.iskelet, "degisen")
        s.assertIn("h0: Kurul", c); os.remove("onceki.json")
        with ertesi("07:30"): sessiz(B.basla, "B"); _, c = sessiz(B.iskelet, "degisen")
        s.assertIn("h0: Kurul", c)

    def test_eksik_bolumle_is_bitmez_oteki_hesap_tamamlar(s):
        sessiz(B.basla, "A"); I, K = sayi(); s.yaz(I, K); c = io.StringIO()
        with mock.patch.object(N, "ASGARI", dict(aachen=1)), mock.patch.object(B, "_sonuc", lambda I, K: N.dogrula(I, K)):
            with open("adaylar.tsv", "w", encoding="utf8") as f: f.write("7\tNRW\tAachener-Zeitung\tAZ\tH\t28.12 10:00\tNeue Buslinie in Aachen\thttps://www.aachener-zeitung.de/lokales/region-aachen/x/1.html\t\n")
            with contextlib.redirect_stdout(c), s.assertRaises(SystemExit) as x: B.yayinla()
            s.assertEqual(x.exception.code, 4); s.assertIn("EKSIK: is bitmedi", c.getvalue()); s.assertIn("Neue Buslinie", c.getvalue()); s.assertNotIn("HAZIR: sayi", c.getvalue())
            d = json.loads(s.uzak("show", "taslak:taslak/durum.json")); s.assertEqual((d["asama"], d["eksik"]), ("hazir", ["aachen"]))
            with s.assertRaises(SystemExit) as x: sessiz(B.basla, "B")       # A az once birakti: henuz devralinmaz
            s.assertEqual(x.exception.code, 10)
            with mock.patch.object(B, "simdi", saat("19:25")):
                _, c = sessiz(B.basla, "B"); s.assertIn("DEVAM", c); s.assertIn("aachen", c); I["bos"] = dict(aachen="Bugün bölgede kayda değer karar yok"); s.yaz(I, K); _, c = sessiz(B.yayinla); s.assertIn("HAZIR", c)
        s.assertIn("tam sayi", s.yayin())

    def test_eksigi_devralan_yarida_kalirsa_yedek_cikar(s):
        sessiz(B.basla, "A"); I, K = sayi(); s.yaz(I, K)
        with mock.patch.object(N, "ASGARI", dict(aachen=1)), mock.patch.object(B, "_sonuc", lambda I, K: N.dogrula(I, K)), s.assertRaises(SystemExit): sessiz(B.yayinla)
        with mock.patch.object(B, "simdi", saat("19:25")): sessiz(B.basla, "B")
        s.assertEqual(json.loads(s.uzak("show", "taslak:taslak/durum.json"))["asama"], "yazim"); s.assertIn("tam sayi", s.yayin()); s.assertNotIn("(ara)", s.uzak("log", "-1", "--format=%s", "gh-pages"))

    def birak(s, n=72, cikar=0):
        """A 72 madde yazip 'hazir' demeden durdu"""
        sessiz(B.basla, "A"); I, K = sayi(n); Y = ("almanya", "turkiye", "dunya")
        for i, h in enumerate(I["haberler"]): h.update(dict(bolum="ai") if i % 6 == 4 else dict(bolum="teknoloji") if i % 6 == 5 else dict(bolum=Y[i % 3], yer=Y[i % 3]) if i >= 4 else {})
        for h in I["haberler"][10:10 + cikar]: h["tr"][0] = "Kurul bugün 987 yeni istasyon için ortak karar aldı."
        s.yaz(I, K); sessiz(B.kaydet, "yazim"); return I, K

    def test_ajan_birakti_ama_sayi_dolu_tam_cikar(s):
        # 1 Ocak 2027 sabahi: 109 madde hazirdi, ajan son adimdan once durdu, sayfaya kisa sayi cikti
        s.birak(cikar=5); c = s.yayin(); s.assertIn("dogrulanmis 67 maddeyle tam sayi", c); h = s.uzak("show", "gh-pages:index.html"); s.assertNotIn(KISA, h); s.assertNotIn("987", h)
        s.assertIn(f"archive/Briefing-{GUN}-2000.html", s.uzak("ls-tree", "-r", "--name-only", "gh-pages")); s.assertNotIn("(ara)", s.uzak("log", "-1", "--format=%s", "gh-pages"))

    def test_ajan_calisirken_dolu_taslak_kisa_cikar(s):
        s.birak(); d = json.loads(s.uzak("show", "taslak:taslak/durum.json"))
        with mock.patch.object(B, "_yas", lambda d: 5): c = s.yayin()
        s.assertIn("::warning::", c); s.assertIn(KISA, s.uzak("show", "gh-pages:index.html")); s.assertEqual(d["asama"], "yazim")

    def test_dolu_olcusu(s):
        I, _ = s.birak(); s.assertTrue(B._dolu(I)); s.assertFalse(B._dolu(dict(I, haberler=I["haberler"][:B.DOLU_EN_AZ - 1]))); s.assertFalse(B._dolu(dict(I, ozet=I["ozet"][:1])))
        s.assertFalse(B._dolu(dict(I, haberler=[h for h in I["haberler"] if h["bolum"] != "ai"] * 2)))

    def test_yayin_cikmazsa_is_kirmizi_olur(s):
        sessiz(B.basla, "A"); c = io.StringIO()
        with mock.patch.object(B, "simdi", saat("19:59:20")), mock.patch.object(B.time, "sleep", lambda n: None), contextlib.redirect_stdout(c), s.assertRaises(SystemExit) as x: B.saatinde()
        s.assertEqual(x.exception.code, 1); s.assertIn("::error::", c.getvalue())

    def test_bicim_kusuru_yayini_durdurmaz(s):
        sessiz(B.basla, "A"); I, K = sayi(); I["haberler"][5]["rozet"] = "iklim"; I["haberler"][6]["kaynak"][0][0] = "Bir / Iki"; s.yaz(I, K)
        with mock.patch.object(B, "_sonuc", lambda I, K: N.dogrula(I, K)): _, c = sessiz(B.yayinla)
        s.assertIn("HAZIR", c); s.assertIn("tam sayi", s.yayin())

    def test_onceki_sayida_anlatilan_olay_isaretlenir(s):
        s.sirala(); s.yayin(); O = [dict(baslik="Council approved new stations for the city line", basliklar=["Council approved new stations for the city line"] * 2, url=["https://a3.example/haber"], yayin=4, masa="DUNYA"), dict(baslik="Vulkan Etna bricht erneut aus", basliklar=["Vulkan Etna bricht erneut aus"], url=["https://z.example/1"], yayin=4, masa="DUNYA")]
        with mock.patch.object(B, "simdi", lambda: datetime.fromisoformat("2026-12-29T07:00").replace(tzinfo=T.B)): sessiz(B.basla, "A")
        s.assertEqual(len(N.onceki_tum()), 12); s.assertTrue(N.oku("onceki.json")["zaman"])
        with open("olaylar.json", "w", encoding="utf8") as f: json.dump(O, f)
        with open("olaylar.txt", "w", encoding="utf8") as f: f.write("".join(f"[4 yayin] 28.12 10:00 {o['baslik']}\n    A:1\n" for o in O))
        with open("adaylar.tsv", "w", encoding="utf8") as f: f.write("".join(f"{i}\tDUNYA\tA\tA\tH\t28.12 10:00\t{o['baslik']}\t{o['url'][0]}\t\n" for i, o in enumerate(O)))
        B._isaretle(); B._isaretle(); t = open("olaylar.txt", encoding="utf8").read(); s.assertEqual(t.count("<< onceki sayida"), 1); s.assertIn("city line  << onceki", t)
        with open("adaylar.tsv", encoding="utf8") as f: a = f.read()
        with open("adaylar.tsv", "w", encoding="utf8") as f: f.write(a.replace("28.12 10:00", "29.12 06:00"))       # haberleri o sayidan sonra cikti: yeni gelisme
        s.assertEqual([N.onceki_olay()(o) for o in O], [False, False])

    def test_ikinci_hesap_bekler(s):
        sessiz(B.basla, "A")
        with s.assertRaises(SystemExit) as x: sessiz(B.basla, "B")
        s.assertEqual(x.exception.code, 11)


class Denetim(unittest.TestCase):
    def denet(s, *L):
        with mock.patch.object(N, "datetime", mock.Mock(wraps=datetime, now=lambda z=None: datetime.fromisoformat(GUN + "T19:00").replace(tzinfo=z))):
            return "\n".join(N.denetle(dict(tarih=GUN, ozet=[], haberler=list(L)), {}, defaultdict(list), [])[0])

    def test_imza_dogrulamadan_etkilenmez(s):
        I, _ = sayi(3); I["hn"] = [dict(id="1", url="https://a1.example/haber", tr="x", de="x", en="x")]; K = defaultdict(list, {"h0": [("https://a0.example/haber", "council approved")]}); ilk = N.imza(I, K)
        with mock.patch.object(T, "get", sayfa): N.dogrula(I, K)
        s.assertGreater(len(K), 1); s.assertEqual(ilk, N.imza(I, K))

    def test_urun_geri_cagirmasi_girmez(s):
        g = lambda t: S.geri_cagirma(dict(tr=[t], de=[""]))
        s.assertTrue(g("Seko marka ringa filetosunu aldıysan tüketme ve mağazaya iade et.")); s.assertTrue(S.geri_cagirma(dict(tr=["Balığı tüketme"], de=["Rückruf wegen Listerien"])))
        s.assertFalse(g("Nissan, ABD'de 197 bin aracını geri çağırıyor.")); s.assertFalse(g("Ankara, Paris büyükelçisini geri çağırdı.")); s.assertFalse(g("iPhone kullanıyorsan iOS 27.3.1 sürümüne güncelle."))
        I, _ = sayi(); h = I["haberler"][0]; h["tr"] = ["Bu peyniri aldıysan tüketme, üretici ürünü geri çağırdı."]; s.assertIn("geri cagirmasi sayiya girmez", s.denet(h))

    def test_gerekce_bahane_olamaz(s):
        s.assertFalse(N.gecerli("Kaynak sayfası bu oturumda açılamadı.")); s.assertFalse(N.gecerli("sozcu.com.tr alan adı 5 haber sınırına ulaştığı için dışarıda")); s.assertFalse(N.gecerli("yok"))
        s.assertTrue(N.gecerli("spiegel.de ve zeit.de açılamadı, başka yayın yok")); s.assertTrue(N.gecerli("Rutin tenis maçı sonucu, etkisi yok"))
        I, _ = sayi(); o = dict(baslik="Bundestag soll Kanzler offen waehlen", basliklar=["Bundestag soll Kanzler offen waehlen"], url=["https://z.example/1"], yayin=6)
        with mock.patch.object(N, "ASGARI", {}), mock.patch.object(N, "KISA_AZ", 0):
            s.assertEqual([k for k, *_ in N.eksikler(I, [o])], ["olay"]); I["disarida"] = [dict(olay=o["baslik"], neden="Kaynak sayfası bu oturumda açılamadı.")]; s.assertEqual(len(N.eksikler(I, [o])), 1)
            I["disarida"][0]["neden"] = "Yalnız öneri, oylama tarihi bile yok"; s.assertEqual(N.eksikler(I, [o]), [])

    def test_kisa_haber_siniri_aday_kadar(s):
        I, _ = sayi(); B1 = ["Vulkan Etna bricht erneut aus", "Regierung Spanien Feijoo beauftragt", "Schneesturm legt Flughafen Oslo lahm"]
        O = [dict(baslik=b, basliklar=[b], url=[f"https://z{i}.example/1"], yayin=3, masa="DUNYA") for i, b in enumerate(B1)]
        with mock.patch.object(N, "ASGARI", {}):
            E = {k: (a, L) for k, a, L in N.eksikler(I, O)}; s.assertIn("en az 3", E["kisa"][0]); s.assertEqual(len(E["kisa"][1]), 3); s.assertEqual(N.eksikler(I, []), [])

    def test_hic_acilmayan_haber_yayindan_cikar(s):
        I, _ = sayi(12); k = [h["id"] for h in I["haberler"]]; D = [[i, f"https://a{n}.example/haber", "VAR", "x"] for n, i in enumerate(k)]; D[5] = [k[5], "https://a5.example/haber", "ACILAMADI", "403"]
        s.assertEqual([h["id"] for h in N.acilmayan(I, D)], [k[5]]); s.assertEqual(N.acilmayan(I, []), [])
        s.assertEqual(N.acilmayan(I, [[i, u, "ACILAMADI", "x"] for i, u, *_ in D]), [])          # ag arizasinda haber silinmez
        eski = os.getcwd()
        with tempfile.TemporaryDirectory() as t, mock.patch.object(B, "goster", return_value=b""), mock.patch.object(B, "_dogru", return_value=D):
            os.chdir(t)
            try: s.assertEqual([h["id"] for h in B._dogrulanmayani_cikar(dict(I, ozet=[], sayilar=[]))["haberler"]], [i for i in k if i != k[5]]); s.assertEqual(len(B._dogrulanmayani_cikar(dict(I, ozet=[], sayilar=[dict(haber=k[5])]))["haberler"]), 12)
            finally: os.chdir(eski)

    def test_gecici_kapanan_site_dogrulamayi_silmez(s):
        O = [("h1", "u1", "ACILAMADI", "403"), ("h2", "u2", "ACILAMADI", "403"), ("h3", "u3", "VAR", "z")]
        s.assertEqual(N.birlestir(O, [["h1", "u1", "VAR", "a"], ["h1", "u1", "VAR", "b"], ["h2", "u2", "YOK", "c"]]), [O[1], O[2], ("h1", "u1", "VAR", "a"), ("h1", "u1", "VAR", "b")])

    def test_ayni_grup_tek_kaynak(s):
        for a, b, tek in (("https://www.tagesschau.de/a", "https://www1.wdr.de/b", 1), ("https://www.aa.com.tr/a", "https://aa.com.tr/b", 1), ("https://www.bbc.com/a", "https://feeds.bbci.co.uk/b", 1), ("https://www.spiegel.de/a", "https://taz.de/b", 0)):
            h = haber(0); h["kaynak"] = [["A", a], ["B", b]]; s.assertEqual("tek kaynakli" in s.denet(h), bool(tek), a)

    def test_eksik_alan_komutu_cokertmez(s):
        for bolum in ("takvim", "hafta", "ay"): s.assertIn("HATA h0: alan eksik", s.denet(haber(0, bolum)))

    def test_cizilemeyen_gorsel(s):
        U = ["a", "b", "c"]
        for g in (dict(tip="degisim", baslik=U, satir=[dict(ad=U, once=0, simdi=3)]), dict(tip="ilerleme", baslik=U, satir=[dict(ad=U, deger=1, hedef=0)])): s.assertIn("cizilemiyor", s.denet(haber(0, gorsel=g)))
        S.gorsel(dict(tip="cizgi", baslik=U, x=list("12345"), seri=[dict(ad=U, deger=[3] * 5)]), 1, S.Metin(), GUN)       # duz seri


class Nitelik(unittest.TestCase):
    """30 Aralik - 2 Ocak sayilarinin incelemesinden cikan kurallar"""
    def setUp(s):
        s.g = tempfile.TemporaryDirectory(); s.dizin = os.getcwd(); os.chdir(s.g.name); s.addCleanup(s.g.cleanup); s.addCleanup(os.chdir, s.dizin); y = mock.patch.object(N, "ASGARI", {}); y.start(); s.addCleanup(y.stop)
    def koy(s, ad, x):
        with open(ad, "w", encoding="utf8") as f: f.write(x) if isinstance(x, str) else json.dump(x, f)
    def aday(s, *L): s.koy("adaylar.tsv", "".join("\t".join((str(i), m, ad, ad, t, "28.12 10:00", b, u, "")) + "\n" for i, (m, ad, t, b, u) in enumerate(L)))
    def denet(s, I, D=()): return "\n".join(N.denetle(I, {}, defaultdict(list), list(D))[0])
    def eksik(s, I, O=(), D=None): return {k: (a, L) for k, a, L in N.eksikler(I, list(O), D)}

    def test_onar(s):
        h = [haber(0, rozet="iklim"), haber(1, rozet="Ekonomi"), haber(2, rozet="saçma"), haber(3)]; h[3]["kaynak"][0][0] = "Spiegel / dpa"; h[3]["kaynak"][1][0] = "AA + Reuters"; ad = h[0]["kaynak"][0][0]
        R = N.onar(dict(haberler=h)); s.assertEqual([x.get("rozet") for x in h], ["bilim", "ekonomi", None, None]); s.assertEqual([k[0] for k in h[3]["kaynak"]], ["Spiegel", "AA"]); s.assertEqual(h[0]["kaynak"][0][0], ad)
        s.assertEqual(len(R), 5); s.assertEqual(N.onar(dict(haberler=h)), []); s.assertEqual(N.onar(None), [])

    def test_rakam_bicimleri(s):
        s.assertEqual(N._rakam("1.290 kişi, 14,60 avro"), N._rakam("1,290 people, 14.6 euros")); s.assertEqual(N._rakam("2027'de saat 20:00, 3 kişi"), set())

    def test_ust_kutudaki_sayi_haberde_olmali(s):
        I, _ = sayi(); s.assertNotIn("ust kutudaki sayi", s.denet(I)); I["ozet"][0]["metin"] = ["101 istasyon", "101 Stationen", "101 stations"]; s.assertNotIn("ust kutudaki sayi", s.denet(I))
        I["ozet"][0]["metin"][1] = "35 Stationen"; r = s.denet(I); s.assertIn("HATA ozet h1: ust kutudaki sayi haberin kendisinde yok: 35", r)

    def test_ust_kutu_buyuk_haberi_tekrar_etmez(s):
        I, _ = sayi(40); s.assertNotIn("zaten sayfanin en ustunde", s.denet(I)); I["ozet"][0]["haber"] = "h0"; s.assertIn("zaten sayfanin en ustunde", s.denet(I))

    def test_kullanici_yorumu_forum_ister(s):
        hn = "https://news.ycombinator.com/item?id=1"; s.koy("ekran.json", dict(yorum=[dict(url=hn, kanal="HN", tur="hn")])); h = haber(0, "ai", rozet="yorum"); I = dict(tarih=GUN, ozet=[], haberler=[h])
        s.assertIn("forum tartismasina dayanmali", s.denet(I)); h["kaynak"].append(["Tartışma", hn]); s.assertNotIn("forum tartismasina", s.denet(I))
        h["kaynak"].pop(); s.koy("ekran.json", dict(yorum=[])); s.assertNotIn("forum tartismasina", s.denet(I))       # tartisma toplanamadiysa istenmez

    def test_aachen_ucretli_gerekcesi(s):
        I, _ = sayi(); I["bos"] = dict(aachen="Yazılar ücretli: aachener-zeitung.de ve ksta.de denendi, bölgede başka karar çıkmadı")
        with mock.patch.object(N, "ASGARI", dict(aachen=1)):
            s.aday(("NRW", "Aachener-Zeitung", "H", "Neue Buslinie in Aachen", "https://www.aachener-zeitung.de/lokales/1.html")); s.assertNotIn("aachen", s.eksik(I))
            s.aday(("NRW", "WDR", "H", "Neue Buslinie in Aachen startet", "https://www1.wdr.de/nrw/aachen-eifel/bus-100.html")); s.assertIn("1 aday var", s.eksik(I)["aachen"][0])
            I["bos"]["aachen"] = "Bugün bölgede kayda değer bir karar çıkmadı, yalnız iki trafik kazası var"; s.assertNotIn("aachen", s.eksik(I))

    def test_az_bilinen_site_yerine_buyuk_yayin(s):
        I, _ = sayi(); h = I["haberler"][3]; h["tr"] = ["Evergrande kurucusu Hui müebbet hapis cezası aldı.", "Mahkeme Hui hakkında kararını açıkladı."]; h["en"] = ["Evergrande founder Hui sentenced to life in prison for fraud.", "The court in Shenzhen ruled today."]; h["de"] = ["Evergrande-Gründer Hui zu lebenslanger Haft verurteilt.", "Das Gericht in Shenzhen entschied."]
        s.aday(("DUNYA", "BBC", "H", "Evergrande founder Hui sentenced to life in prison", "https://www.bbc.com/news/1"), ("DE", "LTO", "U", "Mietrecht: BGH entscheidet über Kündigung", "https://www.lto.de/1")); E = s.eksik(I)["zayif"][1]
        s.assertEqual([(x["id"], u) for x, u in E], [("h3", ["https://www.bbc.com/news/1"])]); h["kaynak"][0][1] = "https://www.reuters.com/x"; s.assertNotIn("zayif", s.eksik(I))

    def test_bilinen(s):
        for u in ("https://www.spiegel.de/a", "https://edition.cnn.com/a", "https://www.bundestag.de/a", "https://news.mit.edu/a", "https://www.saglik.gov.tr/a", "https://news.un.org/a"): s.assertTrue(N.bilinen(u), u)
        for u in ("https://nacionale.com/a", "https://haber-derleme.example/a", "https://cnn.com.haber.example/a"): s.assertFalse(N.bilinen(u), u)

    def test_tekrar_yeni_gelisme_ister(s):
        W = "deprem sel yangın grev seçim bütçe maden köprü baraj liman orman fabrika".split(); I, _ = sayi(12)
        for i, h in enumerate(I["haberler"]): h.update(bolum="dunya", tr=[f"{W[i].capitalize()} {W[i]}a {W[i]}lar{i}x {W[i]}cılık{i} konusunda {W[i]}ya{i}q heyeti toplandı.", f"Heyet {W[i]}de{i}w raporunu sundu."])
        s.koy("onceki.json", dict(tum=[dict(id="e" + h["id"], bolum=h["bolum"], tr=h["tr"], de=h["de"], en=h["en"], url=[f"https://eski.example/{h['id']}"]) for h in I["haberler"]]))
        s.assertEqual(len(N.tekrarlar(I)), 12); s.assertIn("12 madde", s.eksik(I)["tekrar"][0])
        for h in I["haberler"][:4]: h["tr"][1] += " Can kaybı 18'den 20'ye çıktı."; h["yeni"] = "can kaybı 20'ye çıktı"
        s.assertEqual(len(N.tekrarlar(I)), 8); s.assertNotIn("tekrar", s.eksik(I))
        I["haberler"][5]["yeni"] = "heyet raporunu sundu"; s.assertEqual(len(N.tekrarlar(I)), 8)        # dunku metinde de var: yeni degil
        I["haberler"][6]["bolum"] = "hafta"; s.assertEqual(len(N.tekrarlar(I)), 7); os.remove("onceki.json"); s.assertEqual(N.tekrarlar(I), [])

    def test_eski_kaynakli_haber(s):
        I, _ = sayi(); u = [k[1] for k in I["haberler"][5]["kaynak"]]; D = [["h5", u[0], "ESKI", "x"], ["h5", u[1], "ACILAMADI", "x"]]; s.assertEqual([h["id"] for h in N.eski_kaynakli(I, D)], ["h5"]); s.assertEqual(N.eski_kaynakli(I, D[:1]), [])
        s.assertEqual(N.eski_kaynakli(I, [["h5", x, "ACILAMADI", "x"] for x in u]), []); s.assertIn("eski", s.eksik(I, D=D)); I["haberler"][5]["bolum"] = "hafta"; s.assertEqual(N.eski_kaynakli(I, D), [])

    def test_ayni_olay_iki_maddede(s):
        I, _ = sayi(8); s.assertNotIn("UYARI ayni olay", s.denet(dict(I, haberler=I["haberler"][:1]))); a, b = haber(0, "dunya"), haber(1, "almanya")
        a["tr"] = ["Küba'nın Santiago kentinde yakıt deposu patladı, mahalleler tahliye edildi.", "Yangın sürüyor."]; b["tr"] = ["Santiago'daki yakıt deposu patladı; Küba mahalleleri tahliye edildi.", "Hükümet yardım istedi."]; s.assertIn("ayni olay iki maddede", s.denet(dict(I, haberler=[a, b])))

    def test_adayin_tarihi(s):
        r = datetime(2027, 1, 2, 8); s.assertEqual(N._an("31.12 23:10", r), datetime(2026, 12, 31, 23, 10)); s.assertEqual(N._an("02.01 06:48", r), datetime(2027, 1, 2, 6, 48)); s.assertIsNone(N._an("02.01", r))

    def test_vikipedi_yil_eki(s):
        s.assertEqual([T.yilda(y) for y in (2024, 2026, 2027, 2029, 2030, 2031, 2040)], ["2024'te", "2026'da", "2027'de", "2029'da", "2030'da", "2031'de", "2040'ta"])

    def test_akis_listesi_bozuk_degil(s):
        L = [l.split() for l in T.F.splitlines()]; s.assertTrue(all(len(l) == (7 if l[5][0] == "@" else 6) and l[-1].startswith("https://") and l[1].isdigit() and l[2] in "HDUKI" for l in L)); s.assertEqual(len(L), len({(l[0], l[4]) for l in L}))


class YeniBolumler(unittest.TestCase):
    def test_bolumler_sirayla_ve_uc_dilde(s):
        L = [haber(0), *[haber(i, b) for i, b in enumerate(("firsat", "kariyer", "aachen", "degisen"), 1)], *[haber(5 + i, "eylem", tarih=t, rozet="sontarih") for i, t in enumerate(("2026-12-31", "2026-12-28"))]]
        t = S.uret(dict(tarih=GUN, ozet=[dict(haber=f"h{i}", etiket=["a", "b", "c"], metin=["a", "b", "c"]) for i in (1, 2)], haberler=L), {}, "20:00")
        yer = [t.index(f'b-{b}"') for b in ("eylem", "degisen", "aachen", "kariyer", "dunya", "firsat")]; s.assertEqual(yer, sorted(yer))
        for x in ("Bugün yapman gerekenler", "Heute zu erledigen", "Öğrenci ve kariyer", "Deals and prices", "Son gün, Perşembe"): s.assertIn(x, t)
        s.assertLess(t.index("106 yeni"), t.index("105 yeni"))        # yakin tarih once
        s.assertNotIn("b-eylem", S.uret(dict(tarih=GUN, ozet=[], haberler=[haber(0)]), {}, "20:00"))       # bos bolum gorunmez

    def test_mydealz_akisi(s):
        def o(t, f, y, u, k="Kultur & Freizeit", g=28): return f'<item><category><![CDATA[{k}]]></category><pepper:merchant name="{y}" price="{f}"/><title><![CDATA[{t}]]></title><link>https://www.mydealz.de/deals/{u}?utm_source=rss</link><pubDate>{g} Dec 2026 17:00:00 +0100</pubDate></item>'
        A = {"hot": o("150° - Chips & Dip", "0,89€", "ALDI", "chips") + o("900° - Kopfhörer A & B", "49€", "Shop", "kopf", "Elektronik") + o("500° - BMW | 1.499€ ÜF", "299€", "BMW", "bmw") + o("200° - Preislos", "", "S", "preislos") + o("300° - Strom Tarif", "9€", "S", "strom") + o("60° - Lauwarmware", "2€", "S", "lau"),
             "gruppe/reisen-hot": o("Prag 2 Nächte", "198€", "Hotel", "prag", "Urlaub & Reisen", 23) + o("Alte Reise", "1€", "S", "alt", "Urlaub & Reisen", 20),
             "gruppe/telefon-internet-hot": o("20 GB 5G Tarif für 5,99€ mtl.", "143€", "O2", "sim", "Telefon- & Internet-Verträge") + o("iPhone 18 mit Vertrag", "1.333€", "V", "iph", "Telefon- & Internet-Verträge")}
        def al(u, *a):
            if u.split("/rss/")[1] not in A: raise OSError("404")
            return A[u.split("/rss/")[1]]
        dz = os.getcwd(); an = datetime.fromisoformat(GUN + "T18:00+00:00"); kim = lambda E: {x["url"].split("/")[-1] for x in E["firsat"]["liste"]}
        with tempfile.TemporaryDirectory() as g:
            os.chdir(g)
            try:
                with open("ekran.json", "w") as f: json.dump(dict(film=[1], firsat=dict(alindi="x", liste=[dict(ad="eski kayit", url="u", derece=5, tarih=GUN)])), f)
                with mock.patch.object(T, "get", al), mock.patch.object(T, "NOW", an): sessiz(T.mydealz)
                E = T.ekran_oku(); s.assertEqual(E["film"], [1]); s.assertEqual(kim(E), {"chips", "kopf", "lau", "prag", "sim"})
                with mock.patch.object(T, "get", lambda *a: "<html>"): sessiz(T.mydealz)
                s.assertEqual(T.ekran_oku(), E)
                del A["hot"]
                with mock.patch.object(T, "get", al), mock.patch.object(T, "NOW", an + timedelta(hours=25)): sessiz(T.mydealz)
                s.assertEqual(kim(T.ekran_oku()), {"prag", "sim"})        # akista kalan durur, kaybolan duser
            finally: os.chdir(dz)
        P = dict(firsat=dict(E["firsat"], alindi=GUN + "T18:00")); I = dict(tarih=GUN, ozet=[], haberler=[haber(0)]); t = S.uret(I, P, "20:00")
        y = [t.index(x) for x in ("Kopfhörer A &amp; B", "Prag 2", "20 GB 5G", "Chips &amp; Dip")]; s.assertEqual(y, sorted(y))
        s.assertIn('mydealz</a> <span class="isi isi2">900°</span>', t); s.assertIn('<span class="isi">150°</span>', t); s.assertNotIn("Lauwarmware", t); s.assertNotIn("143€", t); s.assertIn("mydealz-Community", t)
        s.assertNotIn("b-firsat", S.uret(I, dict(firsat=dict(E["firsat"], alindi="2026-12-20T18:00")), "20:00"))

    def test_kullanici_yorumlari(s):
        ak = lambda k, v, t: f'<feed><entry><yt:videoId>{v}</yt:videoId><title>{t}</title><author><name>{k}</name></author><published>2026-12-27T10:00:00+00:00</published><media:group><media:description>Fiyat artisi kullaniciyi yordu.\nBurs: https://reklam.example\nIkinci satir</media:description><media:statistics views="50"/></media:group></entry></feed>'
        S1 = {T.YT[0]: ak("Kanal A", "aaaaaaaaaaa", "Model cok pahali oldu"), T.YT[1]: ak("Kanal B", "bbbbbbbbbbb", "Is this model worth it")}
        def al(u, *a):
            if u[-24:] not in S1: raise OSError("404")
            return S1[u[-24:]]
        dz = os.getcwd()
        with tempfile.TemporaryDirectory() as g:
            os.chdir(g)
            try:
                with mock.patch.object(T, "get", al), mock.patch.object(T, "NOW", datetime.fromisoformat(GUN + "T18:00+00:00")): sessiz(T.youtube)
                V = T.ekran_oku()["yorum"]; s.assertEqual(V[0]["metin"], "Fiyat artisi kullaniciyi yordu. Ikinci satir")
                _, c = sessiz(B.iskelet, "yorum"); s.assertIn("Model cok pahali oldu", c); s.assertIn('"rozet": "yorum"', c)
                h = haber(0, "ai", rozet="yorum"); h["kaynak"] = [["Video 1", V[0]["url"]]]; K = {"h0": [(V[0]["url"], "Model cok pahali oldu"), (V[0]["url"], "olmayan ifade")]}
                with mock.patch.object(T, "get", al): O = N.dogrula(dict(haberler=[h]), K)
                s.assertEqual([x[2] for x in O if x[2] in ("VAR", "YOK", "ACILAMADI")], ["VAR", "YOK"])
                # GitHub'da ekran.json calisma klasorunde yoktur: liste 'veri' dalindan gelir
                os.remove("ekran.json"); json.dump(dict(haberler=[h]), open("icerik.json", "w")); open("kanit.tsv", "w").write(f"h0\t{V[0]['url']}\tModel cok pahali oldu\n")
                with mock.patch.object(T, "get", al), mock.patch.object(B, "depo", lambda: None), mock.patch.object(B, "goster", lambda d, f: json.dumps(dict(yorum=V)).encode()): sessiz(B.dogrula)
                s.assertEqual([x[2] for x in N.oku("dogrulama.json")["sonuc"] if x[2] in ("VAR", "YOK", "ACILAMADI")], ["VAR"])
            finally: os.chdir(dz)
        s.assertIn("Kullanıcı yorumları", S.uret(dict(tarih=GUN, ozet=[], haberler=[h]), {}, "20:00"))

    def test_adres_temizligi(s):
        s.assertEqual(T.temiz("https://e.com/haber?utm_source=rss&amp;id=777#x"), "https://e.com/haber?id=777"); s.assertEqual(T.temiz("https://e.com/s?id=42&fbclid=1&mc_cid=2"), "https://e.com/s?id=42")
        s.assertEqual(T.temiz("https://e.com/s?utm_source=a"), "https://e.com/s"); s.assertEqual(T.temiz("HTTPS://E.com:443/Yol/?msclkid=1&p=2"), "https://e.com/Yol/?p=2"); s.assertEqual(T.temiz("https://e.com/s?category=4&reference=5"), "https://e.com/s?category=4&reference=5")

    def test_degisen_ve_yorum_kurallari(s):
        dz = os.getcwd()
        with tempfile.TemporaryDirectory() as g:
            os.chdir(g)
            try:
                json.dump(dict(tarih=GUN, haberler=[dict(id="dunku", metin="m")]), open("onceki.json", "w")); json.dump(dict(yorum=[dict(url="https://a0.example/haber/0", kanal="K")]), open("ekran.json", "w"))
                d = Denetim().denet
                s.assertIn("'degisen' maddesinde", d(haber(0, "degisen"))); s.assertNotIn("'degisen' maddesinde", d(haber(0, "degisen", onceki="dunku")))
                s.assertIn("ortak gorus", d(haber(0, "ai", rozet="yorum")))
            finally: os.chdir(dz)

    def test_hn_yorumlari(s):
        dz = os.getcwd()
        with tempfile.TemporaryDirectory() as g:
            os.chdir(g)
            try:
                json.dump([dict(id="1", baslik="Claude Opus is out", yorum=50, puan=300, tarih="2026-12-28 10:00"), dict(id="2", baslik="Sourdough bread", yorum=90, puan=400, tarih="2026-12-28 10:00")], open("hn.json", "w"))
                with mock.patch.object(T, "get", lambda u, *a: json.dumps(dict(children=[dict(text="<p>" + "cok iyi " * 12), dict(text="kisa"), dict(text="pahali " * 14)]))): R = T.hn_yorum()
                s.assertEqual([(x["url"][-4:], x["metin"].count("|")) for x in R], [("id=1", 1)])
            finally: os.chdir(dz)

    def test_diller_arasi_olay_isareti(s):
        G = [["Serbien: Vucic siegt bei Präsidentenwahl", "Wahl in Serbien"], ["Serbia election: Vucic wins", "Serbia vote"], ["Sırbistan'da seçim: Vucic önde", "Sırbistan seçimi"], ["Van'da deprem"], ["Ege'de deprem"], ["Poland election results"]]
        s.assertEqual(T.esler(G), {0: [], 1: [0], 2: [0, 1], 3: [], 4: [], 5: []})

    def test_kurum_gonderisi_ve_hava_uyarisi(s):
        R = list(T.gonderi('<rss><item><description>Warnung: kritische Sicherheitslücke in Produkt X, bitte sofort aktualisieren https://a.b/c</description><pubDate>Mon, 28 Dec 2026 10:00:00 +0000</pubDate><link>https://e.com/1</link></item></rss>'))
        s.assertTrue(R[0][0] and R[0][1].startswith("Warnung") and "https" not in R[0][1] and R[0][2] == "https://e.com/1")
        w = lambda ad, l: dict(regionName=ad, level=l, event="GLATTEIS", start=1798500000000, end=None, description="d")
        s.assertEqual([x[1][:29] for x in T.dwd("warnWetter.loadWarnings(" + json.dumps(dict(warnings={"1": [w("Städteregion Aachen", 2), w("Städteregion Aachen", 1)], "2": [w("Kreis Berlin", 3)]})) + ");")], ["Städteregion Aachen: GLATTEIS"])

    def test_dil_sayisi_ve_etki(s):
        d = Denetim().denet; h = haber(0, "hayat"); h["tr"] = [h["tr"][0] + " 1.460 avro.", *h["tr"][1:]]; h["de"] = [h["de"][0] + " 1.640 Euro.", *h["de"][1:]]; h["en"] = [h["en"][0] + " 1,460 euros.", *h["en"][1:]]
        r = d(h); s.assertIn("de metnindeki sayi", r); s.assertNotIn("en metnindeki sayi", r); s.assertNotIn("tek yayina dayaniyor", r); s.assertIn("tek yayina dayaniyor", d({**h, "kaynak": h["kaynak"][:1]}))
        s.assertIn("etki satirindaki sayi", d({**h, "etki": ["Ayda 99 avro.", "99 Euro.", "99 euros."]})); s.assertIn("etki uc dilde", d({**h, "etki": ["Ayda."]}))

    def test_pdf_sayfasi(s):
        cev = mock.MagicMock(); cev.__enter__.return_value.read.return_value = b"%PDF-1.4 x"
        with mock.patch.object(T.U, "urlopen", return_value=cev), mock.patch.object(T.shutil, "which", return_value="x"), mock.patch.object(T.subprocess, "run", return_value=mock.Mock(stdout=("tarife " * 30).encode())) as c:
            s.assertIn("tarife", T.pdf_metni("https://e.com/a.pdf#page=11")[0]); s.assertEqual(c.call_args[0][0][2:6], ["-f", "11", "-l", "11"])
            cev.__enter__.return_value.read.return_value = b"<html>"; s.assertIsNone(T.pdf_metni("https://e.com/a.pdf")[0])

    def test_akis_ayiklama(s):
        z = T.NOW.isoformat(); a = "<feed>" + "".join(f'<entry><title>{t}</title><updated>{z}</updated><link href="https://e.com/{t}"/></entry>' for t in ("v1.2", "Nvim nightly", "0.181.0-alpha.3", "v2.0-rc1")) + "</feed>"
        with mock.patch.object(T, "get", lambda u, *x: a): s.assertEqual([r[5] for r in T.feed("TEK 168 K Zig Zig-Surum https://e.com/a")["o"]], ["Zig v1.2"])
        b = a.replace("v1.2", "v3-beta")
        with mock.patch.object(T, "get", lambda u, *x: b): r = T.feed("AI 168 K Codex Codex-Surum https://e.com/a"); s.assertEqual((r["err"], r["o"]), ("", []))
        with mock.patch.object(T, "get", lambda u, *x: 'warnWetter.loadWarnings({"warnings":{}});'): s.assertEqual(T.feed("NRW 24 K DWD DWD-Uyari @dwd https://e.com/a")["err"], "")

    def test_giris_duvari(s):
        for b, m in (("Just a moment... - Example", "Checking your browser"), ("Just a moment…", "x"), ("Haber", "Access Denied")): s.assertTrue(T.duvar(b, m), b)
        s.assertFalse(T.duvar("Anmeldung zur Konferenz", "Die Anmeldung ist offen.")); s.assertFalse(T.duvar("Haber", "please sign in to continue " + "metin " * 600))

    def test_kopan_baglanti_curl_ile_denenir(s):
        with mock.patch.object(T.U, "urlopen", side_effect=T.ssl.SSLEOFError(8, "EOF occurred")), mock.patch.object(T.shutil, "which", return_value="x"), mock.patch.object(T.subprocess, "run", return_value=mock.Mock(returncode=0, stdout="iyi ğ".encode())) as c:
            s.assertEqual(T.get("https://e.com/a"), "iyi ğ"); s.assertNotIn("-k", c.call_args[0][0])
        with mock.patch.object(T.U, "urlopen", side_effect=T.urllib.error.HTTPError("u", 403, "yasak", {}, None)), mock.patch.object(T.subprocess, "run") as c:
            s.assertRaises(T.urllib.error.HTTPError, T.get, "https://e.com/a"); c.assert_not_called()

    def test_kapali_youtube_kanalinin_eski_videolari_kalir(s):
        with tempfile.TemporaryDirectory() as g, mock.patch.object(T, "YT", ["UCa"]), mock.patch.object(T, "hn_yorum", lambda: []), mock.patch.object(T.time, "sleep", lambda n: None), mock.patch.object(T, "get", mock.Mock(side_effect=OSError("503"))):
            es = os.getcwd(); os.chdir(g)
            try:
                v = lambda gun, k: dict(kid=k, url=str(gun), izlenme=1, tarih=(T.NOW - timedelta(days=gun)).isoformat())
                with open("ekran.json", "w", encoding="utf8") as f: json.dump(dict(yorum=[v(1, "UCa"), v(9, "UCa"), v(2, "UCb")]), f)
                sessiz(T.youtube); s.assertEqual([x["url"] for x in T.ekran_oku()["yorum"]], ["1"])
            finally: os.chdir(es)

    def test_hafta_listesi_butun_gunlerden_en_yaygini_secer(s):
        G = [["2026-12-28", "4", f"Bugün olay numara {w} haberi", "u"] for w in "abc def ghi jkl".split()] + [["2026-12-24", "14", "Dutch court halts Meta glasses", "u"], ["2026-12-25", "9", "Dutch court orders Meta glasses stop", "u"], ["2026-12-10", "20", "Eski büyük gelişme", "u"]]
        R = T.gunluk_sec(G, "2026-12-21", "2026-12-28", 1, 60); s.assertEqual([(p[0], p[1]) for p in R], [("2026-12-24", "14"), ("2026-12-28", "4")])

    def test_hafta_sonu_damgasi_son_seansi_gosterir(s):
        g=lambda *t: int(datetime(*t, 20, tzinfo=timezone.utc).timestamp()); y = lambda son: json.dumps(dict(chart=dict(result=[dict(meta=dict(exchangeTimezoneName="America/New_York", regularMarketTime=son, regularMarketPrice=4671.02, currency=None),
            timestamp=[g(2026, 12, 30), g(2026, 12, 31), son], indicators=dict(quote=[dict(close=[4708.5, 4671.0, 4671.02])]))])))
        with mock.patch.object(T, "get", lambda u, *a: y(g(2027, 1, 2))): x = T.chart("^990100-USD-STRD"); s.assertEqual(str(max(x["c"])), "2026-12-31"); s.assertEqual(x["s"], "31.12 kapanis"); s.assertEqual(S.kapanis("MSCI_World", dict(tarih="2026-12-31", saat=x["s"]), "2027-01-02T19:55")[0], "31 Ara kapanışı"); s.assertEqual(x["c"][max(x["c"])], 4671.0)
        with mock.patch.object(T, "get", lambda u, *a: y(g(2027, 1, 4))): s.assertEqual(str(max(T.chart("x")["c"])), "2027-01-04")

    def test_atom(s):
        import xml.etree.ElementTree as ET
        with tempfile.TemporaryDirectory() as g:
            os.mkdir(g + "/archive")
            for t in ("2026-12-27-2000", "2026-12-28-0800"): open(f"{g}/archive/Briefing-{t}.html", "w").write('<section class="manset"><div><h2><a href="#x">A &amp; B oldu</a></h2></div></section>')
            B.atom(g); E = ET.parse(g + "/feed.xml").getroot().findall("{http://www.w3.org/2005/Atom}entry")
            s.assertEqual([e[1].text for e in E], ["28.12.2026 08:00: A & B oldu", "27.12.2026 20:00: A & B oldu"])

    def test_yeni_gorseller_ve_sayilar(s):
        O = {o["tip"]: o["gorsel"] for o in json.load(open(os.path.join(KOK, "sablon", "ornekler.json"), encoding="utf8"))}
        t = S.gorsel(O["tablo"], 1, S.Metin(), GUN); s.assertEqual(t.count('class="en"'), 3); s.assertIn("30%", t); s.assertIn('class="bos"', t)
        s.assertIn("30 gün", S.gorsel(O["once"], 1, S.Metin(), GUN)); s.assertNotIn("HATA h0: once", Denetim().denet(haber(0, gorsel=O["once"])))
        M = S.Metin(); x = lambda i, v: dict(haber=f"h{i}", deger=v, metin=["istasyon"] * 3); no = {f"h{i}": i + 1 for i in range(3)}
        s.assertEqual(S.gunun_sayilari(dict(sayilar=[x(i, 100 + i) for i in range(3)]), no, M).count("<li>"), 3); s.assertEqual(S.gunun_sayilari(dict(sayilar=[x(0, 100)]), no, M), "")
        L = [haber(i) for i in range(3)]; d = lambda *y: "\n".join(N.denetle(dict(tarih=GUN, ozet=[], haberler=L, sayilar=list(y)), {}, defaultdict(list), [])[0])
        s.assertNotIn("HATA sayilar", d(x(0, 100), x(1, 101), x(2, 102))); s.assertIn("haberin Turkce metninde yok", d(x(0, 777)))

    def test_eylem_tarihi_denetlenir(s):
        d = Denetim().denet; s.assertIn("alan eksik", d(haber(0, "eylem"))); s.assertIn("eylem tarihi", d(haber(0, "eylem", tarih="2026-12-27"))); s.assertNotIn("eylem tarihi", d(haber(0, "eylem", tarih="2026-12-31")))


class Suzgec(unittest.TestCase):
    def test_atla(s):
        for t in ("Inflation in Deutschland sinkt", "Prominent lawyer resigns", "US-Angriff auf Kuba im Liveblog", "Son dakika... AFAD duyurdu: Van'da deprem", "ABD'den Somali'ye para transferleri yasaklanacak"): s.assertIsNone(S.ATLA.search(t), t)
        for t in ("NFL: Chiefs win", "Dax startet fester", "Premier League: United", "Lotto am Samstag"): s.assertIsNotNone(S.ATLA.search(t), t)

    def test_alisveris(s):
        for t in ("Nvidia signs $20bn deal with Groq", "AI chip deal collapses", "EU and India seal trade deal"): s.assertIsNone(T.COP.search(t), t)
        for t in ("The best early Black Friday deals", "Deals: AirPods Pro", "Save $200 on a MacBook", "Today's Wordle hints"): s.assertIsNotNone(T.COP.search(t), t)

    def test_kismi_ag(s):
        def yarim(u, *a):
            if "tagesschau" in u or "bbci" in u: return "ok"
            raise OSError
        with mock.patch.object(T, "get", yarim): s.assertFalse(T.ag())
        with mock.patch.object(T, "get", lambda *a: "ok"): s.assertTrue(T.ag())

    def test_butun_gorsel_ornekleri(s):
        with open(os.path.join(KOK, "sablon", "ornekler.json"), encoding="utf8") as f:
            for o in json.load(f): s.assertIn("<figure", S.gorsel(o["gorsel"], 1, S.Metin(), GUN), o["tip"])


if __name__ == "__main__": unittest.main()
