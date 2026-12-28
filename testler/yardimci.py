"""Ortak test yardimcilari: sabit saat, gecici calisma alani, ag/git engelleyiciler ve sentetik veri uretici.

Hicbir test gercek aga, gercek depoya, gercek saate veya kullanici sirlarina dokunmaz.
"""
import contextlib
import copy
import gzip
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from collections import defaultdict
from datetime import datetime
from unittest import mock
from zoneinfo import ZoneInfo

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARAC = os.path.join(KOK, "araclar")
if ARAC not in sys.path:
    sys.path.insert(0, ARAC)

BERLIN = ZoneInfo("Europe/Berlin")
SABIT_TARIH = "2026-12-28"
SABIT_AN = datetime(2026, 12, 28, 7, 30, 0, tzinfo=BERLIN)
SABIT_SAAT = "08:00"


@contextlib.contextmanager
def gecici_calisma():
    """Gecici bir dizine gecer ve is bitince temizler."""
    eski = os.getcwd()
    dizin = tempfile.mkdtemp(prefix="tdb-test-")
    try:
        os.chdir(dizin)
        yield dizin
    finally:
        os.chdir(eski)
        shutil.rmtree(dizin, ignore_errors=True)


@contextlib.contextmanager
def ag_engelle():
    """Test sirasinda gercek ag cagrisini aninda hata olarak yakalar."""
    def yasak(*args, **kwargs):
        raise AssertionError(f"Test sirasinda gercek ag cagrisi yasak: {args[:1]}")
    with mock.patch.object(urllib.request, "urlopen", side_effect=yasak):
        yield


@contextlib.contextmanager
def dis_komut_engelle(izinli=()):
    """Izin verilmeyen subprocess cagrilarini engeller."""
    gercek = subprocess.run

    def kontrollu(cmd, *args, **kwargs):
        ilk = cmd[0] if isinstance(cmd, (list, tuple)) and cmd else str(cmd)
        if ilk in izinli:
            return gercek(cmd, *args, **kwargs)
        raise AssertionError(f"Test sirasinda dis komut yasak: {cmd}")

    with mock.patch.object(subprocess, "run", side_effect=kontrollu):
        yield


@contextlib.contextmanager
def sabit_saat(an=SABIT_AN):
    """brifing.simdi, topla.NOW ve denetim/topla datetime.now kullanimlarini sabitler."""
    import brifing as B
    import denetim as N
    import topla as T
    from datetime import timezone as Z

    class SabitDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return an.astimezone(tz) if tz else an.replace(tzinfo=None)

    with (
        mock.patch.object(B, "simdi", return_value=an),
        mock.patch.object(T, "NOW", an.astimezone(Z.utc)),
        mock.patch.object(T, "D", SabitDatetime),
        mock.patch.object(N, "datetime", SabitDatetime),
    ):
        yield an


