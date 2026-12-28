"""Guvenli URL normalizasyonu, sinirli HTTP erisim istemcisi, icerik turu ve duvar algilama.

Yalniz Python standart kitapligi kullanir. Hicbir kosulda CAPTCHA/anti-bot duvarini asmaz,
engelde farkli saglayiciya otomatik gecmez ve kimlik bilgilerini hata metninde sizdirmaz.
"""
from __future__ import annotations

import email.utils
import gzip
import html
import ipaddress
import re
import socket
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from typing import Callable, Iterable, Optional

MAX_BAYT = 5 * 1024 * 1024       # 5 MiB indirme / acma siniri
MAX_YONLENDIRME = 5
IZINLI_PORT = {80, 443}
MAX_BEKLE_SN = 60.0
VARSAYILAN_UA = "Mozilla/5.0 (compatible; TheDailyBriefing/7.0; +https://github.com/Akifulutas/the-daily-briefing)"

# Hata kodlari
TIMEOUT = "TIMEOUT"
RATE_LIMITED = "RATE_LIMITED"
PLATFORM_BLOCKED = "PLATFORM_BLOCKED"
NEED_LOGIN = "NEED_LOGIN"
NOT_FOUND = "NOT_FOUND"
BAD_INPUT = "BAD_INPUT"
UNSAFE_URL = "UNSAFE_URL"
PDF_BINARY = "PDF_BINARY"
TOO_LARGE = "TOO_LARGE"
UPSTREAM_BROKEN = "UPSTREAM_BROKEN"
ENGEL_KODLARI = frozenset({PLATFORM_BLOCKED, RATE_LIMITED, NEED_LOGIN, NOT_FOUND, BAD_INPUT, UNSAFE_URL, PDF_BINARY})

_ENGELLI_HOSTLAR = {
    "home.arpa",
    "instance-data",
    "internal",
    "ip6-localhost",
    "ip6-loopback",
    "lan",
    "local",
    "localdomain",
    "localhost",
    "metadata.google.internal",
}
_ENGELLI_SONEKLER = (".home.arpa", ".internal", ".lan", ".local", ".localdomain", ".localhost")

# Yalniz acikca izleme amacli parametreler silinir; ref, id, lang, date, imzali sorgular korunur.
_TAKIP_TAM = frozenset({
    "fbclid", "gclid", "gclsrc", "dclid", "msclkid", "igshid", "ttclid", "twclid",
    "li_fat_id", "mc_cid", "mc_eid", "vero_id", "vero_conv", "_ga", "_gl", "_hsenc",
    "_hsmi", "sara_ref", "xtor", "maca", "cmp", "cmpid", "traffic_source", "mkt_tok",
    "yclid", "wickedid", "oly_anon_id", "oly_enc_id", "rb_clickid", "s_kwcid",
})
_TAKIP_ONEK = ("utm_", "at_", "wt_", "pk_", "mtm_", "hsa_")

_URL_KIMLIK_RE = re.compile(r"([A-Za-z][A-Za-z0-9+.\-]{0,19}://)[^/\s@]+@")
_CIPLA_KIMLIK_RE = re.compile(r"(?<![A-Za-z0-9._%+\-])[^:/\s@]+:[^/\s@]+@(?=[A-Za-z0-9.\-\[])")
_SORGU_GIZLI_RE = re.compile(
    r"([?&#](?:access[_-]?token|auth[_-]?token|token|bearer|api[_-]?key|key|password|passwd|secret|signature|sig|session(?:id)?|cookie|credential)=)[^&#\s]*",
    re.IGNORECASE,
)

