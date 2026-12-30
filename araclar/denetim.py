"""Yayin oncesi denetim. Iki parca:
  dogrula  Kaynaklari acar; kanit ifadesi ve sayilar sayfada var mi bakar. Ag gerekir (GitHub Actions veya kendi bilgisayarin).
  denetle  Agsiz calisir: yapi, kaynak dengesi, kapsama, tazelik, gorsel kurallari + dogrulama sonuclari.
"""
import hashlib, json, os, re, time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from urllib.parse import unquote, urlsplit

import topla as T
import uret as S

LISTE = r"^/?$|/(newsticker|newsroom|nachrichten|news|haberler|blog|releases|barrierefrei|presseschauen-100\.html|nachrichten-100\.html|100100|trending|streaming-charts)/?$"
ORTAM = r"via shell|DNS engel|ortamdan (a|e)|kabuk ortam|not accessible|erişilemedi|açılamadı|nicht abrufbar|doğrulanamadı|could not be verified"
duz = lambda x: re.sub(r"\s+", " ", x.replace("\u00ad", "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("„", '"').lower())


def dil_bul(t):
    """Kaba dil tahmini: yalniz cok belirgin karisikligi yakalar"""
    w = re.findall(r"\w+", re.sub(r"['’]\w+", "", t).lower()); s = {"tr": "ve bir bu için ile da de olarak göre daha ya", "de": "der die das und mit von für den im ist zu auf ein eine", "en": "the and of to in for with is by from as are has"}
    p = {k: sum(x in v.split() for x in w) for k, v in s.items()}; k = max(p, key=p.get); return k if p[k] >= 2 and p[k] >= 2 * sorted(p.values())[-2] else "?"


def oku(ad, varsayilan=None):
    try: return json.load(open(ad, encoding="utf8"))
    except FileNotFoundError: return varsayilan


def kanitlar(ad="kanit.tsv"):
    """Satir: haber kimligi <TAB> adres <TAB> sayfadan birebir kisa ifade"""
    K = defaultdict(list)
    if os.path.exists(ad):
        for l in open(ad, encoding="utf8"):
            p = l.rstrip("\n").split("\t")
            if len(p) >= 3 and not l.startswith("#"): K[p[0]].append((p[1].strip(), p[2].strip()))
    return K


def ek_haber(I):
    """lab ve hn satirlari da haberdir: kaynagi acilir, sayilari sayfada aranir"""
    return [dict(id=f"{a}:{str(x.get('id') or x['url'].rstrip('/').rsplit('/', 1)[-1])[:40]}", bolum="radar", kaynak=[["", x["url"]]], hesap=x.get("hesap", []), **{d: [x[d]] for d in S.DILLER})
            for a in ("lab", "hn", "manset") for x in I.get(a, []) if isinstance(x, dict) and x.get("url") and S.aciklamali(x)]


RESMI = re.compile(r"(?:^|\.)(?:bund|bundesregierung|bundestag|bundesrat|bundesbank|bundesanzeiger|bafin|destatis|arbeitsagentur|deutsche-rentenversicherung|gkv-spitzenverband|rki|dwd|verbraucherzentrale(?:-nrw|\.nrw)?|vzbv|zoll|finanztip|test|bmas|bundesgesundheitsministerium|dbinfrago|aachen|staedteregion-aachen|aseag|avv|vrs|bahn|rwth-aachen|fh-aachen|studierendenwerk-aachen)\.(?:de|nrw)$|\.nrw$|\.gov\.tr$|\.bund\.de$|europa\.eu$|\.gov$")
def imza(I, K):
    """Taslagin parmak izi. Kaniti olmayan kimlikler sayilmaz: K bir defaultdict'tir, yalniz okumak bile bos anahtar ekler."""
    return hashlib.sha1(json.dumps([[h["id"], h["tr"], h["kaynak"], S.gorseller(h)] for h in I["haberler"] + ek_haber(I)] + sorted((k, v) for k, v in K.items() if v), ensure_ascii=False).encode()).hexdigest()[:16]


SAHIP_EK = {"bbc.com": "BBC", "bbc.co.uk": "BBC", "theguardian.com": "Guardian", "bloomberg.com": "Bloomberg", "sportschau.de": "ARD", "ndr.de": "ARD", "br.de": "ARD", "swr.de": "ARD", "mdr.de": "ARD", "hessenschau.de": "ARD",
            "rbb24.de": "ARD", "zeit.de": "Zeit", "sueddeutsche.de": "SZ", "ksta.de": "KSTA", "npr.org": "NPR", "nytimes.com": "NYT", "dw.com": "DW", "trtworld.com": "TRT", "euronews.com": "Euronews"}
GENEL = {"github.com", "huggingface.co", "news.google.com", "trends.google.com", "hnrss.org"}      # barindirici: her sayfanin sahibi baskadir
def _alan(u): return urlsplit(u).netloc.lower().split(":")[0].removeprefix("www.")
SAHIP = {_alan(p[-1]): p[3] for p in map(str.split, T.F.splitlines()) if _alan(p[-1]) not in GENEL} | SAHIP_EK
def sahip(u):
    """Adresin yayin grubu: www.aa.com.tr ile aa.com.tr, tagesschau ile WDR tek kaynaktir"""
    p = _alan(u).split(".")
    return next((SAHIP[a] for a in (".".join(p[i:]) for i in range(len(p) - 1)) if a in SAHIP), ".".join(p))


def sayilar(x):
    """Metindeki sayilar, ayraclar atilmis: 1.234,5 -> 12345"""
    return {re.sub(r"\D", "", m) for m in re.findall(r"\d+(?:[.,:]\d+)*", x)} - {""}


def turkce_sayi(x):
    """36 bin 521 lira 10 kurus -> 36521,10 ; 2 bin 270 -> 2270 ; 53 bin -> 53000"""
    x = re.sub(r"(?<!\d )\bbin (\d{3})\b", r"1\1", x)                                   # "bin 500" -> 1500
    x = re.sub(r"\b(\d+) milyar (\d)00 milyon", r"\1,\2 milyar", x)
    x = re.sub(r"\b(\d{1,3}) bin (\d{1,3})\b(?! bin)", lambda m: m[1] + m[2].zfill(3), x); x = re.sub(r"\b(\d{1,3}) bin\b", r"\g<1>000", x)
    return x + " " + " ".join(f"{a},{b.zfill(2)}" for a, b in re.findall(r"(\d+) lira (\d{1,2}) kuruş", x))


def gorsel_metin(g):
    if not g: return ""
    if g["tip"] == "cizgi":                      # uzun seride uc ve son degerler denetlenir
        return " ".join(str(f(v)) for x in g["seri"] for v in [[y for y in x["deger"] if y is not None]] for f in (max, min, lambda q: q[-1]))
    def yur(x):
        if isinstance(x, dict): return " ".join(yur(v) for k, v in x.items() if k not in ("tarih", "bitis", "renk", "hane", "tip", "kaynak", "vurgu", "enlem", "boylam", "derece", "kod", "grup", "secili", "bolge", "cogunluk"))
        if isinstance(x, (list, tuple)): return " ".join(map(yur, x))
        return re.sub(r"\.0$", "", str(x)) if isinstance(x, (int, float)) and not isinstance(x, bool) else str(x) if isinstance(x, str) else ""
    return yur(g)


# ------------------------------------------------------------ dogrula (ag gerekir)
# 24-28 Aralik 2026'daki 29 dogrulamada GitHub'a bir kez bile acilmayan siteler (en az 4 deneme). Tek kaynak olamazlar.
ACILMAZ = set("ekonomim.com dunya.com consilium.europa.eu medyascope.tv dezeen.com apnews.com gazeteoksijen.com arabnews.com timesofisrael.com nacionale.com cnbce.com itv.com michiganmedicine.org fh-aachen.de bmv.de vitrincar.com fromtheroad.ford.com".split())
def acilmaz(u): return _alan(u) in ACILMAZ


def agirlik(A):
    """Seyrek sozcuk cok, her yerde gecen az agirlik tasir. A: adaylar.tsv satirlari -> benzer(kume, satir)"""
    kk = [(p, T.kok(p[6])) for p in A]; df = Counter(w for _, k in kk for w in k); tav = max(12, len(kk) // 60)
    def benzer(k, ad=None):
        """ad verilirse (metindeki ozel adlar) seyrek bir ozel adin ortak olmasi yeter ve sarttir"""
        R = []
        for p, a in kk:
            o = {w for w in a & k if not w.isdigit()}; nadir = [w for w in o if df[w] <= tav]
            if (ad & set(nadir) and len(o) >= 2) if ad is not None else len(o) >= 2 and nadir: R.append((sum(1 / (1 + df[w] / 20) for w in o), p))
        return sorted(R, key=lambda x: -x[0])
    return benzer


def adaylar():
    if not os.path.exists("adaylar.tsv"): return []
    with open("adaylar.tsv", encoding="utf8") as f: return [p for p in (l.rstrip("\n").split("\t") for l in f) if len(p) >= 8]


# ------------------------------------------------------------ eksik bolum: 'yayinla' bunlar kapanmadan isi bitmis saymaz
KISA_AZ = 12          # kisa haber ve manset satiri; o gun o kadar aday yoksa sinir aday sayisina iner
ASGARI = dict(ai=6, teknoloji=8, almanya=6, turkiye=6, aachen=2, kariyer=2, degisen=3, hafta=6, ay=7)       # ulkeler kriz, hayat ve radar ile birlikte, okurun gordugu gibi sayilir
BAHANE = re.compile(r"açılamadı|açılmıyor|doğrulanamadı|bulunamadı|erişilemedi|erişilebilen|sınırı|vakit|zaman (?:yok|kalmadı|yetmedi)|kota", re.I)
def gecerli(neden):
    """Gerekce haberin kendisiyle ilgili olmali; 'acilamadi' ancak denenen en az iki site yazilirsa sayilir"""
    neden = str(neden or "")
    return len(neden.split()) >= 4 and (not BAHANE.search(neden) or len(set(re.findall(r"\b[\w-]+(?:\.[\w-]+)*\.[a-z]{2,4}\b", neden.lower()))) >= 2)


def acilmayan(I, D):
    """Kaynaklarinin hicbiri GitHub'da acilmamis, yani alintisi hic gorulmemis haberler. Sitelerin cogu birden kapaliysa ariza GitHub'dadir: bos doner."""
    ad = {x[1] for x in D or [] if x[1]}; kapali = {x[1] for x in D or [] if x[2] == "ACILAMADI"}
    if not kapali or len(kapali) > .3 * len(ad) and len(kapali) > 3: return []
    R = defaultdict(list)
    for x in D: R[x[0]].append(x[2])
    return [h for h in I["haberler"] if h["bolum"] not in ("ekran", "github") and R[h["id"]] and all(d == "ACILAMADI" for d in R[h["id"]] if d != "SAYI")]


def kisa_adaylar(I, olaylar):
    """En az uc yayinin yazdigi, sayida olmayan olaylar: masalara dengeli, en yaygin basta"""
    ok = kapsama(I["haberler"] + S.manset_haber(I, {}), " ".join(x["olay"] for x in I.get("disarida", []) if isinstance(x, dict) and x.get("olay"))); R = []; gor = []; say = Counter()
    for o in sorted(olaylar or [], key=lambda o: -o["yayin"]):
        k = T.kok(o["baslik"]); m = S.MASA.get(o.get("masa"), 0)
        if o["yayin"] < 3 or say[m] >= 9 or S.ATLA.search(o["baslik"]) or T.SPOR.search(o["baslik"]) or any(len(k & g) >= 3 for g in gor) or ok(o): continue
        say[m] += 1; gor.append(k); R.append(o)
    return R


def tek_kaynakli(I):
    """Para, hak, saglik ve siyaset haberi tek yayina dayaniyor ve toplanan veride ayni olayi yazan baska yayin var: [(haber, adresler)]"""
    R = []; bz = agirlik(adaylar())
    for h in I["haberler"]:
        if not (h["bolum"] == "hayat" or h["bolum"] in S.SIRA_ULKE and h.get("rozet") in ("hukuk", "siyaset", "odeme", "saglik", "iddia")): continue
        if len({sahip(u) for _, u in h["kaynak"]}) > 1 or any(RESMI.search(urlsplit(u).netloc) for _, u in h["kaynak"]): continue
        b = baska_kaynak(h, 3, bz)
        if b: R.append((h, b))
    return R


def eksikler(I, olaylar=None, D=None):
    """[(anahtar, aciklama, olaylar)]: bos veya zayif bolum ve gerekcesiz disarida birakilan buyuk olay. Icerik yoksa I['bos'] = {"aachen": "neden"} yeter. D: dogrulama satirlari."""
    L = I["haberler"]; bos = I.get("bos") if isinstance(I.get("bos"), dict) else {}; say = Counter(S.yeri(h) for h in L if h["bolum"] != "kisa"); R = []
    for b, az in ASGARI.items():
        if b == "degisen" and not oku("onceki.json", {}).get("haberler"): continue
        if say[b] < az and not gecerli(bos.get(b)): R.append((b, f"{say[b]} madde, en az {az}", []))
    dis = [x for x in I.get("disarida", []) if isinstance(x, dict) and x.get("olay")]; zayif = [x for x in dis if not gecerli(x.get("neden")) and BAHANE.search(str(x.get("neden")))]
    H = L + S.manset_haber(I, {}); ok = kapsama(H, " ".join(x["olay"] for x in dis if x not in zayif)); O = []
    for o in olaylar or []:
        if o["yayin"] >= (3 if any(x["olay"][:40] == o["baslik"][:40] for x in zayif) else 5) and not S.ATLA.search(o["baslik"]) and not T.SPOR.search(o["baslik"]) and not ok(o): O.append(o)
    kh = sum(h["bolum"] == "kisa" for h in L) + len(S.manset_haber(I, {})); ka = kisa_adaylar(I, olaylar); az = min(KISA_AZ, kh + len(ka))
    if kh < az and not gecerli(bos.get("kisa")): R.append(("kisa", f"{kh} kisa haber, en az {az}", ka))
    a = acilmayan(I, D)
    if a: R.append(("dogrulanmadi", f"{len(a)} haberin hicbir kaynagi acilmiyor; duzelmezse yayinda cikarilir", a))
    t = [x for x in tek_kaynakli(I) if x[0] not in a]
    if t and not gecerli(bos.get("kaynak")): R.append(("kaynak", f"{len(t)} para, hak, saglik veya siyaset haberi tek yayina dayaniyor", t))
    if O: R.append(("olay", f"{len(O)} buyuk olay ne sayida ne de gecerli gerekceyle 'disarida' alaninda", O))
    return R


def baska_kaynak(h, n=4, bz=None):
    """Aday listesinden ayni olayi yazan baska alanlardaki sayfalar. Ortak sozcukler tek bir dilde toplanmali: uc dile dagilan rastlanti ayni olay degildir."""
    dil = [T.kok(" ".join(h.get(d, []))) for d in S.DILLER]
    def ayni(p):
        a = T.kok(p[6]); o = max(({w for w in a & t if not w.isdigit()} for t in dil), key=len); return len(o) >= 3 and len(o) >= .3 * len(a) or len(o) >= 2 and len(o) >= .4 * len(a)
    k = T.kok(" ".join(sum((h.get(d, []) for d in S.DILLER), []))); var = {_alan(u) for _, u in h["kaynak"]}; R = {}; L = (bz or agirlik(adaylar()))(k)
    for puan, p in L:
        if puan >= max(1.6, .6 * L[0][0]) and "news.google." not in p[7] and _alan(p[7]) not in var and not acilmaz(p[7]) and ayni(p): R.setdefault(_alan(p[7]), p[7])
    return list(R.values())[:n]


def dogrula(I, K, yerel=False, video=None):
    """Her adresi bir kez acar. Donen satirlar: (kimlik, adres, durum, ayrinti). yerel: agsiz, yalniz 'sayfa' ile kaydedilmis metinler"""
    H_ = I["haberler"] + ek_haber(I); adres = {u for h in H_ for _, u in h["kaynak"]} | {u for v in K.values() for u, _ in v}
    VD = {v["url"]: v for v in video or oku("ekran.json", {}).get("yorum") or []}       # video sayfasi otomatik okunamaz: toplamanin kanal akisindan aldigi metin
    if any("youtube.com/watch" in u and u not in VD for u in adres): print("UYARI: video listesinde olmayan YouTube adresi var, sayfasi denenecek")
    def ac(u):
        if u in VD: return u, VD[u]["baslik"] + " " + VD[u]["metin"], VD[u]["baslik"], T.when(VD[u]["tarih"])
        if yerel: return u, None, "kaydedilmemis", None
        if T.pdfmi(u): m, t = T.pdf_metni(u); return u, m and T.duz(m), t, None
        for son in (0, 1):       # gecici hata (403, 503, sertifika) icin ikinci deneme; 404 ve 410 kesindir
            try: b = T.get(u, 25); break
            except Exception as e:
                if son or acilmaz(u) or re.search(r"Error (404|410)", str(e)): return u, None, str(e)[:60], None
                time.sleep(2)
        d = re.search(r'"datePublished"\s*:\s*"([^"]+)', b); m = re.search(r'"dateModified"\s*:\s*"([^"]+)', b); t = re.search(r"(?s)<title[^>]*>(.*?)</title>", b)
        dv = T.duvar(T.duz(t[1]) if t else "", T.duz(b))
        if dv: return u, None, "giris veya robot duvari: " + dv, None
        return u, T.duz(b), T.duz(t[1]) if t else "", T.when((m or d)[1]) if (m or d) else None
    with ThreadPoolExecutor(10) as e: P = {u: x for u, *x in e.map(ac, sorted(adres))}
    # ajanin veya senin 'sayfa' komutuyla kaydettigi metin, site otomatik acilmiyorsa yedektir
    for u in adres:
        if P[u][0] is None and os.path.exists(T.sf(u)):
            s = open(T.sf(u), encoding="utf8").read().split("\n", 3); P[u] = [s[3], s[1], None]
    O = []
    for h in H_:
        n = h["id"]; tum = ""; eksik = False
        for u in dict.fromkeys([u for _, u in h["kaynak"]] + [u for u, _ in K[n]]):
            m, t, d = P[u]
            if m is None:
                eksik = True; O.append((n, u, "OLU" if re.search(r"HTTP Error (404|410)", t) else "ACILAMADI", t)); continue
            tum += " " + m; met = " ".join(sum((h[x] for x in S.DILLER), []))
            if t and not any(a == u and duz(i) in duz(m) for a, i in K[n]) and len(T.kok(t + " " + unquote(u).replace("-", " ")) & T.kok(met)) < 2 and len(T.kok(m) & T.kok(met)) < 8: O.append((n, u, "ILGISIZ", t[:80]))
            if d and h["bolum"] not in ("ay", "ekran", "github", "takvim", "radar", "eylem", "kariyer", "aachen", "firsat") and u not in VD and d < T.NOW - timedelta(days=9 if h["bolum"] == "hafta" else 4): O.append((n, u, "ESKI", str(d.date())))
        for u, i in K[n]:
            m = P[u][0]
            if m is not None: O.append((n, u, "VAR" if duz(i) in duz(m) else "YOK", i))
        if not eksik:
            ks = re.sub(r"(?<=\d)[.,:\s](?=\d)", "", tum + " " + turkce_sayi(tum)); hep = " ".join(h["tr"]) + " " + " ".join(map(gorsel_metin, S.gorseller(h)))
            for x in sorted(sayilar(hep)):
                if len(x) > 1 and x not in ks and x.lstrip("0") not in ks and x.rstrip("0") not in ks: O.append((n, "", "SAYI", x))
    return O


def birlestir(O, eski):
    """Ayni sayida az once sayfada gorulen ifade, site sonraki denemede acilmazsa kaybolmaz. eski: onceki dogrulamanin satirlari"""
    var = defaultdict(set)
    for _, u, d, i in eski:
        if d == "VAR": var[u].add(i)
    return [x for x in O if not (x[2] == "ACILAMADI" and var[x[1]])] + [(n, u, "VAR", i) for n, u, d, _ in O if d == "ACILAMADI" for i in sorted(var[u])]


# ------------------------------------------------------------ denetle (agsiz)
CIZGI = re.compile(r"\S*\s[-–—]\s\S*|\S*—\S*|[^\W\d_]+–[^\W\d_]+")       # sayi ve tarih araligi (24–26) serbest
EN_AZ = 10       # Turkce sozcuk: bundan kisasi baslik sayilir
def kapsama(L, dis=""):
    """Bir olay sayida islenmis mi: adresi ya da degismeyen cekirdek kelimeleri tutuyorsa evet"""
    kume = [(T.kok(" ".join(sum((h[d] for d in S.DILLER), [])) + " " + " ".join(map(gorsel_metin, S.gorseller(h)))), {u for _, u in h["kaynak"]}) for h in L]; dk = T.kok(dis)
    def ok(o):
        bk = [T.kok(b) for b in o["basliklar"]]; sik = Counter(w for b in bk for w in b); oz = {w for w, c in sik.items() if c >= max(2, .4 * len(bk))}   # olayin degismeyen cekirdegi
        uy = lambda k, e: any(len(b & k) >= max(2, e * len(b)) for b in bk) or len(oz) > 1 and len(oz & k) >= max(2, .5 * len(oz))
        return any(set(o["url"]) & u for _, u in kume) or any(uy(k, .42) for k, _ in kume) or bool(dk) and uy(dk, .4)
    return ok


def denetle(I, P, K, D=None, olaylar=None):
    """D: dogrulama satirlari veya None. Donen: ileti listesi; HATA yayini durdurur."""
    E = []; e = E.append; L = I["haberler"]; gun = date.fromisoformat(I["tarih"]); uc = lambda x: isinstance(x, str) or (isinstance(x, (list, tuple)) and len(x) == 3 and all(x))
    if I["tarih"] != str(datetime.now(T.B).date()): e(f"HATA tarih bugun degil: {I['tarih']}")
    kim = [h["id"] for h in L]
    for x in {x for x in kim if kim.count(x) > 1}: e(f"HATA kimlik iki kez kullanilmis: {x}")
    for o in I["ozet"]:
        if o["haber"] not in kim: e(f"HATA ozet hedefi yok: {o['haber']}")
        if not (uc(o["etiket"]) and uc(o["metin"])): e(f"HATA ozet dil eksik: {o['haber']}")
    BL, _ = S.bolumler(I)
    for x in I.get("dosya", []):
        if not re.fullmatch(r"[a-z0-9-]{3,24}", str(x.get("id"))) or x["id"] in S.BOLUM or not uc(x.get("ad")) or max(map(len, S.uc(x["ad"]))) > 32 or x.get("sonra", "kriz") not in S.BOLUM: e(f"HATA dosya bolumu gecersiz: {x.get('id')} (kisa kimlik, uc dilde en cok 32 harflik ad, 'sonra' var olan bolum)")
        elif sum(h["bolum"] == x["id"] for h in L) < 3: e(f"UYARI dosya bolumu '{x['id']}' icin en az 3 haber gerekir; yoksa bolumu acma")
    if len(I.get("dosya", [])) > 2: e("HATA en cok iki dosya bolumu")
    dt = " | ".join(str(v) for x in [*I["ozet"], *I.get("ai", []), *I.get("lab", []), *I.get("hn", []), *I.get("manset", []), *I.get("dosya", [])] for v in sum((list(S.uc(y)) for y in x.values() if isinstance(y, (str, list, tuple))), []))
    if CIZGI.search(dt.replace(" | ", "\n")): e(f"HATA ozet, ai, lab veya hn metninde cumle cizgisi: {CIZGI.search(dt)[0].strip()}")
    if len(I["ozet"]) != 2: e("HATA ozet tam iki satir olmali")
    adres = defaultdict(set); alan = defaultdict(set); K = defaultdict(list, K)
    def madde(h):
        n = h["id"]; b = h["bolum"]; src = h["kaynak"]; hepsi = " ".join(sum((h.get(d, []) for d in S.DILLER), []))
        if b not in BL: e(f"HATA {n}: bolum taninmiyor: {b}"); return
        if S.geri_cagirma(h): e(f"HATA {n}: urun geri cagirmasi sayiya girmez; maddeyi cikar")
        if h.get("rozet") and h["rozet"] not in S.ROZET: e(f"HATA {n}: rozet taninmiyor: {h['rozet']}")
        if len({len(h.get(d, [])) for d in S.DILLER}) > 1 or not all(h.get(d) and all(h[d]) for d in S.DILLER): e(f"HATA {n}: uc dilden biri eksik"); return
        if h.get("mix", "tr") not in S.DILLER: e(f"HATA {n}: mix dili gecersiz")
        for d in S.DILLER:
            g = dil_bul(" ".join(h[d]))
            if g not in ("?", d): e(f"HATA {n}: {d} metni {g} gibi gorunuyor")
        k = len(" ".join(h["tr"]).split())
        if len(h["tr"]) > 2: e(f"HATA {n}: her dilde en cok iki oge olur (ilk cumle ve devami)")
        if b not in ("kisa", "takvim", "github", "ekran") and not 25 <= k <= 75: e(f"UYARI {n}: Turkce metin {k} sozcuk (3-4 cumle, olagan 30-60)")
        if b == "kisa" and (len(h["tr"]) != 1 or k > 42): e(f"UYARI {n}: kisa madde bir iki cumle ve en cok 40 sozcuk olmali ({k})")
        if k < EN_AZ: e(f"HATA {n}: yalniz baslik gibi ({k} sozcuk); baglantiya tiklamadan anlasilacak bir iki cumle yaz")
        gm = " ".join(map(gorsel_metin, S.gorseller(h)))
        if CIZGI.search(hepsi) or CIZGI.search(gm): e(f"HATA {n}: cumle cizgisi kullanilmis ({(CIZGI.search(hepsi) or CIZGI.search(gm))[0].strip()}); nokta, virgul veya iki noktayla yaz")
        if re.search(ORTAM, hepsi, re.I): e(f"HATA {n}: calisma ortami notu okura yazilmis")
        # uc dil ayni sayiyi soylemeli; imza yalniz Turkceye baktigi icin DE ve EN'deki sayi burada denetlenir
        z = lambda t: {x.lstrip("0").rstrip("0") for x in sayilar(t) | sayilar(turkce_sayi(t))} - {""}; tz = z(" ".join(h["tr"])) | z(gm) | z(" ".join(map(str, h.get("hesap", []))))
        for d in ("de", "en"):
            fz = {x for x in z(re.sub(r"\b\d{1,2}[:.]\d\d\b(?: ?[ap]\.?m\.?)?|\b20\d\d\b", " ", " ".join(h[d]))) - tz if len(x) > 1 and not any(x in t or t in x for t in tz if len(t) > 1)}
            if fz: e(f"UYARI {n}: {d} metnindeki sayi Turkcede yok: {', '.join(sorted(fz))}")
        for a in ("etki", "arkaplan", "kanit_notu"):
            if a not in h: continue
            if not uc(h[a]): e(f"HATA {n}: {a} uc dilde olmali")
            elif len(h[a][0].split()) > (22 if a == "etki" else 30): e(f"UYARI {n}: {a} tek kisa cumledir")
            elif CIZGI.search("\n".join(h[a])): e(f"HATA {n}: {a} satirinda cumle cizgisi")
            elif not z(h[a][0]) <= tz | {x for u, i in K[n] for x in z(i)}: e(f"HATA {n}: {a} satirindaki sayi haberde ve kanitta yok; kanit satiri ekle veya cikar")
        # kaynak
        if not src: e(f"HATA {n}: kaynaksiz"); return
        for ad, u in src:
            q = urlsplit(u); adres[u].add(n); alan[q.netloc.removeprefix("www.")].add(n)
            if q.scheme not in ("http", "https"): e(f"HATA {n}: adres gecersiz: {u}")
            elif re.search(LISTE, q.path) and not q.query: e(f"HATA {n}: liste veya ana sayfa kaynak olamaz: {u}")
            elif "wikipedia.org" in q.netloc or "news.google." in q.netloc: e(f"HATA {n}: kesif sayfasi kaynak olamaz, birincil kaynagi ac: {u}")
            if re.search(r"\S\s*[/+]\s*\S", ad): e(f"HATA {n}: tek baglantida birden cok kaynak adi: {ad}")
        if b == "kriz" and len({sahip(u) for _, u in src}) < 2: e(f"HATA {n}: belirleyici gelisme tek kaynakli (ayni yayin grubu tek kaynak sayilir): {', '.join(sorted({sahip(u) for _, u in src}))}")
        if b == "hayat" and len({sahip(u) for _, u in src}) < 2 and not any(RESMI.search(urlsplit(u).netloc) for _, u in src): e(f"UYARI {n}: para, hak veya saglik haberi tek yayina dayaniyor; kurumun kendi sayfasini veya ikinci bir yayini ekle")
        # kanit
        ku = {u for u, _ in K[n]}
        if not ku: e(f"HATA {n}: kanit satiri yok")
        elif b != "ekran":
            for _, u in src:
                if u not in ku: e(f"HATA {n}: baglantinin kaniti yok, sayfayi ac veya baglantiyi cikar: {u}")
        for u, i in K[n]:
            w = i.split()
            if len(w) > 14: e(f"UYARI {n}: kanit ifadesi 14 sozcukten uzun, kisalt")
            if any(duz(" ".join(w[x:x + 9])) in duz(hepsi) for x in range(len(w) - 8)): e(f"HATA {n}: metin kaynakla 9+ sozcuk ayni (kopya veya geriye donuk kanit)")
        if b == "ekran" and h.get("rozet") not in ("film", "dizi"): e(f"HATA {n}: ekran maddesinde rozet 'film' veya 'dizi' olmali (film solda, dizi sagda durur)")
        # tarihli bolumler
        if b in ("takvim", "hafta", "ay", "eylem"):
            t = date.fromisoformat(h["tarih"]); son = date.fromisoformat(h.get("bitis", h["tarih"]))
            if b == "takvim" and not (son >= gun and t <= gun + timedelta(days=8)): e(f"HATA {n}: takvim tarihi pencere disinda: {t}")
            if b == "eylem" and not gun <= t <= gun + timedelta(days=31): e(f"HATA {n}: eylem tarihi son gundur, bugun ile 31 gun sonrasi arasinda olmali: {t}")
            if b == "hafta" and not gun - timedelta(days=7) <= t <= gun: e(f"HATA {n}: son 7 gun disinda: {t}")
            if b == "ay" and not gun - timedelta(days=31) <= t <= gun: e(f"HATA {n}: son 30 gun disinda: {t}")
        # gorsel
        if len(S.gorseller(h)) > 2: e(f"HATA {n}: bir haberde en cok iki gorsel")
        for g in S.gorseller(h):
            if g.get("tip") not in S.GORSEL: e(f"HATA {n}: gorsel tipi taninmiyor: {g.get('tip')}"); continue
            if g["tip"] in ("harita", "ulkeler"):
                for u in g.get("ulke", []):
                    u = u["kod"] if isinstance(u, dict) else u
                    if S.ulke_adi(u) not in S.ulke_adlari(): e(f"HATA {n}: haritada ulke bulunamadi: {u} (Ingilizce adini yaz)")
            if g["tip"] == "yigin" and (len(g["seri"]) > 4 or any(len(x["deger"]) != len(g["x"]) for x in g["seri"])): e(f"HATA {n}: yigin en cok 4 parca ve esit uzunlukta olmali")
            if g["tip"] != "harita" and not uc(g.get("baslik")): e(f"HATA {n}: gorsel basligi uc dilde olmali")
            say = {"cubuk": ("satir", 2, 10), "sutun": ("satir", 3, 12), "degisim": ("satir", 1, 5), "once": ("satir", 1, 4), "tablo": ("satir", 3, 8), "pay": ("parca", 2, 6), "zaman": ("olay", 3, 8), "taraflar": ("taraf", 2, 3), "adimlar": ("adim", 3, 7), "karsilastir": ("satir", 2, 7), "harita": ("nokta", 1, 12), "cizgi": ("x", 5, 400), "yigin": ("x", 3, 10), "dagilim": ("nokta", 3, 10), "aralik": ("satir", 2, 8), "ilerleme": ("satir", 1, 5), "sandalye": ("parti", 2, 8), "rakamlar": ("satir", 2, 4), "akis": ("adim", 3, 5), "sorular": ("soru", 2, 4), "olcek": ("kademe", 3, 6), "ulkeler": ("ulke", 1, 60)}[g["tip"]]
            m = len(g.get(say[0], []))
            if not say[1] <= m <= say[2]: e(f"HATA {n}: {g['tip']} icin {say[1]}-{say[2]} deger gerekir, {m} var")
            if g["tip"] == "tablo" and (not 2 <= len(g["sutun"]) <= 4 or any(len(r["deger"]) != len(g["sutun"]) for r in g["satir"])): e(f"HATA {n}: tablo 2-4 sutun ister, her satirda sutun kadar deger (bilinmeyen: null)")
            if g["tip"] == "sutun" and any(r["deger"] < 0 for r in g["satir"]): e(f"HATA {n}: eksi deger icin 'cubuk' kullan")
            if g["tip"] == "cizgi" and (len(g["seri"]) > 3 or any(len(x["deger"]) != m for x in g["seri"])): e(f"HATA {n}: cizgi en cok 3 seri ve esit uzunlukta olmali")
            try: S.gorsel(g, 1, S.Metin(), I["tarih"])
            except Exception as x: e(f"HATA {n}: {g['tip']} cizilemiyor ({type(x).__name__}: {x}); 'ornek {g['tip']}' bicimine ve sifir degerlere bak")
    for h in L:          # eksik alan komutu cokertmesin: ajan hangi maddeyi duzeltecegini gorsun
        try: madde(h)
        except (KeyError, TypeError, ValueError, AttributeError, IndexError) as x: e(f"HATA {h.get('id')}: alan eksik veya bicimi yanlis: {type(x).__name__} {x}")
    # 'degisen' yalniz onceki sayida gecen konunun yeni gelismesidir
    es = oku("onceki.json", {}); ek_ = {x["id"] for x in es.get("haberler", [])}
    for h in L:
        if h["bolum"] == "degisen" and ek_ and h.get("onceki") not in ek_: e(f"HATA {h['id']}: 'degisen' maddesinde \"onceki\" alanina onceki sayidaki haberin kimligi yazilir ('iskelet degisen' listesi); konu orada yoksa haberi ulke bolumune tasi")
    # 'yorum' en az uc video ve iki ayri kanal ister
    V = {v["url"]: v["kanal"] for v in oku("ekran.json", {}).get("yorum") or []}
    for h in L:
        if h.get("rozet") == "yorum" and V and (len(h.get("kaynak", [])) < 3 or len({V.get(u) for _, u in h["kaynak"]} - {None}) < 2): e(f"HATA {h['id']}: ortak gorus icin en az uc video ve iki ayri kanal gerekir; yoksa maddeyi cikar")
    ys = [h["id"] for h in L if h["bolum"] in ("kriz", "hayat", "radar", "kisa") and h.get("yer") not in (*S.SIRA_ULKE, *(("ai", "teknoloji") if h["bolum"] != "kisa" else ()))]
    if ys: e(f"UYARI 'yer' yazilmamis veya taninmiyor (turkiye, almanya, avrupa, dunya), dilden tahmin edildi: {', '.join(ys[:12])}")
    kotu = [h["id"] for h in L if h.get("onem") not in (None, 1)]
    if kotu: e(f"UYARI 'onem' yalniz 1 olabilir, yok sayildi: {', '.join(kotu[:8])}")
    if sum(h["bolum"] == "takvim" for h in L) > 3 and not any(h.get("onem") == 1 for h in L if h["bolum"] == "takvim"): e("UYARI takvim: Basic gorunumde kalacak en degerli 3 olaya 'onem': 1 yaz; yoksa ilk yazdigin 3 olay secilir")
    # denge
    say = defaultdict(int)
    for h in L: say[h["bolum"]] += 1
    say["dunya ve avrupa"] = say["dunya"] + say["avrupa"]      # bolumlerin buyuklugu gunun yogunluguna gore degisir; yalniz belirgin bosluk uyarilir
    for b, az in (("kriz", 3), ("hayat", 5), ("almanya", 3), ("turkiye", 3), ("dunya ve avrupa", 7), ("hafta", 6), ("ay", 7), ("ai", 5), ("teknoloji", 6), ("takvim", 6), ("eylem", 3), ("degisen", 3), ("aachen", 2), ("kariyer", 2)):
        if say[b] < az: e(f"UYARI '{b}' icin {say[b]} madde var, olagan en az {az}; o gun gercekten azsa sorun degil")
    ek = [h.get("rozet") for h in L if h["bolum"] == "ekran"]; son = (P or {}).get("ekran_son") or {}
    if not ek and son.get("tarih", "") >= str(gun - timedelta(days=2)): e(f"BILGI ekran: {son['tarih']} listesi yeniden gosterilecek; vakit varsa 'iskelet ekran' ile yenile")
    elif min(ek.count("film"), ek.count("dizi")) < 5: e(f"UYARI ekran: {ek.count('film')} film ve {ek.count('dizi')} dizi var, hedef 5 film ve 5 dizi: python3 araclar/brifing.py iskelet ekran")
    if say["github"] < 6 and len((P or {}).get("github", [])) >= 6: e(f"UYARI github: {say['github']} proje var, hedef en az 6: python3 araclar/brifing.py iskelet github")
    if say["radar"] < 5: e(f"UYARI 'radar' icin {say['radar']} madde var, olagan en az 5: basliklar.txt'den beklenmedik ve ise yarar olani sec")
    if ek.count("film") != ek.count("dizi"): e(f"UYARI ekran: {ek.count('film')} film ve {ek.count('dizi')} dizi var; yan yana durduklari icin sayilari esit olsun")
    for k, n in alan.items():
        if len(n) > 5 and k not in ("github.com", "justwatch.com"): e(f"UYARI {k} {len(n)} haberde kullanilmis, cesitlendir")
    if len(alan) < 30: e(f"UYARI yalniz {len(alan)} kaynak alani var, hedef 30+")
    for u, n in adres.items():
        if len(n) > 1: e(f"HATA ayni adres {len(n)} haberde: {sorted(n)} {u}")
    gs = [g.get("tip") for h in L for g in S.gorseller(h)]
    # gorsel istege baglidir: yalniz anlatimi kolaylastirdiginda. Ne eksigi ne tekduzesi yayini durdurur, fazlasi uyarilir.
    if len(gs) < 6 and len(L) >= 60: e(f"UYARI yalniz {len(gs)} gorsel var, olagan 6-14: 'iskelet gorsel' yazdigin haberlerden cizilebilecekleri ve hazir kalibi gosterir")
    for x in I.get("sayilar", []):
        h = next((h for h in L if h["id"] == x.get("haber")), None); ad = f"sayilar:{x.get('haber')}"
        if not h: e(f"HATA {ad}: haber yok"); continue
        if isinstance(x.get("deger"), bool) or not isinstance(x.get("deger"), (int, float)) or not uc(x.get("metin")): e(f"HATA {ad}: 'deger' sayi, 'metin' uc dilde olmali"); continue
        r = lambda t: {q.lstrip("0").rstrip("0") for q in sayilar(t) | sayilar(turkce_sayi(t))}; v = re.sub(r"\D", "", f"{x['deger']:.10g}").strip("0")
        if v not in r(" ".join(h["tr"]) + " " + " ".join(map(gorsel_metin, S.gorseller(h)))): e(f"HATA {ad}: {x['deger']} haberin Turkce metninde yok; gunun sayisi haberde gecen sayidir")
        if max(len(q.split()) for q in S.uc(x["metin"])) > 12: e(f"UYARI {ad}: metin en cok 12 sozcuk")
    if I.get("sayilar") and not 3 <= len(I["sayilar"]) <= 4: e("UYARI 'sayilar' 3 veya 4 oge ister")
    if not I.get("sayilar") and len(L) >= 60: e("UYARI 'sayilar' yok: gunun en carpici 4 sayisini, anlatildigi haberin kimligiyle yaz")
    if len(gs) > 16: e(f"UYARI {len(gs)} gorsel var, fazla: cumleden hizli anlatmayanlari cikar (olagan sayi 6-14)")
    ard = [h["id"] for h, x in zip(L[1:], L) if len(S.gorseller(h)) + len(S.gorseller(x)) > 2]
    if ard: e(f"UYARI pes pese cok gorsel: {', '.join(ard[:5])}")
    if len(gs) >= 6 and max(gs.count(t) for t in set(gs)) > .5 * len(gs): e("UYARI gorsellerin yarisindan cogu ayni turde; haber gercekten baska bicimi istiyorsa degistir")
    ay = "|".join(S.AY["tr"]); adaylar = [h["id"] for h in L if not S.gorseller(h) and h["bolum"] in ("kriz", "hayat", "almanya", "turkiye", "avrupa", "dunya", "ai", "teknoloji")
             and len(re.findall(r"\d[\d.,]*", re.sub(rf"\d+(?:\W\d+)? (?:{ay})\w*|\b20\d\d\b|\d\d\.\d\d'", " ", " ".join(h.get("tr", []))))) >= 4]
    if adaylar and len(gs) < 14: e(f"BILGI sayisi cok haberler; bir sekil daha hizli anlatacaksa ekle, zorunlu degil: {', '.join(adaylar[:6])}")
    # piyasa
    if not P or not P.get("satir"): e("HATA piyasa.json yok: 'basla' komutunu calistir")
    else:
        yas = (datetime.now(T.B) - datetime.fromisoformat(P["alindi"]).replace(tzinfo=T.B)).total_seconds() / 3600
        if yas > 4: e(f"UYARI piyasa verisi {yas:.1f} saat onceye ait")
        for k, ad, *_ in S.PIYASA:
            if k not in P["satir"]: e(f"UYARI piyasa satiri bos: {ad[0]}")
    # lab ve hn satirlari: baslik degil, bir iki cumlelik haber
    for a in ("lab", "hn", "manset"):
        for x in I.get(a, []):
            ad = f"{a} satiri {str(x.get('url') or x.get('id'))[-50:]}"
            if not x.get("url") or a == "hn" and not x.get("id"): e(f"HATA {ad}: 'url'{' ve id' if a == 'hn' else ''} gerekli"); continue
            if not S.aciklamali(x): e(f"HATA {ad}: tr, de ve en metni gerekli"); continue
            k = len(x["tr"].split())
            if k < EN_AZ or not re.search(r"[.!?…”\"')]$", x["tr"].strip()): e(f"HATA {ad}: yalniz baslik gibi; ne oldugunu ve neden onemli oldugunu anlatan bir iki cumle yaz")
            elif k > 45: e(f"UYARI {ad}: {k} sozcuk, iki cumleye indir")
            for d in S.DILLER:
                g = dil_bul(x[d])
                if g not in ("?", d): e(f"HATA {ad}: {d} metni {g} gibi gorunuyor")
            if a == "lab" and x["url"] not in {y["url"] for y in (P or {}).get("lablar", [])} and not (x.get("lab") and x.get("tarih")): e(f"HATA {ad}: listede olmayan duyuru icin 'lab' ve 'tarih' yaz")
    if P and P.get("lablar"):
        dolu = {u for h in L for _, u in h["kaynak"]} | {x.get("url") for x in I.get("lab", [])}; dm = " ".join(x["olay"] for x in I.get("disarida", []))
        ge = [x for x in P["lablar"] if x["lab"] in S.BES and x["tarih"] >= str(gun - timedelta(days=2)) and x["url"] not in dolu and x["baslik"][:25] not in dm]
        if ge: e("UYARI son iki gunun lab duyurulari yazilmadi ('ai' haberi veya bir iki cumlelik 'lab' satiri): " + "; ".join(f"{x['lab']}: {x['baslik'][:60]}" for x in ge[:10]))
        for l in S.BES:
            son = [x for x in P["lablar"] if x["lab"] == l and x["tarih"] >= str(gun - timedelta(days=7))]
            if son and not any(x["url"] in dolu for x in son) and l not in {x.get("lab") for x in I.get("lab", [])}: e(f"UYARI {l}: son 7 gunde {len(son)} resmi duyurusu var, sayida hicbiri yok: {son[0]['baslik'][:80]} {son[0]['url']}")
        am = " ".join(" ".join(h["en"]) for h in L if h["bolum"] == "ai").lower(); eks = [x for x, r in (("OpenAI", "openai|chatgpt|gpt-"), ("Anthropic", "anthropic|claude"), ("Google", "google|gemini|deepmind"), ("Meta", r"\bmeta\b|muse|llama"), ("xAI", "xai|grok")) if not re.search(r, am)]
        if len(eks) > 2: e(f"UYARI 'ai' bolumunde {', '.join(eks)} yok; ai_lablar.txt ve arama ile son duyurularina bak")
        for x in S.BES:
            t = max((y["tarih"] for y in P["lablar"] + [z for z in I.get("lab", []) if z.get("lab")] if y["lab"] == x), default="2000")
            if t < str(gun - timedelta(days=14)): e(f"UYARI {x}: son 14 gunde resmi kayit yok, arama araciyla bak ve bulursan 'lab' satiri ekle")
    if P and P.get("hn"):
        dolu = {u for h in L for _, u in h["kaynak"]}; ok_ = kapsama(L); ust = P["hn"][:12]; ele = [x for x in ust if dolu & {x["url"], *x["benzer"]} or ok_(dict(basliklar=[x["baslik"]], url=[x["url"]]))]
        yz = {str(x.get("id")) for x in I.get("hn", [])}; ol = len(ele) + sum(x["id"] in yz for x in P["hn"] if x not in ele)
        if ol < 6: e(f"UYARI Hacker News'ten {ol} konu anlatilmis, olagan en az 6 ('teknoloji'/'ai' haberi veya bir iki cumlelik 'hn' satiri): " + "; ".join(f"{x['baslik'][:60]} ({x['puan']}, id {x['id']})" for x in ust if x not in ele and x["id"] not in yz)[:600])
    # kapsama: cok yayinin yazdigi olay ya sayida olmali ya da gerekceyle disarida birakilmali
    if olaylar:
        ok_ = kapsama(L + S.manset_haber(I, P or {}), " ".join(x["olay"] for x in I.get("disarida", [])))
        for o in olaylar:
            if o["yayin"] < 4: continue
            ok = ok_(o)
            if not ok: e(f"UYARI KAPSAMA [{o['yayin']} yayin] sayida yok: {o['baslik'][:110]}")
    if P and P.get("olaylar"):
        ek = [o for _, R in S.mansetler(I, P) for o in R]; kn = say["kisa"] + len(S.manset_haber(I, P))
        if ek: e(f"UYARI kisa: {kn} kisa haber var, en az uc yayinin yazdigi {len(ek)} olay islenmedi. Sayfasini ac, ne oldugunu 'manset' alanina bir cumleyle yaz (toplu liste: iskelet kisa):" + "".join(f"\n    {o['baslik'][:90]} [{o['yayin']} yayin] {o['adres']}" for o in ek[:16]))
    # dogrulama sonuclari
    if D is None: e("UYARI kaynak dogrulamasi yok: 'kaydet' yapip GitHub sonucunu bekle")
    else:
        for n, u, d, a in D:
            if d == "YOK": e(f"HATA {n}: kanit ifadesi sayfada yok: “{a[:80]}” {u}")
            elif d == "OLU": e(f"HATA {n}: olu baglanti: {u}")
            elif d == "SAYI": e(f"HATA {n}: sayi hicbir kaynakta yok: {a} (yuvarlama veya saat cevirisiyse 'hesap' alanina yaz)" if a not in sayilar(" ".join(map(str, next((h.get("hesap", []) for h in L + ek_haber(I) if h["id"] == n), [])))) else f"BILGI {n}: hesaplanan sayi: {a}")
            elif d == "ILGISIZ": e(f"HATA {n}: sayfa haberle ilgisiz gorunuyor: {a} | {u}")
            elif d == "ESKI": e(f"HATA {n}: 'degisen' yeni gelisme ister, kaynak {a} tarihli: {u}" if any(h["id"] == n and h["bolum"] == "degisen" for h in L) else f"UYARI {n}: kaynak {a} tarihli, guncel mi? {u}")
            elif d == "ACILAMADI": e(f"BILGI {n}: otomatik acilamadi ({a}); sayfayi kendin ac ve ifadeyi gor: {u}")
        # hicbir kaynagi GitHub'da acilmayan haber dogrulanmamis demektir: ayni olayi yazan baska sayfa oner
        for h in L:
            R = [x for x in D if x[0] == h["id"]]
            if R and h["bolum"] not in ("ekran", "github") and all(x[2] == "ACILAMADI" for x in R): e(f"UYARI {h['id']}: DOGRULANMADI, hicbir kaynagi acilmiyor. Acilan bir kaynak ekle veya haberi cikar:" + "".join(f"\n    {x}" for x in baska_kaynak(h)))
    return E, f"{len(L)} madde, {len(adres)} adres, {len(alan)} kaynak alani, {len(gs)} gorsel, {sum(len(v) for v in K.values())} kanit satiri"