def temel_piyasa(tarih=SABIT_TARIH, saat="07:20"):
    """Temel piyasa ve makro sentetik verisi (tamamen uydurma test rakamlari)."""
    seri = [100 + i * 0.2 for i in range(24)]
    ay_seri = [2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.4, 2.3, 2.2, 2.1, 2.0, 2.2, 2.1]
    satir = {
        "Altin_vadeli_1g": dict(tarih=tarih, saat=saat, deger=118.42, birim="EUR", gun=0.52, hafta=1.10, ay=2.30, seri=seri),
        "EURUSD": dict(tarih=tarih, saat=saat, deger=1.0845, birim="USD", gun=-0.12, hafta=0.35, ay=-0.45, seri=seri),
        "EURTRY": dict(tarih=tarih, saat=saat, deger=42.1520, birim="TRY", gun=0.18, hafta=0.84, ay=2.12, seri=seri),
        "USDTRY": dict(tarih=tarih, saat=saat, deger=38.8675, birim="TRY", gun=0.30, hafta=0.49, ay=2.58, seri=seri),
        "MSCI_World": dict(tarih=tarih, saat=saat, deger=3812.40, birim="USD", gun=0.22, hafta=-0.30, ay=1.80, seri=seri),
        "Nasdaq100": dict(tarih=tarih, saat=saat, deger=21450.10, birim="puan", gun=0.41, hafta=1.25, ay=3.10, seri=seri),
        "DAX40": dict(tarih=tarih, saat=saat, deger=20112.55, birim="puan", gun=-0.08, hafta=0.60, ay=1.40, seri=seri),
        "BIST100_USD": dict(tarih=tarih, saat=saat, deger=276.30, birim="USD", gun=0.65, hafta=1.05, ay=-0.90, seri=seri),
        "AI_UCITS": dict(tarih=tarih, saat="", deger=2450, birim="Mio EUR", gun=0.31, hafta=0.80, ay=2.05, seri=seri, fon={"XAIX": 1200, "AIAI": 600, "GOAI": 400, "WTAI": 250}),
        "CDS_TR": dict(tarih=tarih, saat=saat, deger=254.0, birim="bp", gun=-1.20, hafta=-2.40, ay=-5.10, seri=seri),
        "ifo_DE": dict(aylik=1, donem="2026-12", deger=86.4, onceki=85.8, yil_once=87.1, seri=ay_seri, birim="", kaynak="ifo"),
        "TUFE_DE": dict(aylik=1, donem="2026-12", deger=2.1, onceki=2.2, yil_once=2.4, seri=ay_seri, birim="%", kaynak="Destatis, Bundesbank"),
        "TUFE_TR": dict(aylik=1, donem="2026-12", deger=31.4, onceki=32.8, yil_once=44.2, seri=ay_seri, birim="%", kaynak="Eurostat"),
    }
    return dict(
        alindi=f"{tarih}T{saat}",
        satir=satir,
        lablar=[dict(lab="OpenAI", tarih=tarih, baslik="Test Model Update Released", url="https://openai.example/blog/model", tur="duyuru", yeni=True)],
        hn=[dict(id="90001", baslik="Open Source Compiler Release 2.0", url="https://compiler.example/v2", konusma="https://news.ycombinator.com/item?id=90001", puan=312, yorum=128, tarih=f"{tarih} 06:00", benzer=[])],
        olaylar=[dict(masa="DE", ad="Tagesschau", adres="https://tagesschau.example/bilet-karari", zaman=f"{tarih} 06:30", yayin=4, kurum=1, ilgi=0, baslik="Aylık toplu taşıma bileti fiyatı güncellendi", basliklar=["Aylık toplu taşıma bileti fiyatı güncellendi", "Monatsticket Preis angepasst"], url=["https://tagesschau.example/bilet-karari", "https://dw.example/ticket-preis"])],
        github=[dict(repo="ornek/cli-arac", dil="Python", yildiz=4200, bugun=380, konu="Yerel belgeleri aramak için hızlı araç", url="https://github.com/ornek/cli-arac")],
    )


def ornek_haber(hid, bolum, yer="almanya", mix="tr", url=None, ikinci_url=None, **ek):
    """Tek bir gecerli sentetik haber olusturur (3 dil, 25+ sozcuk, cizgisiz)."""
    u1 = url or f"https://kaynak-a.example/{hid}"
    kaynak = [["Kaynak A", u1]]
    if ikinci_url:
        kaynak.append(["Kaynak B", ikinci_url])
    elif bolum == "kriz":
        kaynak.append(["Kaynak B", f"https://kaynak-b.example/{hid}"])
    tr_bas = f"Örnek {hid} gelişmesiyle ilgili resmî açıklama bugün sabah saatlerinde kamuoyuyla paylaşıldı ve yeni düzenleme netleşti."
    tr_dev = "Yetkililer değişikliğin 150 bin kişiyi doğrudan etkilediğini, başvuru sürecinin 14 gün içinde açılacağını ve ayrıntıların kendi sayfalarında yayımlandığını belirtti. Kapsam dışındaki gruplar için mevcut şartlar aynı şekilde geçerliliğini koruyacak."
    de_bas = f"Zur Entwicklung {hid} wurde heute Morgen eine offizielle Mitteilung veröffentlicht und die neue Regelung im Detail erläutert."
    de_dev = "Die Behörde teilte mit, dass die Änderung 150.000 Personen direkt betrifft und die Antragstellung innerhalb von 14 Tagen startet. Für ausgeschlossene Gruppen bleiben die bisherigen Bedingungen unverändert bestehen."
    en_bas = f"An official notice regarding development {hid} was published this morning and clarified the full scope of the new measure."
    en_dev = "Authorities stated that the change directly affects 150,000 people and that applications open within 14 days via their official portal. Existing rules remain unchanged for groups outside the scope."
    h = dict(
        id=hid,
        bolum=bolum,
        yer=yer,
        mix=mix,
        tr=[tr_bas] if bolum == "kisa" else [tr_bas, tr_dev],
        de=[de_bas] if bolum == "kisa" else [de_bas, de_dev],
        en=[en_bas] if bolum == "kisa" else [en_bas, en_dev],
        kaynak=kaynak,
    )
    if bolum == "kisa":
        h["tr"] = [f"Örnek {hid} için yapılan kısa duyuruda hizmetin sabah saatlerinde yeniden devreye alındığı ve ücretlerin değişmediği açıklandı."]
        h["de"] = [f"In einer kurzen Mitteilung zu {hid} wurde erklärt, dass der Dienst wieder läuft und die Preise unverändert bleiben."]
        h["en"] = [f"A brief notice on {hid} confirmed that the service resumed this morning and prices remain unchanged."]
    elif bolum in ("takvim", "hafta", "ay"):
        h["tarih"] = ek.pop("tarih", SABIT_TARIH)
    elif bolum == "github":
        h.update(repo=ek.pop("repo", "ornek/cli-arac"), dil="Python", yildiz=4200, bugun=380)
    elif bolum == "ekran":
        h.update(rozet=ek.pop("rozet", "film"), ad=ek.pop("ad", "Örnek Film"), yil=2026, yer="Netflix", tur=["dram", "Drama", "drama"], puan=7.8)
    h.update(ek)
    return h