# Duzeltilmis duvar regexi: "Just a moment... - Example", "Just a moment…", "Access Denied"
_DUVAR_BASLIK_RE = re.compile(
    r"^(?:log\s*in|sign\s*in|join\s+(?:now|linkedin)|just\s+a\s+moment|attention\s+required|"
    r"prove\s+your\s+humanity|access\s+denied|security\s+verification|captcha|verify\s+you\s+are\s+human|"
    r"robot\s+or\s+human|bot\s+protection|oturum\s+aç|giriş\s+yap|anmeldung\s+erforderlich)"
    r"(?:\s*(?:[-|·:…]|\.{2,}).*)?$",
    re.IGNORECASE,
)
_DUVAR_GOVDE_ONLY_RE = re.compile(
    r"^(?:(?:please\s+)?(?:log\s*in|sign\s*in)(?:\s+to\s+continue)?[.!?\s]*|"
    r"checking\s+your\s+browser[^.]{0,120}\.?|"
    r"performing\s+security\s+verification[^.]{0,160}\.?|"
    r"lütfen\s+devam\s+etmek\s+için\s+(?:giriş\s+yapın|oturum\s+açın)[.!?\s]*|"
    r"enable\s+javascript\s+and\s+cookies\s+to\s+continue[.!?\s]*)+$",
    re.IGNORECASE,
)
_REDDIT_BLOK_RE = re.compile(
    r"^(?:#{1,6}\s*)?(?:you['’]ve\s+been\s+blocked\s+by\s+network\s+security\.|"
    r"whoa\s+there,\s+pardner!\s+your\s+request\s+has\s+been\s+blocked)",
    re.IGNORECASE,
)


class AgHatasi(Exception):
    """Tutarlı hata kodlu, maskeli ag hatasi."""

    def __init__(self, kod: str, ileti: str, durum: Optional[int] = None, bekle_sn: float = 0.0):
        temiz = scrub_url_credentials(str(ileti))[:300]
        super().__init__(f"{kod}: {temiz}")
        self.kod = kod
        self.ileti = temiz
        self.durum = durum
        self.bekle_sn = bekle_sn


def scrub_url_credentials(text: object) -> str:
    """URL kullanici bilgisi ve hassas sorgu/fragment degerlerini maskeler."""
    s = _URL_KIMLIK_RE.sub(r"\1***@", str(text))
    s = _CIPLA_KIMLIK_RE.sub("***@", s)
    return _SORGU_GIZLI_RE.sub(r"\1***", s)


def _takip_mi(anahtar: str) -> bool:
    k = anahtar.lower()
    return k in _TAKIP_TAM or k.startswith(_TAKIP_ONEK)


def _sorgu_temizle(sorgu: str) -> str:
    """Ham sorgu parcalarini sirasini, tekrarlarini ve bos degerlerini koruyarak suzer."""
    if not sorgu:
        return ""
    kalan = []
    for parca in sorgu.split("&"):
        if not parca:
            continue
        anahtar = urllib.parse.unquote_plus(parca.split("=", 1)[0])
        if not _takip_mi(anahtar):
            kalan.append(parca)
    return "&".join(kalan)


def sunum_url(url: str) -> str:
    """Okura ve kanit kaydina verilecek URL: fragment ve takip parametreleri cikarilir, sira/deger korunur."""
    ham = html.unescape(str(url or "")).strip()
    if not ham:
        return ""
    p = urllib.parse.urlsplit(ham)
    temiz_sorgu = _sorgu_temizle(p.query)
    return urllib.parse.urlunsplit((p.scheme, p.netloc, p.path, temiz_sorgu, ""))


def url_anahtari(url: str) -> str:
    """Tekillestirme anahtari: kucuk harf sem/host, varsayilan port ve sondaki / kalkar; ham sorgu sirasi korunur."""
    ham = html.unescape(str(url or "")).strip()
    if not ham:
        return ""
    p = urllib.parse.urlsplit(ham)
    sem = p.scheme.lower()
    host = (p.hostname or "").lower().rstrip(".")
    port = None
    try:
        port = p.port
    except ValueError:
        return f"invalid:{ham}"
    if port and not ((sem == "http" and port == 80) or (sem == "https" and port == 443)):
        netloc = f"[{host}]:{port}" if ":" in host else f"{host}:{port}"
    else:
        netloc = f"[{host}]" if ":" in host else host
    yol = p.path or "/"
    if yol != "/" and yol.endswith("/"):
        yol = yol.rstrip("/")
    sorgu = _sorgu_temizle(p.query)
    return urllib.parse.urlunsplit((sem, netloc, yol, sorgu, ""))


def _literal_ip(host: str):
    try:
        return ipaddress.ip_address(host)
    except ValueError:
        pass
    try:
        return ipaddress.IPv4Address(socket.inet_aton(host))
    except OSError:
        return None


def _global_ip_mi(ip_str: str) -> bool:
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return False
    return ip.is_global and not any((ip.is_private, ip.is_loopback, ip.is_link_local, ip.is_reserved, ip.is_multicast, ip.is_unspecified))


def domain_matches(host: str, *domains: str) -> bool:
    h = str(host or "").lower().strip(".")
    if not h:
        return False
    return any(h == d.lower().strip(".") or h.endswith("." + d.lower().strip(".")) for d in domains)


def host_matches(url: str, *domains: str) -> bool:
    """Sahte alt alan adi (a.com.evil.test) ve userinfo (a.com@evil.test) saldirilarini onler."""
    try:
        p = urllib.parse.urlsplit(str(url or ""))
        host = (p.hostname or "").lower().rstrip(".")
        _ = p.port
    except (TypeError, ValueError):
        return False
    if p.scheme.lower() not in ("http", "https") or not host or p.username is not None or p.password is not None:
        return False
    return domain_matches(host, *domains)


def guvenli_url_dogrula(
    url: str,
    *,
    izinli_alanlar: Optional[Iterable[str]] = None,
    cozumleyici: Optional[Callable[[str, int], list[str]]] = None,
) -> str:
    """Yalniz acik, izinli portlu, global IP'li http(s) URL'lere izin verir."""
    aday = str(url or "").strip()
    if not aday or "\\" in aday or any(c.isspace() or ord(c) < 0x20 or ord(c) == 0x7F for c in aday):
        raise AgHatasi(UNSAFE_URL, "URL gecersiz veya kontrol karakteri iceriyor")
    try:
        p = urllib.parse.urlsplit(aday)
        sem = p.scheme.lower()
        host = (p.hostname or "").lower().rstrip(".")
        port = p.port or (443 if sem == "https" else 80)
    except (TypeError, ValueError):
        raise AgHatasi(UNSAFE_URL, "URL ayristirilamadi") from None
    if sem not in ("http", "https") or not host:
        raise AgHatasi(UNSAFE_URL, "Yalniz http/https URL izinli")
    if p.username is not None or p.password is not None or "%" in host:
        raise AgHatasi(UNSAFE_URL, "URL kullanici bilgisi veya kodlu host yasak")
    if port not in IZINLI_PORT:
        raise AgHatasi(UNSAFE_URL, f"Izin verilmeyen port: {port}")
    if host in _ENGELLI_HOSTLAR or host.endswith(_ENGELLI_SONEKLER):
        raise AgHatasi(UNSAFE_URL, f"Ic alan adi yasak: {host}")
    lit = _literal_ip(host)
    if lit is not None:
        if not lit.is_global:
            raise AgHatasi(UNSAFE_URL, f"Ozel veya yerel IP yasak: {lit}")
    elif "." not in host:
        raise AgHatasi(UNSAFE_URL, f"Kisa ic host yasak: {host}")
    if izinli_alanlar is not None and not domain_matches(host, *izinli_alanlar):
        raise AgHatasi(UNSAFE_URL, f"Alan siniri disinda: {host}")
    if cozumleyici is not None:
        ipler = cozumleyici(host, port)
        if not ipler or any(not _global_ip_mi(ip) for ip in ipler):
            raise AgHatasi(UNSAFE_URL, f"DNS ozel/yerel IP cozdu: {host}")
    return urllib.parse.urlunsplit((sem, p.netloc, p.path or "/", p.query, ""))


def _dns_coz(host: str, port: int) -> list[str]:
    try:
        return sorted({info[4][0] for info in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)})
    except OSError as exc:
        raise AgHatasi(UPSTREAM_BROKEN, f"DNS cozumlenemedi: {host}: {exc}") from None


def tur_belirle(content_type: str, veri: bytes, url: str = "") -> str:
    """MIME, sihirli bayt ve uzantiya bakarak icerik turunu belirler: pdf, rss, json, html, text, binary."""
    ct = (content_type or "").split(";", 1)[0].strip().lower()
    bas = (veri or b"")[:2048]
    bas_strip = bas.lstrip()
    if bas_strip.startswith(b"%PDF-") or ct == "application/pdf" or url.lower().split("?", 1)[0].endswith(".pdf"):
        if bas_strip.startswith(b"%PDF-") or ct == "application/pdf":
            return "pdf"
    if ct in ("application/rss+xml", "application/atom+xml", "application/xml", "text/xml") or bas_strip.startswith((b"<?xml", b"<rss", b"<feed", b"<rdf:RDF")):
        return "rss"
    if ct in ("application/json", "text/json") or ct.endswith("+json") or bas_strip.startswith((b"{", b"[")):
        if b"<html" not in bas[:256].lower():
            return "json"
    if ct in ("text/html", "application/xhtml+xml") or re.search(rb"(?i)<!doctype html|<html\b|<head\b|<body\b", bas):
        return "html"
    if ct.startswith("text/") or not bas:
        return "text"
    # NUL veya yuksek kontrol bayti -> ikili veri
    if b"\x00" in bas:
        return "binary"
    return "text"