def sentetik_veri(tarih=SABIT_TARIH):
    """00.2 gereksinimlerini karsilayan eksiksiz kucuk ozgun test paketi:
    kriz, hayat, kisa, hafta, takvim, ai, lab, hn, ekran, piyasa, grafik ve eksik opsiyonel alan."""
    gorsel = {
        "tip": "degisim",
        "baslik": ["Aylık bilet fiyatı", "Monatsticketpreis", "Monthly ticket price"],
        "birim": "€",
        "sutun": [["2026", "2026", "2026"], ["2027", "2027", "2027"]],
        "satir": [{"ad": ["Yetişkin", "Erwachsene", "Adult"], "once": 58, "simdi": 63}],
    }
    haberler = [
        ornek_haber("kriz-1", "kriz", yer="almanya", rozet="uyari", onem=1, gorsel=gorsel,
                    url="https://tagesschau.example/bilet-karari", ikinci_url="https://dw.example/ticket-preis"),
        ornek_haber("hayat-1", "hayat", yer="turkiye", rozet="odeme", onem=1),
        ornek_haber("kisa-1", "kisa", yer="dunya"),
        ornek_haber("hafta-1", "hafta", yer="almanya", tarih=tarih),
        ornek_haber("takvim-1", "takvim", yer="avrupa", tarih=tarih, rozet="bilgi"),
        ornek_haber("ai-1", "ai", yer="ai", rozet="aiolcum"),
        ornek_haber("gh-1", "github", yer="teknoloji", repo="ornek/cli-arac"),
        ornek_haber("ekran-f1", "ekran", yer="dunya", rozet="film", ad="Kuzey Rüzgarı"),
        ornek_haber("ekran-d1", "ekran", yer="dunya", rozet="dizi", ad="Gece Treni"),
        # Eksik opsiyonel alan ornegi (rozet, onem, gorsel, yer yok)
        {
            "id": "eksik-opt-1",
            "bolum": "dunya",
            "mix": "en",
            "tr": [
                "Ülkeler arası elektrik hattı için yeni test aşaması bugün başladı ve ilk ölçümler olumlu çıktı.",
                "Proje ortakları hattın tam kapasiteye bahar aylarında ulaşacağını ve bakım penceresinin önceden duyurulacağını belirtti.",
            ],
            "de": [
                "Die neue Testphase für die grenzüberschreitende Stromleitung startete heute und brachte erste positive Messwerte.",
                "Die Projektpartner teilten mit, dass die volle Kapazität im Frühjahr erreicht wird und Wartungszeiten vorab angekündigt werden.",
            ],
            "en": [
                "A new testing phase for the cross border power line started today and delivered positive initial readings.",
                "Project partners said full capacity will be reached in spring and maintenance windows will be announced in advance.",
            ],
            "kaynak": [["Grid News", "https://grid.example/line-test"]],
        },
    ]
    icerik = {
        "tarih": tarih,
        "saat": SABIT_SAAT,
        "ozet": [
            {"haber": "kriz-1", "etiket": ["Almanya", "Deutschland", "Germany"], "metin": ["Aylık bilet fiyatı ve başvuru kuralları güncellendi.", "Preis und Regeln des Monatstickets wurden angepasst.", "Monthly ticket price and rules were updated."]},
            {"haber": "hayat-1", "etiket": ["Türkiye", "Türkei", "Türkiye"], "metin": ["Ödeme sürecinde yeni takvim bugün açıklandı.", "Der neue Zeitplan für Zahlungen wurde veröffentlicht.", "The new payment schedule was published today."]},
        ],
        "haberler": haberler,
        "ai": [
            {"rol": ["Genel", "Allgemein", "General"], "model": "Model Alpha", "puan": 92, "metin": ["Sentetik test puanı, 92 / 100.", "Synthetischer Testwert, 92 / 100.", "Synthetic score, 92 / 100."]},
        ],
        "lab": [
            {"lab": "OpenAI", "tarih": tarih, "url": "https://openai.example/blog/model",
             "tr": "OpenAI test ortamı için yeni sürüm notlarını yayımladı ve gecikme süresinin kısaldığını bildirdi.",
             "de": "OpenAI veröffentlichte neue Versionshinweise für die Testumgebung und meldete geringere Latenzzeiten.",
             "en": "OpenAI published new release notes for the test environment and reported lower latency figures."}
        ],
        "hn": [
            {"id": "90001", "url": "https://compiler.example/v2",
             "tr": "Açık kaynak derleyici sürüm 2.0 bellek kullanımını düşürerek geliştirici topluluğunda geniş yankı buldu.",
             "de": "Der Open Source Compiler 2.0 senkt den Speicherverbrauch und stößt in der Entwicklercommunity auf breite Resonanz.",
             "en": "The open source compiler version 2.0 lowers memory use and drew broad discussion across developers."}
        ],
        "manset": [],
        "dosya": [],
        "disarida": [],
    }
    kanit = defaultdict(list)
    for h in haberler:
        for _, u in h["kaynak"]:
            kanit[h["id"]].append((u, "official notice 150000 14 days"))
    kanit["lab:model"].append(("https://openai.example/blog/model", "new release notes lower latency"))
    kanit["hn:90001"].append(("https://compiler.example/v2", "compiler version 2.0 lowers memory"))
    piyasa = temel_piyasa(tarih=tarih)
    return icerik, piyasa, kanit