def duvar_mi(baslik: str, govde: str) -> bool:
    """Bos kabuk, giris duvari ve anti-bot dogrulama sayfalarini yakalar; kisa resmi duyurulari elemez."""
    b = re.sub(r"\s+", " ", str(baslik or "")).strip()
    g = re.sub(r"\s+", " ", str(govde or "")).strip()
    if not g:
        return True
    if len(g) < 80 and b and g.casefold() == b.casefold():
        return True
    if b and _DUVAR_BASLIK_RE.match(b):
        return True
    if _DUVAR_GOVDE_ONLY_RE.match(g) or _REDDIT_BLOK_RE.match(g):
        return True
    gk = g.casefold()
    if len(g) < 600 and any(iz in gk for iz in ("performing security verification", "cf-browser-verification", "attention required! | cloudflare", "just a moment...")):
        return True
    return False


def coz(veri: bytes, header_charset: Optional[str] = None) -> str:
    """BOM ve charset superset (iso-8859-1 -> cp1252, cp1254) ile guvenli metin cozer."""
    if veri.startswith(b"\xef\xbb\xbf"):
        return veri[3:].decode("utf-8", "replace")
    if veri.startswith((b"\xff\xfe", b"\xfe\xff")):
        return veri.decode("utf-16", "replace")
    m = re.search(rb"(?:encoding|charset)=[\"']?([\w\-]+)", veri[:3000])
    adaylar = []
    for k in (m[1].decode("ascii", "ignore") if m else None, header_charset, "utf-8", "cp1254", "cp1252"):
        if not k:
            continue
        kl = k.lower()
        # Turkce cp1254, latin-1/iso-8859-1 ust kumesi olarak cp1252/cp1254 dener
        if kl in ("iso-8859-1", "iso8859-1", "latin-1", "latin1"):
            adaylar.extend(["utf-8", "cp1254", "cp1252"])
        else:
            adaylar.append(k)
    for k in dict.fromkeys(adaylar):
        try:
            return veri.decode(k)
        except (LookupError, UnicodeDecodeError):
            continue
    return veri.decode("utf-8", "replace")


def _ac(veri: bytes, content_encoding: str, max_bayt: int) -> bytes:
    """Gzip/deflate bombalarina karsi sinirli acma yapar."""
    enc = (content_encoding or "").lower()
    if enc == "gzip" or veri[:2] == b"\x1f\x8b":
        import io
        with gzip.GzipFile(fileobj=io.BytesIO(veri)) as gf:
            out = gf.read(max_bayt + 1)
    elif enc == "deflate":
        dec = zlib.decompressobj()
        out = dec.decompress(veri, max_bayt + 1)
    else:
        out = veri
    if len(out) > max_bayt:
        raise AgHatasi(TOO_LARGE, f"Acilmis icerik {max_bayt} bayt sinirini asti")
    return out


def metin_kes(metin: str, limit: int = 12000, mod: str = "onizleme") -> str:
    """onizleme: bas %40 / orta %30 / son %30 ornekleme. kanit: kapsam korunur."""
    if mod == "kanit" or len(metin) <= limit:
        return metin
    if limit < 60:
        return metin[:limit]
    ayrac = "\n[...] \n"
    kalan = max(0, limit - len(ayrac) * 2)
    b = int(kalan * 0.4)
    o = int(kalan * 0.3)
    s = kalan - b - o
    orta_bas = max(b, (len(metin) - o) // 2)
    return metin[:b] + ayrac + metin[orta_bas:orta_bas + o] + ayrac + metin[-s:]


def retry_after_saniye(deger: Optional[str], *, simdi: Optional[float] = None, ust: float = MAX_BEKLE_SN) -> float:
    """Retry-After basligini (saniye veya HTTP-date) sinirli saniyeye cevirir."""
    if not deger:
        return 0.0
    ham = str(deger).strip()
    if ham.isdigit():
        return min(ust, max(0.0, float(int(ham))))
    try:
        dt = email.utils.parsedate_to_datetime(ham)
        ts = dt.timestamp()
        ref = time.time() if simdi is None else simdi
        return min(ust, max(0.0, ts - ref))
    except (TypeError, ValueError, OverflowError):
        return 0.0


class _Yonlendirmesiz(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _varsayilan_opener(req, timeout):
    ctx = ssl.create_default_context()
    opener = urllib.request.build_opener(_Yonlendirmesiz(), urllib.request.HTTPSHandler(context=ctx))
    return opener.open(req, timeout=timeout)


class AgIstemci:
    """Alan basina eszamanlilik kilidi, Retry-After hafizasi ve sinirli bayt okuyan ortak istemci."""

    def __init__(
        self,
        *,
        max_bayt: int = MAX_BAYT,
        izinli_alanlar: Optional[Iterable[str]] = None,
        opener: Optional[Callable] = None,
        cozumleyici: Optional[Callable[[str, int], list[str]]] = None,
        saat: Callable[[], float] = time.time,
        uyku: Callable[[float], None] = time.sleep,
        guvenli_cikis_hazir: bool = True,
    ):
        self.max_bayt = max_bayt
        self.izinli_alanlar = tuple(izinli_alanlar) if izinli_alanlar is not None else None
        self._opener = opener
        self._cozumleyici = cozumleyici
        self._saat = saat
        self._uyku = uyku
        self._guvenli_cikis_hazir = guvenli_cikis_hazir
        self._kilitler_kilidi = threading.Lock()
        self._host_kilit: dict[str, threading.Lock] = {}
        self._bekleme_sonu: dict[str, float] = {}

    def _host_kilidi(self, host: str) -> threading.Lock:
        with self._kilitler_kilidi:
            return self._host_kilit.setdefault(host, threading.Lock())

    def bekleme_kalan(self, url: str) -> float:
        host = (urllib.parse.urlsplit(url).hostname or "").lower()
        son = self._bekleme_sonu.get(host, 0.0)
        return max(0.0, son - self._saat())

    def al(self, url: str, timeout: float = 20.0, data: Optional[bytes] = None, headers: Optional[dict] = None) -> dict:
        """URL'yi guvenli sekilde indirir: {url, durum, tur, content_type, bayt, metin}."""
        if not self._guvenli_cikis_hazir:
            raise AgHatasi(UNSAFE_URL, "Guvenli cikis denetimi hazir degil; adaptor kapali")
        aktif_url = urllib.parse.quote(str(url), safe=":/?&=%#+,;@!()*'~$[]|")
        basliklar = {
            "User-Agent": VARSAYILAN_UA,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,application/json;q=0.8,*/*;q=0.7",
            "Accept-Language": "de-DE,de;q=0.9,tr-TR,tr;q=0.8,en;q=0.7",
            "Accept-Encoding": "gzip, deflate",
        }
        if headers:
            basliklar.update(headers)
        cozucu = self._cozumleyici if self._cozumleyici is not None else (_dns_coz if self._opener is None else None)
        acici = self._opener or urllib.request.urlopen

        for _ in range(MAX_YONLENDIRME + 1):
            aktif_url = guvenli_url_dogrula(aktif_url, izinli_alanlar=self.izinli_alanlar, cozumleyici=cozucu)
            host = (urllib.parse.urlsplit(aktif_url).hostname or "").lower()
            kalan_bekleme = self._bekleme_sonu.get(host, 0.0) - self._saat()
            if kalan_bekleme > 0:
                raise AgHatasi(RATE_LIMITED, f"{host} icin bekleme suresi dolmadi", durum=429, bekle_sn=kalan_bekleme)
            with self._host_kilidi(host):
                for deneme in range(2):
                    req = urllib.request.Request(aktif_url, data=data, headers=basliklar)
                    try:
                        with acici(req, timeout=timeout) as resp:
                            durum = getattr(resp, "status", None) or getattr(resp, "code", 200)
                            if durum in (301, 302, 303, 307, 308):
                                loc = resp.headers.get("Location")
                                if not loc:
                                    raise AgHatasi(UPSTREAM_BROKEN, "Yonlendirme Location basligi eksik", durum=durum)
                                aktif_url = urllib.parse.urljoin(aktif_url, loc)
                                data = None
                                break
                            ham = resp.read(self.max_bayt + 1)
                            if len(ham) > self.max_bayt:
                                raise AgHatasi(TOO_LARGE, f"Yanit {self.max_bayt} bayt sinirini asti", durum=durum)
                            enc = resp.headers.get("Content-Encoding", "") if resp.headers else ""
                            ct = resp.headers.get("Content-Type", "") if resp.headers else ""
                            charset = resp.headers.get_content_charset() if hasattr(resp.headers, "get_content_charset") else None
                            bayt = _ac(ham, enc, self.max_bayt)
                            tur = tur_belirle(ct, bayt, aktif_url)
                            metin = "" if tur in ("pdf", "binary") else coz(bayt, charset)
                            return {"url": getattr(resp, "geturl", lambda: aktif_url)(), "durum": durum, "tur": tur, "content_type": ct, "bayt": bayt, "metin": metin}
                    except urllib.error.HTTPError as exc:
                        kod = exc.code
                        if kod in (301, 302, 303, 307, 308) and exc.headers and exc.headers.get("Location"):
                            aktif_url = urllib.parse.urljoin(aktif_url, exc.headers.get("Location"))
                            data = None
                            break
                        if kod in (404, 410):
                            raise AgHatasi(NOT_FOUND, f"HTTP Error {kod}: {exc.reason}", durum=kod) from None
                        if kod == 401:
                            raise AgHatasi(NEED_LOGIN, f"HTTP Error 401: {exc.reason}", durum=401) from None
                        if kod == 403:
                            raise AgHatasi(PLATFORM_BLOCKED, f"HTTP Error 403: {exc.reason}", durum=403) from None
                        if kod == 429:
                            bekle = retry_after_saniye(exc.headers.get("Retry-After") if exc.headers else None, simdi=self._saat())
                            self._bekleme_sonu[host] = self._saat() + (bekle or MAX_BEKLE_SN)
                            raise AgHatasi(RATE_LIMITED, f"HTTP Error 429: {exc.reason}", durum=429, bekle_sn=bekle) from None
                        if kod >= 500 and deneme == 0:
                            bekle = retry_after_saniye(exc.headers.get("Retry-After") if exc.headers else None, simdi=self._saat(), ust=2.0)
                            if bekle > 0:
                                self._uyku(bekle)
                            continue
                        raise AgHatasi(UPSTREAM_BROKEN, f"HTTP Error {kod}: {exc.reason}", durum=kod) from None
                    except (TimeoutError, socket.timeout):
                        if deneme == 0:
                            continue
                        raise AgHatasi(TIMEOUT, f"Zaman asimi ({timeout}s)") from None
                    except AgHatasi:
                        raise
                    except ssl.SSLCertVerificationError as exc:
                        raise AgHatasi(UPSTREAM_BROKEN, f"TLS dogrulama hatasi: {exc}") from None
                    except Exception as exc:
                        if deneme == 0:
                            continue
                        raise AgHatasi(UPSTREAM_BROKEN, f"{type(exc).__name__}: {exc}") from None
                else:
                    continue
                # break -> redirect loop
                continue
        raise AgHatasi(UPSTREAM_BROKEN, "Cok fazla yonlendirme")

    def metin_al(self, url: str, timeout: float = 20.0, data: Optional[bytes] = None, headers: Optional[dict] = None) -> str:
        sonuc = self.al(url, timeout=timeout, data=data, headers=headers)
        if sonuc["tur"] == "pdf":
            raise AgHatasi(PDF_BINARY, f"PDF ikili icerik; HTML cozumu durduruldu ({len(sonuc['bayt'])} bayt)", durum=sonuc["durum"])
        if sonuc["tur"] == "binary":
            raise AgHatasi(UPSTREAM_BROKEN, "Bilinmeyen ikili icerik", durum=sonuc["durum"])
        return sonuc["metin"]


VARSAYILAN_ISTEMCI = AgIstemci()