def kisa_sayi_varyanti(uygun_adet, tarih=SABIT_TARIH):
    """Kisa sayi esigi (9 vs 10 madde) testi icin uygun madde sayisi belirlenmis veri."""
    haberler = [ornek_haber("kriz-1", "kriz", yer="almanya", onem=1)]
    for i in range(1, uygun_adet):
        haberler.append(ornek_haber(f"hayat-{i}", "hayat", yer="turkiye"))
    I = {
        "tarih": tarih,
        "saat": SABIT_SAAT,
        "ozet": [],
        "haberler": haberler,
        "dosya": [],
    }
    K = defaultdict(list)
    for h in haberler:
        for _, u in h["kaynak"]:
            K[h["id"]].append((u, "150000 14 days"))
    return I, temel_piyasa(tarih=tarih), K


def bozuk_tek_dilli_haber():
    """Sadece Turkce yazilmis, DE ve EN eksik bozuk girdi."""
    h = ornek_haber("bozuk-1", "hayat", yer="turkiye")
    h["de"] = []
    h["en"] = []
    return h


def iki_oturum_durum(dilim="2026-12-28-sabah"):
    """Iki farkli A/B oturum kaydi."""
    return (
        {"dilim": dilim, "hesap": "A", "oturum": "aaa11111", "asama": "yazim", "bas": "2026-12-28T07:00", "zaman": "2026-12-28T07:20"},
        {"dilim": dilim, "hesap": "B", "oturum": "bbb22222", "asama": "basladi", "bas": "2026-12-28T07:25", "zaman": "2026-12-28T07:25"},
    )


def html_boyutlari(html_metin):
    """HTML ve gzip boyutunu bayt olarak olcer."""
    raw = html_metin.encode("utf8")
    return len(raw), len(gzip.compress(raw, compresslevel=6))


def json_yaz(yol, veri):
    with open(yol, "w", encoding="utf8") as f:
        json.dump(veri, f, ensure_ascii=False)
