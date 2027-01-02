# Sistem Mimarisi ve Sıfırdan Yeniden Kurulum Rehberi (v7.1)

Bu belge, **The Daily Briefing** projesinin **bütün** çalışma düzenini, dosya ve dal haritasını, veri şemalarını, algoritmalarını, GitHub dışındaki zamanlanmış görev ayarlarını ve sıfırdan yeniden kurulum adımlarını tek yerde toplar. Amaç: **yalnız bu GitHub reposu verilen bir yapay zekâ veya geliştirici**, hiçbir gizli varsayıma gerek kalmadan tüm sistemi eksiksiz anlayıp yeniden kurabilsin.

> **Önemli ayrım:** Günlük haber üretiminde ajan bu dosyayı okumaz; yalnız `AGENTS.md` → `python3 araclar/brifing.py basla A|B` → gerekirse `The-Daily-Briefing.md` sırasını izler. Bu belge insan ve sistem mühendisliği/yeniden kurulum içindir.
>
> **Son doğrulama:** 28 Aralık 2026 (sürüm **6.9**; ölçümler `main` commit `aab9090` anındandır).

---

## 1. Proje Özeti ve Mevcut Durum (28 Aralık 2026)

| Özellik | Değer |
| --- | --- |
| Canlı yayın | `https://akifulutas.github.io/the-daily-briefing/` (GitHub Pages, `gh-pages` dalı, `/`) |
| Arşiv | `https://github.com/Akifulutas/the-daily-briefing/tree/gh-pages/archive` (**15 sayı**, `2026-12-22` – `2026-12-28 08:00`) |
| Repo görünürlüğü | Herkese açık (`private: false`), varsayılan dal `main` |
| Yayın saatleri | Her gün **08:00 ve 20:00** (`Europe/Berlin`, yaz/kış saati `zoneinfo` ile otomatik) |
| Görünüm | **Basic** (varsayılan: bölüm başı en önemli 3 madde, 1 film, 1 dizi, ilk 4 piyasa satırı) ve **Pro** (tam akış) |
| Dil | **Mix** (varsayılan: madde bazlı dil), **Türkçe**, **Deutsch**, **English**; çevrimdışı JSON gömülü |
| Dış bağımlılık | **Python 3 standart kitaplığı** (pip paketi yok, Linux/macOS/WSL gerekir: `fcntl.flock`), `git`, `gh` (yalnız Actions içinde Pages derlemesini tetiklemek için) |
| Üretilen HTML | Tek, bağımsız UTF-8 dosya; dış yazı tipi, CDN, görsel, betik ve izleyici yok |
| GitHub Secrets / Variables | **Yok.** Yalnız GitHub'ın yerleşik `GITHUB_TOKEN` (`github.token`) değeri kullanılır |
| Branch protection / Ruleset | **Yok.** |

### Ölçülmüş üretim süreleri (`taslak/sureler.tsv`)

İlk kurulum günü olan 24 Aralık 2026 akşamında tekrarlı deneme kayıtları (`10`–`206 dk`) yer alır. 25 Aralık akşamından itibaren düzenli üretim süreleri:

| Dilim | Hesap | Başlangıç | Bitiş (hazır) | Süre |
| --- | --- | --- | --- | --- |
| `2026-12-25-sabah` | A | 07:00 | 08:09 | 69 dk (`bitti`) |
| `2026-12-25-aksam` | A | 19:00 | 19:40 | 40 dk (`hazir`) |
| `2026-12-26-sabah` | A | 07:00 | 07:50 | 50 dk (`hazir`) |
| `2026-12-26-aksam` | A | 19:00 | 19:40 | 40 dk (`hazir`) |
| `2026-12-27-sabah` | A | 07:00 | 07:47 | 47 dk (`hazir`) |
| `2026-12-27-aksam` | A | 19:00 | 19:45 | 45 dk (`hazir`) |
| `2026-12-28-sabah` | A | 07:00 | 07:48 | 48 dk (`hazir`) |

### `2026-12-28` sabah toplama ve yayın anlık fotoğrafı

- `veri` dalı (`2026-12-28T08:09:18Z`): **3.432 aday**, **344 çoklu olay**, **662 ufuk olayı** / 581 günlük kaydı, **18 AI lab / 1 yeni duyuru**, **40 HN başlığı**, **13 GitHub deposu**, **16 film + 16 dizi**.
- Aynı koşudaki sorunlu akışlar (`topla_out.txt`): `PoliticoEU` (HTTP 403), `Nature` (HTTP 503), `finanzen.net` ikincil doğrulama (HTTP 403), ayrıca `KESIK` (24 saati kapsamayan): `DLF` (17 sa), `RP` (19 sa), `Engadget` (19 sa), `TrendsDE`/`TrendsTR`/`TrendsUS` (0–1 sa).
- `gh-pages/index.html`: `Briefing: 2026-12-28 08:00 Europe/Berlin`, boyut ~275 KB, `meta[name="sayi"]="2026-12-28T08:00"`.
- `taslak/icerik.json`: 91 haber maddesi (+ `lab`, `hn`, `manset`, `ai`, `ozet`, `disarida`). `taslak/dogrulama.json` (07:33 ara doğrulaması): `VAR: 226`, `ACILAMADI: 14`, `SAYI: 6`, `YOK: 1`.

---

## 2. Temel Mimari Kararlar ve Ortam Kısıtları

1. **Toplama ve doğrulama neden GitHub Actions'ta çalışır?**
   Antigravity kabuğunda dış HTTP bağlantıları kısıtlı/kapalı olabilir, ancak `git` çalışır. `araclar/topla.py` içindeki `ag()`, 4 sabit kaynağa (`tagesschau.de`, `feeds.bbci.co.uk`, `ecb.europa.eu`, `feeds.arstechnica.com`) paralel erişim dener:
   - Ağ açıksa `brifing.py basla` ve `denetle` toplamayı ve doğrulamayı yerelde yapar.
   - Ağ kapalıysa veriyi `veri` dalından alır, kanıt doğrulamasını `taslak` dalına push ederek `dogrula.yml` işine devreder ve sonucu `taslak/dogrulama.json` üzerinden bekler.
2. **Herkese açık repo gizlilik kuralı:**
   `main`, `veri`, `taslak` ve `gh-pages` dallarının tamamı herkese açıktır. Okuyucu profili (`The-Daily-Briefing.md`) yalnız seçim ölçütüdür; taslakta, aramada, commit mesajında veya `taslak/` dosyalarında kişisel bilgi yazılmaz. `topla.yml` ayrıca `OZETSIZ="1"` ayarlar; böylece `veri` dalında makale özet metinleri tutulmaz, yalnız başlık ve adres saklanır.
3. **Kota verimliliği:**
   RSS/API toplama, kaynak doğrulama, HTML/CSS/SVG/JS üretimi ve yayın saatini bekleme tamamen GitHub Actions ve Python araçlarına bırakılır. Antigravity ajanının kotası yalnız araştırma, sayfa okuma, seçim, doğrulama alıntısı ve üç dilli yazım için harcanır.
4. **Sıfır dış bağımlılık:**
   `araclar/` yalnız Python standart kitaplığı (`urllib`, `re`, `html`, `json`, `gzip`, `hashlib`, `math`, `decimal`, `fcntl`, `subprocess`, `concurrent.futures`, `zoneinfo`) kullanır. Şablon (`sablon/sablon.html`) dış kaynak çağrısı (`fetch`, CDN, font, izleyici) yapmaz; tek `fetch()` istisnası `gh-pages` üzerinde yeni yayın saatinde eski/önbellekteki sayfayı yenilemek için kendi `location.pathname` adresini kontrol eden küçük son `<script>` bloğudur (`archive/` veya `file://` üzerinde çalışmaz).
5. **İşletim sistemi:**
   `araclar/brifing.py` içindeki `kilit()`, `fcntl.flock` kullandığı için doğrudan Windows'ta çalışmaz; Linux, macOS veya WSL gerekir.

---

## 3. Dal ve Dosya Haritası

### Dallar

| Dal | Kim yazar | Yazım kuralı | İçerik |
| --- | --- | --- | --- |
| `main` | İnsan / sistem bakımı | Normal push | Talimat, araçlar, şablon, iş akışları, belgeler |
| `veri` | `topla.yml` | **Tek commit, `--force`** (geçmiş birikmez) | 16 toplama dosyası (`adaylar.tsv`, `ai_lablar.json`, `ai_lablar.txt`, `arsiv.tsv`, `basliklar.txt`, `ekran.json`, `github.json`, `hafta_ay.txt`, `hn.json`, `hn.txt`, `olay_gunlugu.tsv`, `olaylar.json`, `olaylar.txt`, `piyasa.json`, `topla_out.txt`, `zaman.txt`) |
| `taslak` | `brifing.py` ve `dogrula.yml` | Zorla yazma yok; 3 denemeli rebase/push | `taslak/` altında çalışma dosyaları + dal ilk açıldığı andaki repo kopyası (`.github/workflows/` dahil!) |
| `gh-pages` | `yayin.yml` (`saatinde`) veya gecikmede `brifing.py basla`/`yayinla`/`guncelle` | Zorla yazma yok; 4 deneme | `.nojekyll`, `index.html`, `archive/Briefing-YYYY-AA-GG-SSDD.html` (kısa sayı arşive girmez) |
| `erisim-denemesi` | Kullanılmıyor | Kalıntı dal | v6.0 (`4e0cef9`, 24 Aralık 2026) anlık kopyası; aktif sistem okumaz |

> **Workflow kopyası uyarısı:** `.github/workflows/*.yml` dosyaları `main` dalında değişirse aynı değişiklik `taslak` dalına da işlenmelidir, çünkü `taslak` üzerindeki push olayları GitHub tarafından `taslak` dalındaki workflow tanımıyla değerlendirilir. 28 Aralık 2026 itibarıyla `main` ve `taslak` dallarındaki üç workflow dosyası birebir aynıdır.

### `main` dalı dosya ağacı

```text
.
├── AGENTS.md                     # Bu repoyu açan her ajan için kısa giriş kuralı
├── README.md                     # Genel tanıtım, diyagram, saat tablosu
├── The-Daily-Briefing.md         # v7.0 günlük yayın ve editöryel üretim talimatı
├── .gitignore                    # calisma/, __pycache__/, *.pyc
├── .github/workflows/
│   ├── topla.yml                 # Saatte bir (17 * * * *) + main/taslak tetikli toplayıcı
│   ├── dogrula.yml               # taslak/icerik.json|kanit.tsv push tetikli doğrulayıcı
│   └── yayin.yml                 # taslak/durum.json push tetikli saatinde yayıncı
├── araclar/
│   ├── brifing.py                # 783 satır — CLI orkestratör, kilit, bekçi, yayın, iskelet
│   ├── topla.py                  # 866 satır — 187 akış, 18 AI lab, HN, GitHub, JustWatch, piyasa, makro
│   ├── denetim.py                # 590 satır — doğrulama (ağlı) ve kalite denetimi (ağsız)
│   └── uret.py                   # 813 satır — statik HTML, 20 grafik/harita, 4 dil, Basic/Pro
├── sablon/
│   ├── sablon.html               # 593 satır — CSS tasarım sistemi + çevrimdışı JS
│   ├── ornekler.json             # 24 örnek (22 görsel türü; harita için 3 çeşitleme)
│   └── dunya.json                # 756.420 bayt — Natural Earth 1:50m TopoJSON (241 ülke/bölge)
├── .github/workflows/test.yml    # Kod değişince testleri çalıştırır
├── testler/test_brifing.py       # Ağsız uçtan uca hat ve denetim testleri
└── docs/
    ├── SISTEM.md                 # Bu belge: tam teknik mimari ve sıfırdan kurulum
    ├── OPERASYON.md              # Kurulum, zamanlama, komutlar, sorun giderme özeti
    ├── TASARIM.md                # Tasarım kararları ve eski 4.6 sanat yönetimi arşivi
    ├── galeri.html               # 22 görsel türünün örnek veriyle üretilmiş galerisi
    └── onizleme.png              # README masaüstü ve telefon önizleme görseli
```

### `taslak` dalındaki `taslak/` klasörü

- `icerik.json` — ajanın yazdığı sayı içeriği
- `kanit.tsv` — kaynağından birebir alınmış kanıt alıntıları
- `durum.json` — aktif oturum/aşama kilidi
- `hazir.html` — yayın saati gelmeden üretilmiş son tam HTML yedeği
- `dogrulama.json` — `dogrula.yml` tarafından üretilen doğrulama sonucu
- `ekran_son.json` — son tamamlanan sayıdan ≥3 film ve ≥3 dizi içeren yedek liste
- `sureler.tsv` — gerçek üretim süresi günlüğü (`dilim`, `hesap`, `bas`, `bitis`, `sure`, `asama`)

### Yerel `calisma/` klasörü (`.gitignore` içinde)

- `depo/` — ana çalışma ağacına dokunmadan `veri`, `taslak`, `gh-pages` dallarını yöneten ayrı klon (`--depth 30 --no-single-branch`)
- `agac-taslak/`, `agac-yayin/` — `git worktree` ile geçici push ağaçları
- `.kilit` — `fcntl.flock` kilit dosyası
- `dilim.txt` — aktif dilim (`YYYY-AA-GG-sabah|aksam`); değişince `depo` dışındaki her şey silinir
- `sayfalar/<sha1[:12]>.txt` — `brifing.py sayfa URL...` ile kaydedilmiş makale metinleri (ağ engelli sitelerde `dogrula()` yedeği)
- `Briefing-YYYY-AA-GG-SSDD.html`, `son.html`, `hazir.html` ve `veri` dalından çekilen 16 dosya

---

## 4. Ortam Değişkenleri

| Değişken | Kullanan | Varsayılan / Anlamı |
| --- | --- | --- |
| `BRIFING_CALISMA` | `brifing.py` | `<repo>/calisma`. Actions içinde `$GITHUB_WORKSPACE/calisma` veya `taslak-agaci/taslak` |
| `BRIFING_REPO` | `brifing.py`, `topla.py` | `git remote get-url origin` yoksa `https://github.com/Akifulutas/the-daily-briefing`. `yayin.yml` içinde token'lı HTTPS URL |
| `OZETSIZ` | `topla.py` | Ayarlıysa (`"1"`) `adaylar.tsv` ve `arsiv.tsv` içine RSS özet metni (`OZ=0`) yazılmaz; yoksa 160 karakter yazılır |
| `TZ` | Actions işleri | `Europe/Berlin` |
| `GH_TOKEN` | `yayin.yml` | `${{ github.token }}` (`gh api -X POST .../pages/builds` için) |
| `GITHUB_REPOSITORY` | `brifing.py canli` | `owner/repo` biçimi; canlı Pages URL'ini kurmak için |
| `GITHUB_OUTPUT` | `brifing.py saatinde` | `sayi=YYYY-AA-GGTSS:DD` çıktısını `yayin.yml` sonraki adımına aktarır |

---

## 5. Modül Modül ve İşlev İşlev Teknik Döküm

### 5.1 `araclar/brifing.py`

**Sabitler:**
- `TASLAK = ("icerik.json", "kanit.tsv", "durum.json", "hazir.html")`
- `SURE = 15` (dk — bu süre kayıt gelmezse diğer hesap devralır)
- `SAAT = {"sabah": 8, "aksam": 20}` (`Europe/Berlin`; `hour < 14` → `sabah`, aksi → `aksam`)
- `ERKEN = 120` (dk — yayına 2 saatten çok varsa `basla` çıkış kodu `12` ile durur)
- `PAY = 45` (sn — GitHub Pages derleme payı; saatten 45 sn önce `gh-pages`'e yazılır)
- `HAZIRLIK = 300` (sn — `saatinde` yayından 5 dk önce piyasayı tazeler)
- `ARA_EN_AZ = 10` (kısa sayı için gereken en az doğrulanmış madde)

**Komutlar ve çıkış kodları:**

| Komut | Çıkış kodu | İşlev |
| --- | --- | --- |
| `basla [A\|B] [erken]` | `0` çalış, `10` yayın var/hazır, `11` başka oturum çalışıyor, `12` erken, `3` `veri` yok | `depo()` → `yayinlandi()` → `hazir` kontrolü (saat >5 dk geçtiyse ve Actions çalışmadıysa `hazir.html`'i doğrudan yayımlar) → `mesgul()` → `ERKEN` kontrolü → dilim temizliği → önceki oturumdan devir (`icerik.json`+`kanit.tsv`) → `gonder()` kilidi → `ag()` açıksa `_yerel()`, değilse `_veri_bekle(40 dk, en çok 5 dk)` ve `veri` dalını çekme → arka planda `bekci` başlatma (`start_new_session=True`) |
| `bekci` | (arka plan) | Her **120 sn**'de bir `icerik.json`/`kanit.tsv` değiştiyse ve JSON geçerliyse, `kilit(bekle=False)` alıp `Taslak: <dilim> kendiliginden [skip ci]` commit'iyle `taslak` dalına yedekler. `[skip ci]`, 2 dakikalık yedeklerin gereksiz Actions koşusu başlatmasını engeller |
| `sayfa URL ...` | `0` | `topla.sayfa()` çağrısı; makale metinlerini `calisma/sayfalar/<sha1[:12]>.txt` içine kaydeder |
| `kaydet [ASAMA]` | `0` | JSON geçerliyse `taslak` dalına `[skip ci]` olmadan yazar; `dogrula.yml` veya `yayin.yml` tetiklenebilir |
| `denetle` | `0` temiz, `1` HATA var | `tazele()` → `_sonuc(bekle=8 dk)` (imza eşleşmiyorsa `kaydet("denetim")` yapıp her 20 sn'de `taslak/dogrulama.json` bekler) → `denetim.denetle()` |
| `uret` | `0` | Yalnız yerelde `Briefing-YYYY-AA-GG-SSDD.html` üretir |
| `yayinla` | `0`, `10`, `1`, `4` eksik bölüm var | Önce `denetle()`; HATA varsa durur. Yayına >90 sn varsa `hazir.html` üretir, `asama="hazir"` ile `taslak` dalına koyar (8 dk'dan çok varsa eksik bölümler için hatırlatır). ≤90 sn ise hemen `gh-pages`'e basar (`asama="bitti"`) |
| `guncelle` | `0`, `1` | Mevcut dilimde yayımlanmış tam sayıyı aynı saatle yeniden yazar (`yeniden=True`) |
| `iskelet github\|ekran\|kisa [adet]` | `0` | `github.json`, `ekran.json` veya işlenmemiş ≥3 yayınlı `olaylar.json` olaylarından hazır JSON + `kanit.tsv` satırı üretir. `TUR` sözlüğü 19 JustWatch Almanca türünü `(tr, de, en)` üçlüsüne çevirir |
| `ornek [tip ...]` | `0` | `sablon/ornekler.json` içindeki örnekleri listeler veya seçilen türün JSON'unu basar |
| `galeri` | `0` | `sablon/ornekler.json`'daki tüm görselleri `kaynak` alanını soyarak `docs/galeri.html` olarak üretir |
| `topla` | `0` | `topla.calistir()` (Actions için) |
| `dogrula` | `0` | `denetim.dogrula()` çalıştırır ve `dogrulama.json` yazar (Actions için) |
| `saatinde` | `0` | Actions `yayin.yml`: T-300 sn'ye kadar uyur, sonra `PAY+5` sn kalana kadar 20 sn'lik döngüde `taslak` dalını izler. `_son_piyasa()` ile piyasa verisini tazeler (%8'den büyük ani sıçramada eski değeri korur). `tam` (`asama=="hazir"`) değilse `_kisa_sayi()` ile her maddeyi tek tek doğrulayıp ≥10 doğrulanmış madde + ≥1 `kriz` varsa kısa sayı üretir (`ara=True`). Saat-45 sn'de `gh-pages`'e yazar ve `GITHUB_OUTPUT` içine `sayi=` verir |
| `canli SAYI` | `0` / `1` | 60 × 5 sn boyunca canlı Pages URL'ini `?s=<epoch>` ile yoklayıp `name="sayi" content="SAYI"` arar |

**Not:** `brifing.py` satır 253'te `json_ok` listesi oluşturulur ama kullanılmaz; işlevi yalnız `id`, `bolum`, `tr`, `de`, `en`, `kaynak` alanlarının varlığını doğrulamaktır.

---

### 5.2 `araclar/topla.py`

**Haber akışları (`F`):** Toplam **187 akış satırı**, **186 benzersiz akış adı** (aynı akış iki masada yer alabilir), **158 benzersiz `sahip` yayın grubu**, **15 masa** (2 Ocak 2027). Yeni akış eklemeden önce `Testler` iş akışını elle başlat: `brifing.py akislar` her satırı GitHub'dan dener.

| Masa | Akış sayısı | Akışlar |
| --- | --- | --- |
| `DE` | 19 | Tagesschau, DLF, ZDFheute, Spiegel, Zeit, FAZ, SZ, taz, Welt, ntv, LTO, Netzpolitik, Volksverpetzer, Bundestag-hib, Bundesrat, Bundesregierung, BMAS, BGBl, Bundesregierung-Mastodon |
| `HAK` | 4 | Stiftung-Warentest, vzbv, ingenieur.de, Caschys-Blog |
| `NRW` | 12 | WDR, WDR-Rheinland, WDR-Landespolitik, Tagesschau-NRW, Aachener-Zeitung, Euregio-Aktuell, AachenerKinder, StudierendenwerkAC, KSTA, RP, General-Anzeiger, DWD-Uyari |
| `DUNYA` | 24 | BBC, Guardian, NYT, NPR, AlJazeera, France24, DW, SCMP, JapanTimes, KyivIndependent, Euractiv, EUobserver, PBS, CBC, CNA, ABC-AU, Africanews, MercoPress, LeMonde-EN, ElPais-EN, ORF, EU-Komisyon, UN-News, GDACS |
| `TR` | 22 | AA, AA-Ekonomi, AA-Dunya, TRT-Haber, NTV, Haberturk, Cumhuriyet, Sozcu, Evrensel, Diken, Medyascope, DW-TR, BBC-TR, Euronews-TR, BloombergHT, Ekonomim, Dunya-Gzt, BirGun, Bianet, YetkinReport, Teyit, ResmiGazete |
| `EKO` | 14 | Tagesschau-Wirtschaft, Handelsblatt, WiWo, Bloomberg, FT, ECB, Fed, SEC, Bundesbank, BaFin, TCMB-Duyuru, Destatis, ifo, CNBC-Finance |
| `TEK` | 35 | Techmeme, heise, Golem, Ars, TheVerge, Wired, CNET, ZDNET, Engadget, MIT-TechReview, TomsHardware, BleepingComputer, Phoronix, TheNextWeb, Selfhst, TechCrunch, TheRegister, 404media, 9to5Mac, MacRumors, AppleNewsroom, AppleSurum, AppleDeveloper, GitHubChangelog, Electrek, SpaceNews, Webrazzi, CSS-Tricks, Rust-Surum, Zig-Surum, Neovim-Surum, KiCad-Surum, LWN, SeanGoedecke, BrendanGregg |
| `AI` | 14 | OpenAI, Anthropic, GoogleAI, DeepMind, Mistral, HuggingFace, ClaudeCode-Surum, Codex-Surum, GeminiCLI-Surum, TheDecoder, vLLM-Surum, SemiAnalysis, SimonWillison, HF-Makaleler |
| `GUV` | 8 | BSI-Mastodon, CCC-Konusmalar, KrebsOnSecurity, Schneier, BSI, CISA-KEV, BleepingComputer, heise-Security |
| `BILIM` | 10 | Quanta, IEEE, SpaceflightNow, NewScientist, ESA, NASA, Nature, PhysOrg, Spektrum, idw |
| `MUH` | 7 | Hackaday, CNX-Software, EETimes, SemiEngineering, pv-magazine, RISC-V, KiCad |
| `MIM` | 5 | ArchDaily, Dezeen, designboom, Yapi, Arkitera |
| `FILM` | 2 | Filmstarts, epd-Film |
| `GIT` | 2 | GitHub-Trending, HF-Modeller |
| `ILGI` | 9 | HackerNews, Lobsters, Reuters-Basliklari, TrendsDE, TrendsTR, TrendsUS, GNews-DE, GNews-TR, GNews-US |

**Tür kodları (`tur`):** `H` haber, `D` devlet/kamu medyası, `U` uzman yayın (`COP` alışveriş/bulmaca filtresi uygulanır), `K` kurumun kendisi (`EKO`/`DE` olanlar 35 gün saklanır), `I` ilgi sinyali (bağımsız yayın grubu sayısına eklenmez, yalnız `ilgi` bonusu verir).

**Özel ayrıştırıcılar:** `@rg` (Resmî Gazete HTML), `@sitemap` (Anthropic sitemap + son değişiklik), `@kev` (CISA KEV JSON), `@hfpaper` (≥20 oylu HF Daily Papers), `@hfmodel` (trendingScore'lu 15 model), `@trend` (GitHub Trending HTML).

**Olay kümeleme (`kok`, `grupla`):**
- `kok()`: küçük harf, Türkçe/Almanca/Latin aksan sadeleştirme, `DUR` durak sözcük filtresi, ≥3 karakterli kelimelerin ilk 6 harfi.
- `grupla()`: TF-IDF ağırlıklı (`log(1 + n/df)`), `df < 80` kısıtlı ters dizin; her aday ilk 12 küme üyesiyle karşılaştırılır, skor `0.6 * max + 0.4 * ort`. Eşik **`0.34`**; en az 2 ortak terim gerekir.
- `olaylar.txt` / `olaylar.json`: `len(yayin) + len(kurum) >= 2` veya `ilgi` + `yayin` olan ilk **160** küme; sıralama `-len(yayin) - 0.5 * len(ilgi)`.

**Arşiv ve ufuk:**
- `arsivle()`: haber 72 saat, `K` türü `EKO`/`DE` kayıtları 35 gün (`arsiv.tsv`).
- `gunluk()`: en az 4 bağımsız yayının yazdığı günlük en çok 80 olayı 35 gün boyunca `olay_gunlugu.tsv` içinde tutar.
- `viki()` + `ufuk()`: İngilizce `Portal:Current_events`, Almanca ay sayfası, `en/tr.wikipedia` ülke yıllıkları taranır; **yalnız keşif içindir**, kanıt olamaz (`hafta_ay.txt`).

**AI lab panosu (`LABLAR`):** **18 lab**, **29 uç nokta**: `Amazon`, `Anthropic`, `Apple`, `ByteDance`, `Cohere`, `DeepSeek`, `Google`, `Kimi`, `Meta`, `Microsoft`, `MiniMax`, `Mistral`, `NVIDIA`, `OpenAI`, `Qwen`, `Tencent`, `Z.ai`, `xAI`. Uç türleri: `rss`, `rss:<regex>`, `sitemap` (son 24 linkin HTML'inden `h1` + `article:published_time` okur), `sayfa` (Meta blog HTML), `xai`, `xaisurum`, `deepseek`, `hf` (Hugging Face API; `GGUF/FP8/INT/AWQ/GPTQ/MLX` gibi kuantize türevleri eler, `likes >= 100`).

**Ek listeler:**
- `hn()`: Algolia API (`hn.algolia.com/api/v1/search`), son 36 saat, `points >= 60`, skor `points + 0.5 * num_comments`, benzer başlıkları birleştirir, ilk **40** başlık (`hn.json`, `hn.txt`).
- `git_trend()`: `github.com/trending?since=daily` HTML'i; en az 5 depo gelmezse eski listeyi korur (`github.json`).
- `vizyon()`: `apis.justwatch.com/graphql`, `country: DE`, `language: de`, `first: 70`, yalnız `FLATRATE/FREE/ADS/CINEMA`, `imdbScore >= 6.5`, `imdbVotes >= 8000`, `shortDescription` zorunlu, `ONCE` platform önceliğiyle ilk 3 platform, film/dizi başına ilk **16** (`ekran.json`).

**Piyasa ve makro:**
- Yahoo Finance (`query1`/`query2.finance.yahoo.com/v8/finance/chart/...`, `range=3mo&interval=1d`): `MSCI_World`, `Nasdaq100`, `DAX40`, `BIST100`, `USDTRY`, `EURTRY`, `EURUSD`, `Altin_vadeli_oz` (`GC=F`), ve 4 AI UCITS ETF (`XAIX.DE`, `AIAI.MI`, `GOAI.DE`, `WTI2.DE`).
- **Hatalı kapanış filtresi (`chart()`):** ETF serisinde Nasdaq-100'ün doğrulamadığı ve ertesi gün tersine dönen `%6`'dan büyük tek günlük sıçrama otomatik atılır.
- **Türetilmiş seriler:** `BIST100_USD = BIST100 / USDTRY`, `Altin_vadeli_1g = Altin_vadeli_oz / EURUSD / 31.1034768`, `AI_UCITS` = `justetf.com`'dan alınan fon büyüklükleriyle (`AuM`) ağırlıklı son 24 işlem günü sepeti (son gün = 100).
- **Diğer kaynaklar:** `api.frankfurter.dev` (ECB 16:00 referans EUR/TRY, EUR/USD; piyasa kuruyla `>%0,7` farkta uyarı), `goldpreis.de` (`Altin_spot`), `api.gold-api.com/price/XAU/EUR` (konsol çıktısı), `finanzen.net` (`DAX40`/`MSCI_World` çapraz kontrolü; 28 Aralık'ta HTTP 403).
- **Makro (`makro()`):** `worldgovernmentbonds.com` (`CDS_TR` 5Y), `ifo.de` (`ifo_DE` son 13 ay), `api.statistiken.bundesbank.de` (`TUFE_DE` Destatis VPI yıllık değişim), `ec.europa.eu/eurostat` (`TUFE_TR` HICP yıllık değişim).
- `calistir()`: yeni koşuda gelmeyen satırları, aylık ise veya tarihi son 5 gün içindeyse önceki `piyasa.json`'dan korur.

---

### 5.3 `araclar/denetim.py`

**Bölüm 1 — `dogrula(I, K)` (ağ gerekir):**
- `haberler` + `ek_haber(I)` (`lab`, `hn`, `manset`) içindeki tüm benzersiz URL'leri `ThreadPoolExecutor(10)` ile 25 sn zaman aşımıyla açar.
- Açılamayan URL için `calisma/sayfalar/<sha1[:12]>.txt` yedeğine bakar.
- Ürettiği durum kodları: `OLU` (HTTP 404/410), `ACILAMADI`, `ILGISIZ`, `ESKI` (`ay`/`ekran`/`github`/`takvim`/`radar` hariç: `hafta` >9 gün, diğerleri >4 gün), `VAR` (kanıt alıntısı sayfada bulundu), `YOK` (bulunamadı), `SAYI` (≥2 haneli sayı kaynak metninde + `turkce_sayi()` dönüşümünde yok).
- `imza(I, K)`: `sha1` ilk 16 hex karakteri (`id`, `tr`, `kaynak`, `gorseller`, `kanit.tsv`). Kanıtı olmayan kimlikler ve `#` satırları sayılmaz; `dogrula` komutu imzayı doğrulamadan önce hesaplar.

**Bölüm 2 — `denetle(I, P, K, D, olaylar)` (ağsız; `HATA` yayını durdurur):**

| Kontrol | Tür | Kural / Eşik |
| --- | --- | --- |
| Tarih | HATA | `I["tarih"]` bugünün `Europe/Berlin` tarihi olmalı |
| Kimlik & özet | HATA | Tekrarlı `id` yok; `ozet` tam 2 satır, hedefleri mevcut, 3 dil dolu; kutudaki sayı hedef haberde geçer; en az 30 maddelik sayıda en üstteki büyük haberi göstermez |
| `dosya` | HATA/UYARI | En çok 2 dosya, kimlik `[a-z0-9-]{3,24}`, ad ≤32 karakter, `sonra` geçerli bölüm; <3 haber ise UYARI |
| Cümle çizgisi (`CIZGI`) | HATA | Uzun çizgi/aralıklı tire (`—`, ` – `, ` - `, harf–harf) yasak; yalnız sayı aralığı ve bileşik ad serbest |
| Dil kontrolü (`dil_bul`) | HATA | Bariz yanlış dil (ör. `de` içinde `tr` stopwords baskın) |
| Uzunluk | HATA/UYARI | `EN_AZ = 10` Türkçe sözcük (altı HATA); normal haber `25–75`, `kisa` tek öğe ≤`42`, `lab`/`hn`/`manset` ≤`45` sözcük, en çok 2 öğe |
| Ortam notu (`ORTAM`) | HATA | `DNS engel`, `erişilemedi`, `açılamadı`, `not accessible`, `doğrulanamadı` gibi ifadeler metinde yasak |
| Kaynak URL | HATA | `http`/`https`, `LISTE` (ana sayfa/newsticker/blog/trending vb.) yok, `wikipedia.org`/`news.google.` yok, aynı URL 2 haberde yok, tek bağlantıda `A / B` veya `A + B` çoklu ad yok |
| `kriz` çift kaynak | HATA | En az 2 farklı domain |
| Kanıt (`kanit.tsv`) | HATA/UYARI | Her haberde kanıt var (`ekran` hariç her URL'ye en az 1 satır); >14 sözcük UYARI; kaynakla **9+ ardışık sözcük** aynıysa HATA |
| Tarih penceresi | HATA | `takvim`: `bitis >= bugun` ve `tarih <= bugun+8`; `hafta`: `[-7, 0]`; `ay`: `[-31, 0]` |
| Görsel | HATA/UYARI | Haber başı ≤2; `harita` dışı başlık 3 dilde; her tipin min/max eleman sayısı (`cubuk` 2–10, `sutun` 3–12 eksi yasak, `degisim` 1–5, `pay` 2–6, `zaman` 3–8, `taraflar` 2–3, `adimlar` 3–7, `karsilastir` 2–7, `harita` 1–12, `cizgi` x:5–400 & seri≤3, `yigin` x:3–10 & seri≤4, `dagilim` 3–10, `aralik` 2–8, `ilerleme` 1–5, `sandalye` 2–8, `rakamlar` 2–4, `akis` 3–5, `sorular` 2–4, `olcek` 3–6, `ulkeler` 1–60 + `dunya.json` doğrulaması). Toplam >16, peş peşe >2 veya tek tür >%50 → UYARI |
| Kapsama (`kapsama`) | UYARI | `olaylar.json`'da ≥4 yayınlı olay sayıda/`manset`'te/`disarida`'da yoksa UYARI; ≥3 yayınlı işlenmemiş olaylar için `kisa` uyarısı |
| Denge / çeşitlilik | UYARI | `kriz`≥3, `hayat`≥5, `almanya`≥3, `turkiye`≥3, `dunya+avrupa`≥7, `hafta`≥6, `ay`≥7, `ai`≥5, `teknoloji`≥6, `takvim`≥6, `radar`≥5, `github`≥6, `ekran` 5 film + 5 dizi eşit; domain >5 (github/justwatch hariç) veya toplam <30 domain UYARI |
| Piyasa | HATA/UYARI | `piyasa.json` yoksa HATA; >4 saat eskiyse veya `PIYASA` satırı boşsa UYARI |
| Lab ve HN | UYARI | Büyük beşli (`OpenAI`, `Anthropic`, `Google`, `Meta`, `xAI`) son 2/7/14 gün kontrolü; HN ilk 12'den ve toplamda <6 konu anlatılmışsa UYARI |
| Doğrulama eşlemesi | HATA/UYARI/BILGI | `YOK`, `OLU`, `ILGISIZ` ve `hesap` listesinde olmayan `SAYI` → HATA; `ESKI` ve `D is None` → UYARI; `ACILAMADI` ve `hesap` içindeki `SAYI` → BILGI |

---

### 5.4 `araclar/uret.py`

- **15 `BOLUM` anahtarı (sırayla):** `teknoloji`, `github`, `kriz`, `hayat`, `almanya`, `turkiye`, `avrupa`, `dunya`, `kisa`, `hafta`, `ay`, `ai`, `radar`, `takvim`, `ekran`.
- **Sayfa yerleştirme (`yeri()`, `bolumler()`):**
  - `kriz`, `hayat`, `radar` ve `kisa` ekranda ayrı bölüm değildir; `yer` alanındaki ülkeye (`turkiye`, `almanya`, `avrupa`, `dunya`; ilk üçü ayrıca `ai`/`teknoloji` olabilir) yerleşir.
  - `ai` maddeleri `teknoloji` (“Teknoloji ve AI”) bloğunun üst yarısına, `ai` Top Picks şeridinin hemen altına taşınır.
  - `0 < avrupa < 3` ve `dunya > 0` ise Avrupa maddeleri `dunya` içine taşınır, başlık “Avrupa ve dünya” olur.
  - `I["dosya"]` (en çok 2) ilgili bölümün `sonra` noktasına eklenir. Boş bölümler gizlenir.
- **30 `ROZET` anahtarı ve 9 Apple nude renk grubu (`data-cat`):**
  - `sage`: `dogrulandi`, `tasarruf`, `odeme`, `saglik`
  - `peach`: `gelisiyor`, `enerji` (+ HN etiket)
  - `rose`: `uyari`, `sontarih`, `guvenlik`, `afet`
  - `sand`: `bilgi`, `iddia`, `yerel`
  - `mist`: `ekonomi`, `mimarlik`, `otomotiv`, `uzay`, `bilim` (+ diğer AI lab etiketleri)
  - `lavender`: `siyaset`, `hukuk`, `aipolitika`, `aiguvenlik` (+ Büyük 5 AI lab etiketleri)
  - `eucalyptus`: `aiolcum`, `platform`, `apple`, `gomulu`, `acikkaynak`
  - `clay`: `kultur`, `film`
  - `mauve`: `dizi`
- **Önem puanı (`onem()`), sıralama (`sirala()`), Basic kesiti (`basic()`):**
  - `p = 1e6` (üstteki `ozet` hedefleri ve ilk `kriz` haberi), `5e5` (`onem: 1`), `0` (diğerleri).
  - `github`: `p + bugun`; `ekran`: `p + puan`; diğerleri: `p + yayin_say + (100 kriz | 2 hayat | 0) - (1 lab/hn etiketli ise)`.
  - `sirala()` anahtarı: `takvim` için `(bolum, 0, False, ordinal_tarih)`; diğerleri için `(bolum, teknoloji_ici_ai_degil, kisa_mi, -_onem)`.
  - `BASIC = 3`, `BASIC_PIYASA = ("Altin_vadeli_1g", "EURUSD", "EURTRY", "USDTRY")`. `basic()`: her bölümden (teknolojide `ai` ve diğer teknoloji ayrı ayrı) ilk 3; `ekran`'da 1 film + 1 dizi; `takvim`'de tarihten bağımsız `_onem`'i en yüksek 3.
- **Piyasa (`PIYASA`, `MAKRO`):** 10 günlük/canlı satır (`Altin_vadeli_1g`, `EURUSD`, `EURTRY`, `USDTRY`, `MSCI_World`, `Nasdaq100`, `DAX40`, `BIST100_USD`, `AI_UCITS`, `CDS_TR`) + 3 aylık satır (`ifo_DE`, `TUFE_DE`, `TUFE_TR`). `CDS_TR` rengi terstir (`ters = -1`). `kapanis()`: piyasa zamanı `alindi`'dan ≥75 dk eskiyse tarih etiketini değerin altına basar.
- **Otomatik eklemeler (`tamamla()`):** `manset_haber()` (`manset` → `kisa`), `lab_hn_haber()` (`lab` → `ai`, `hn` → `teknoloji`), `ekran` için <3 film veya <3 dizi varsa `ekran_son.json` yedeği.
- **22 görsel türü (`GORSEL`):** `cubuk`, `sutun`, `yigin`, `cizgi`, `dagilim`, `aralik`, `degisim`, `ilerleme`, `pay`, `sandalye`, `rakamlar`, `zaman`, `akis`, `taraflar`, `sorular`, `adimlar`, `karsilastir`, `olcek`, `harita`, `ulkeler`. Harita `_dunya()` ile `sablon/dunya.json` çözer, 180. boylamı sarar, `_kirp()` Sutherland-Hodgman kırpması yapar; `TAKMA` (`Türkiye`→`Turkey`, `USA`→`United States of America`, `Czech Republic`→`Czechia` vb.) ve `BOLGE` (`dunya`, `avrupa`, `ortadogu`, `asya`, `afrika`, `amerika`) tanımlar.
- **Künye sayısı:** `X = benzersiz kaynak domain sayısı`; `Y = len(L) + mevcut PIYASA satır sayısı + len(piyasa_ek) + len(ai)`.
- **Altın not:** `piyasa_notu()` (satır 533–544) tanımlıdır ama `uret()` içinde **şu an çağrılmamaktadır** (Bkz. Bölüm 9).

---

### 5.5 `sablon/sablon.html`, `sablon/ornekler.json`, `sablon/dunya.json`

- **Şablon yer tutucuları:** `{{BASLIK}}`, `{{ICERIK}}`, `{{VERI}}` (`<script type="application/json" id="metin">`). Ayrıca `uret()` `<title>` öncesine `<meta name="sayi" content="YYYY-AA-GGTSS:DD">` enjekte eder.
- **CSS değişkenleri (`:root`):**
  - Açık: `--tuval:#F5F5F7`, `--yuzey:#FFFFFF`, `--dugme:#FFFFFF`, `--metin:#1D1D1F`, `--ikincil:#636368`, `--mavi:#0066CC`, `--artis:#00734C`, `--dusus:#C62828`, `--s1:#0071E3`, `--s2:#F47230`, `--s3:#00B894`, `--s0:#A1A1A6`.
  - Koyu (`prefers-color-scheme: dark`): `--tuval:#000000`, `--yuzey:#1C1C1E`, `--dugme:#3A3A3D`, `--metin:#F5F5F7`, `--ikincil:#AEAEB2`, `--mavi:#64B5FF`, `--artis:#4ADE9C`, `--dusus:#FF8A80`, `--s1:#338CED`, `--s2:#E76624`, `--s3:#00A888`, `--s0:#7C7C82`.
- **Kırılma noktaları:** `940px` (yapışkan sol bölüm başlığı tek sütuna iner) ve `700px` (mobil kart/tablo düzeni: piyasa tablosunda sütun gizlenmez, ad+değer üstte, eğri+değişimler altta).
- **JS davranışları ve tarayıcı anahtarları:**
  - `<html>` üzerine `<head>` içinde senkron olarak `.js` ve `localStorage.getItem("brifing-mod") === "pro"` ise `.promod` eklenir (JS kapalıysa `.pro` gizlenmediği için tam Pro görünüm açıktır).
  - `localStorage`: `brifing-mod` (`basic`/`pro`), `brifing-dil` (`mix`/`tr`/`de`/`en`).
  - `sessionStorage`: `sayi` (aynı sayı için sonsuz yenileme koruması).
  - `#haber-N` hash bağlantısı Basic'te gizli bir maddeye gidiyorsa otomatik Pro moduna geçer.
  - `berlinParts`/`berlinToUtc`: `Europe/Berlin` DST uyumlu geri sayım (`Sonraki sayı` / `Nächste Ausgabe` / `Next edition`, her 15 sn).
  - Dünya simgesi dil açılır menüsü (`#dil-ac` / `#diller`), bilgi modalı (`dialog#hakkinda`), çizgi grafik dokunmatik imleci (`.cizgi`), ve yayın sonrası otomatik sayfa yenileme (30 sn aralıkla `location.pathname?s=...`).
- **`sablon/dunya.json`:** Natural Earth 1:50m TopoJSON (`world-atlas`, `countries-50m.json`), `objects: ["countries", "land"]`, **241 geometri**, 756.420 bayt.
- **`sablon/ornekler.json`:** 24 örnek kayıt (22 görsel türü; `harita` için nokta/ülke, rota ve büyüklük balonu örnekleri). 15 örnekte eski `"kaynak": 0|1` tamsayı alanı hâlâ vardır (bkz. Bölüm 9).

---

### 5.6 `.github/workflows/`

| Dosya | Tetikleyici | İzinler / Eşzamanlılık | Zaman aşımı | Görev |
| --- | --- | --- | --- | --- |
| `topla.yml` (`Haber verisi topla`) | `cron: "17 * * * *"` (UTC), `workflow_dispatch`, push `main`/`taslak` (`araclar/topla.py`, `topla.yml`, `taslak/durum.json`; `taslak` için commit mesajında `basladi` veya `devraldi` şart) | `contents: write`, `group: haber-verisi` (`cancel-in-progress: false`) | 12 dk | Önceki `veri` dalından arşiv/durum dosyalarını alır, `OZETSIZ=1` ile `brifing.py topla` (`timeout 420`) koşar, tek commit olarak `veri` dalına `--force` push eder |
| `dogrula.yml` (`Kaynaklari dogrula`) | push `taslak` (`taslak/icerik.json`, `taslak/kanit.tsv`), `workflow_dispatch` | `contents: write`, `group: dogrula` (`cancel-in-progress: true`) | 8 dk | `main` ve `taslak` dallarını yan yana check-out eder, `ana/araclar/brifing.py dogrula` koşar, `taslak/dogrulama.json` dosyasını 3 denemeyle `taslak` dalına push eder |
| `yayin.yml` (`Saatinde yayinla`) | push `taslak` (`taslak/durum.json`), `workflow_dispatch` | `contents: write`, `pages: write`, `group: yayin` (`cancel-in-progress: false`) | 180 dk | `brifing.py saatinde` koşar; çıktı `sayi=` doluysa `gh api -X POST repos/.../pages/builds` ile Pages derlemesini başlatır (Actions token'ıyla yapılan push Pages'i otomatik tetiklemez) ve `brifing.py canli` ile canlı doğrulama yapar |

---

## 6. Veri Şemaları (JSON / TSV)

### 6.1 `taslak/icerik.json`

Üst düzey alanlar (28 Aralık 2026 canlı örneği + isteğe bağlı alanlar):

```json
{
  "tarih": "YYYY-AA-GG",
  "ozet": [
    {"haber": "id", "etiket": ["TR", "DE", "EN"], "metin": ["TR", "DE", "EN"]}
  ],
  "ai": [
    {"rol": "Frontier", "model": "Model (ayar)", "puan": 0, "metin": ["TR", "DE", "EN"]}
  ],
  "haberler": [
    {
      "id": "kisa-kimlik",
      "bolum": "hayat",
      "yer": "almanya",
      "rozet": "sontarih",
      "mix": "de",
      "onem": 1,
      "hesap": ["4,25"],
      "tr": ["İlk cümle.", "Devamı."],
      "de": ["Erster Satz.", "Fortsetzung."],
      "en": ["First sentence.", "Continuation."],
      "kaynak": [["Kaynak adı", "https://..."]],
      "gorsel": {"tip": "zaman", "baslik": ["TR", "DE", "EN"], "olay": []}
    }
  ],
  "lab": [{"url": "https://...", "lab": "xAI", "tarih": "YYYY-AA-GG", "tr": "...", "de": "...", "en": "...", "hesap": []}],
  "hn": [{"id": "12345678", "url": "https://...", "tr": "...", "de": "...", "en": "...", "hesap": []}],
  "manset": [{"url": "https://...", "yer": "turkiye", "ad": "Opsiyonel", "tr": "...", "de": "...", "en": "..."}],
  "dosya": [{"id": "secim-2027", "ad": ["TR", "DE", "EN"], "sonra": "kriz"}],
  "disarida": [{"olay": "olaylar.txt başlığı", "neden": "Tek cümle gerekçe"}],
  "piyasa_ek": []
}
```

**Bölüme özel `haberler[]` alanları:**
- `takvim`, `hafta`, `ay`: `tarih` (zorunlu), `bitis` (isteğe bağlı).
- `github`: `repo`, `dil`, `yildiz` (int), `bugun` (int).
- `ekran`: `ad`, `yil` (int), `yer` (platform metni), `tur` (`[tr, de, en]`), `puan` (float IMDb), `rozet` (`"film"` veya `"dizi"`). Metin tek öğelidir.
- `kisa`: `tr`/`de`/`en` tek öğeli dizi, `rozet` yok, `yer` zorunlu.
- `gorsel`: tek nesne veya en çok 2 nesnelik dizi. Şemalar için `sablon/ornekler.json` veya `python3 araclar/brifing.py ornek`. **v6.8 kuralı:** `gorsel` içine `kaynak` yazılmaz.

### 6.2 `taslak/` durum ve günlük dosyaları

- **`kanit.tsv`** (sekme ayrımlı 3 sütun): `haber_id \t url \t sayfadan_birebir_3_14_sozcuk` (`#` yorum satırı serbest).
- **`durum.json`**: `{"dilim": "2026-12-28-sabah", "hesap": "A", "oturum": "b4c21e5a", "asama": "basladi|yazim|denetim|hazir|bitti", "bas": "YYYY-AA-GGTSS:DD", "zaman": "YYYY-AA-GGTSS:DD", "saat": "08:00"}` (`saat` `hazir` sonrasında eklenir).
- **`dogrulama.json`**: `{"imza": "<sha1[:16]>", "zaman": "YYYY-AA-GGTSS:DD", "sonuc": [["id", "url", "VAR|YOK|OLU|ACILAMADI|ILGISIZ|ESKI|SAYI", "ayrinti"], ...]}`.
- **`ekran_son.json`**: `{"tarih": "YYYY-AA-GG", "haberler": [ ... ]}`.
- **`sureler.tsv`**: `dilim \t hesap \t bas_saat \t bit_saat \t X dk \t hazir|bitti`.

### 6.3 `veri/` dosyaları

- **`piyasa.json`**: `{"alindi": "YYYY-AA-GGTSS:DD", "satir": { ... }}`. 4 satır şeması:
  - Günlük (`EURUSD`, `DAX40`, `CDS_TR` vb.): `{tarih, saat, deger, birim, gun, hafta, ay, seri, seri_bas}`
  - `AI_UCITS`: `{tarih, saat, deger, birim, gun, hafta, ay, seri, fon}` (`fon` = `{ticker: AuM_Mio_EUR}`)
  - `Altin_spot`: `{tarih, saat, deger, birim, gun, hafta, ay, seri}`
  - Aylık (`ifo_DE`, `TUFE_DE`, `TUFE_TR`): `{aylik: 1, donem, deger, onceki, yil_once, seri, birim, kaynak}`
- **`olaylar.json`**: `[{masa, ad, adres, zaman, yayin, kurum, ilgi, baslik, basliklar[], url[]}]` (en çok 160 kayıt).
- **`ai_lablar.json`**: `[{lab, tarih, baslik, url, tur, yeni}]`.
- **`hn.json`**: `[{id, baslik, url, konusma, puan, yorum, tarih, benzer[]}]` (en çok 40).
- **`github.json`**: `[{repo, dil, yildiz, bugun, konu, url}]`.
- **`ekran.json`**: `{"film": [...], "dizi": [...]}`; öğe: `{ad, yil, puan, yer[], tur[], konu, url}`.
- **Metin/TSV dosyaları:** `adaylar.tsv` (`no, masa, ad, sahip, tur, zaman, baslik, url, ozet`), `arsiv.tsv` (7 sütun, `ozet` yok), `olay_gunlugu.tsv` (`gun, yayin, baslik, url`), `olaylar.txt`, `basliklar.txt`, `hafta_ay.txt`, `ai_lablar.txt`, `hn.txt`, `topla_out.txt`, `zaman.txt` (UTC ISO8601).

---

## 7. Uçtan Uca Akış ve Durum Makinesi

```mermaid
sequenceDiagram
    participant Cron as Zamanlanmış Görev (A/B)
    participant Local as brifing.py (calisma/)
    participant Taslak as GitHub: taslak dalı
    participant Act as GitHub Actions
    participant Pages as gh-pages / Pages

    Cron->>Local: basla A (07:00 / 19:00)
    Local->>Taslak: durum.json (asama=basladi)
    Taslak-->>Act: topla.yml (taze veri) + yayin.yml (uyku modunda)
    Local->>Local: veri dalından 16 dosyayı al, bekci başlat
    loop Her 120 sn (dosya değiştiyse)
        Local->>Taslak: [skip ci] ile yedek push
    end
    Local->>Taslak: denetle -> kaydet("denetim")
    Taslak-->>Act: dogrula.yml -> kaynakları aç -> dogrulama.json
    Local->>Taslak: dogrulama.json bekle, HATA düzelt
    Local->>Taslak: yayinla -> hazir.html + durum.json (asama=hazir)
    Note over Act: T-5 dk: _son_piyasa(), yeniden HTML üret (veya _kisa_sayi)
    Act->>Pages: T-45 sn: gh-pages push + POST /pages/builds
    Act->>Pages: canli() ile meta[name="sayi"] doğrula
```

**Devir ve arıza senaryoları:**
- **A zamanında bitti:** B `07:10` / `07:40` kontrolünde `HAZIR` veya `YAYIN VAR` (çıkış `10`) görür ve durur.
- **A hiç başlamadı:** B ilk kontrolünde `BASLA` alır.
- **A yarıda kaldı:** `bekci` durunca `zaman` güncellenmez; 15 dk sonra B `DEVAM` alır, `taslak/icerik.json` ve `taslak/kanit.tsv` üzerinden kaldığı yerden sürdürür.
- **Ajan bıraktı ama sayı dolu:** `_dolu()` (en az `DOLU_EN_AZ = 60` doğrulanmış madde, iki `ozet`, almanya, turkiye, dunya, ai ve teknoloji bölümlerinde en az 3) ve 15 dk sessizlik varsa tam sayı olarak çıkar, arşive girer.
- **Saat geldi, tam sayı yok:** `yayin.yml` `_kisa_sayi()` çalıştırır. En az 10 doğrulanmış madde ve ≥1 `kriz` varsa “(ara)” commit başlığıyla kısa sayı çıkar (arşive girmez); tam sayı hazır olunca üzerine yazılır.
- **Actions gecikti:** Saat 5 dk geçtiyse ve `durum.json` `hazir` ise B'nin `basla` komutu `hazir.html`'i doğrudan `gh-pages`'e basar.

---

## 8. GitHub Dışındaki Yapılandırma ve Sıfırdan Kurulum

### 8.1 GitHub depo ayarları (git dosyalarında görünmeyenler)

1. `Settings → Actions → General → Workflow permissions`: **Read and write permissions** (`default_workflow_permissions: write`).
2. `Settings → Pages`: Source **Deploy from a branch** (`legacy`), dal **`gh-pages`**, klasör **`/ (root)`**.
3. `Settings → Secrets and variables → Actions`: **Hiçbir secret veya variable gerekmez.**
4. `Actions` sekmesinde üç iş akışı (`Haber verisi topla`, `Kaynaklari dogrula`, `Saatinde yayinla`) etkin olmalı. (Herkese açık repo 60 gün commit görmezse GitHub cron'u kapatabilir.)

### 8.2 Sıfırdan yeni repo kurulumu (`kur.py` repoda yoktur)

1. Repoyu klonla ve (farklı hesap/repo kullanıyorsan) `Akifulutas/the-daily-briefing` ile `akifulutas.github.io` referanslarını şu dosyalarda güncelle: `araclar/topla.py` (satır 10), `araclar/brifing.py` (satır 292), `README.md`, `docs/OPERASYON.md`, zamanlanmış görev metinleri ve altbilgi imzası (`araclar/uret.py` satır 102 / `The-Daily-Briefing.md`).
2. Boş bir `gh-pages` dalı oluştur (`.nojekyll` ve geçici `index.html` ile push et), çünkü `brifing.py _bas()` `origin/gh-pages` dalının varlığını bekler.
3. Yukarıdaki Actions iznini ve Pages kaynağını (`gh-pages`, `/`) ayarla.
4. Actions'ta `Haber verisi topla` işini elle çalıştır (`workflow_dispatch`); bu işlem `veri` dalını oluşturur.
5. `docs/galeri.html` yenilemek için: `python3 araclar/brifing.py galeri`.
6. İsteğe bağlı olarak `docs/onizleme.png` (masaüstü + mobil ekran görüntüsü) güncelle.
7. Her iki Antigravity hesabında aşağıdaki zamanlanmış görevleri oluştur (bağlı **GitHub** eklentisi ve repoya push yetkisi gerekir; `gdrive` gerekli değildir).

### 8.3 Harici zamanlanmış görevler (Antigravity)

Bu görevler GitHub içinde değil, Antigravity hesaplarında tanımlıdır:

| Hesap | Cron (`Europe/Berlin`) | Ayarlar | Doğrulama durumu (28 Aralık 2026) |
| --- | --- | --- | --- |
| **A** | `0 7,19 * * *` | `resume_current_conversation: false`, `skip_if_still_running: true` | B oturumundan A'nın görev kimliği görülemez; `taslak/durum.json` ve `taslak/sureler.tsv` 25–28 Aralık arası A'nın 07:00 ve 19:00'da aktif çalıştığını kanıtlar |
| **B** | `10,40 7,8,19,20 * * *` | `resume_current_conversation: false`, `skip_if_still_running: true` | **Aktif** (trigger ID: `79ab977a-71b2-5d14-ab2a-e79380520bf4`, oluşturulma: `2026-12-24T20:34:43Z`, `conversation: new`) |

Her iki görevin tam metin şablonu `docs/OPERASYON.md` içindedir.

### 8.4 Harita verisi (`sablon/dunya.json`) ve `docs/onizleme.png`

- `sablon/dunya.json`: [Natural Earth](https://www.naturalearthdata.com/) 1:50m verisinden üretilen [`world-atlas`](https://github.com/topojson/world-atlas) paketindeki `countries-50m.json` dosyasıdır (`objects.countries`, `objects.land`, 241 geometri).
- `docs/onizleme.png`: README önizlemesi için alınan 254 KB'lık masaüstü + telefon ekran görüntüsüdür; üretim hattı bunu kullanmaz.

---

## 9. Bilinen Tutarsızlıklar, Kullanılmayan Parçalar ve Sürüm Geçmişi

### 9.1 Kod-belge farkları ve bilinen pürüzler

1. **Eksik `kur.py`:** Önceki `docs/OPERASYON.md` metni `kur.py` dosyasından söz ediyordu; bu dosya repoda yoktur. Sıfırdan kurulum adımları artık Bölüm 8.2'de belgelenmiştir.
2. **Kullanılmayan `piyasa_notu()`:** `araclar/uret.py` satır 533–544'teki `piyasa_notu()` işlevi (`goldpreis.de`, `ECB_referans_EURUSD`, `AI_UCITS` AuM açıklaması) tanımlıdır ancak `uret()` içinde çağrılmaz. `docs/TASARIM.md`'nin 4.6 arşiv metnindeki “dipnot” göndermesi eski sürümden kalmadır.
3. **`sablon/ornekler.json` içinde eski `kaynak` alanı:** 22 örneğin 15'inde `"kaynak": 0|1` tamsayı alanı hâlâ vardır. v6.8 kuralı (`aab9090`) `gorsel` içinde `kaynak` kullanılmasını yasaklar; `galeri()` bunu soyar, `uret()` ise yalnız liste biçimindeki `kaynak`'ı haber altına taşır.
4. **Akış sayısı ifadesi:** Eski belgeler “yaklaşık 150 akış, 110'dan fazla bağımsız yayın grubu” der; `araclar/topla.py`'deki gerçek sayı **187 akış satırı / 186 benzersiz akış adı**, **158 benzersiz `sahip` grubu**, **15 masa**, **18 AI lab / 29 uç nokta**.
5. **Kullanılmayan değişken:** `araclar/brifing.py` satır 253'te `json_ok` oluşturulup sonradan okunmaz.
6. **Kalıntı dal:** `erisim-denemesi` dalı v6.0 (`4e0cef9`, 24 Aralık 2026) anlık kopyasıdır, aktif akışta kullanılmaz.
7. **28 Aralık 2026 itibarıyla dış kaynak kısıtları:** `PoliticoEU` (403), `Nature` (503) ve `finanzen.net` çapraz kontrolü (403) hata döndürüyor; `DLF`, `RP`, `Engadget` ve Google `Trends*` akışları `KESIK` (24 saatin tamamını kapsamıyor).
8. **Eski sanat yönetimi metni:** `docs/TASARIM.md` altındaki “4.6” bölümü arşiv amaçlıdır; güncel v6.8 görünümünde künye altbilgide, dil seçici dünya simgesi açılır menüsünde, `Basic/Pro` anahtarı sağ üsttedir.

### 9.2 Sürüm geçmişi (`git log` özeti)

| Tarih | Commit | Sürüm / Dönüm noktası |
| --- | --- | --- |
| 2026-12-22 | `8bc6ff6` – `f696c8e` | v4.2–v4.3: ilk prompt, `topla.py`, bağımsız sayılar, 5 film + 5 dizi |
| 2026-12-23 | `919e68d` – `6af255d` | v4.4–v4.5: `The-Daily-Briefing.md` adı, minimal üst şerit, README yedek rehberi |
| 2026-12-24 | `a7077b4` | v4.6: masthead, Apple nude rozetler, sade tablo adları |
| 2026-12-24 | `fc2c9b9` – `2307bc3` | Şablon tabanlı boru hattına geçiş, GitHub Actions toplayıcı/doğrulayıcı, bilgi modalı, Berlin geri sayımı |
| 2026-12-24 | `4e0cef9` | **6.0:** tam saatinde yayın, otomatik devralma, 20 görsel türü, AI lab ve HN takibi |
| 2026-12-24 | `e10c52f` – `e4f9011` | **6.1–6.2:** yalnız başlık yok (her satır 1–2 cümle); `manset` cümleleri |
| 2026-12-24 | `4f25c37` – `58322b9` | **6.3:** hazır GitHub/JustWatch verisi, `iskelet`, dakika planı, yorum rehberi, iç başlıkların kalkması, eksik bölüm yayını durdurmaz |
| 2026-12-24 | `a94e753` – `0b4665f` | **6.4:** gündem ve günlük hayat ülke bölümlerine yerleşir, kısa haberler ülke sırasıyla akar |
| 2026-12-24 | `845430a` – `075c4bf` | **6.5:** “Teknoloji ve AI” üstte tek blok, altında GitHub, ülke haritası hatası düzeltildi, galeri ve README görseli yenilendi |
| 2026-12-24 | `e92d080` | **6.6:** her şey açık (katlama yok), kısa haberler ülkelerin sonunda, takvim en değerli olayları arar |
| 2026-12-24 | `5f31daf` | **6.7:** **Basic/Pro** görünümü, dünya simgesi dil penceresi, önem puanı sıralaması |
| 2026-12-25 | `aab9090` | **6.8:** kaynak her haberde bir kez, görselin içinde kaynak yazmaz |
| 2026-12-28 | | **7.0–7.1:** yeni bölümler, mydealz, Kullanıcı yorumları; Ar-Ge fikirleri, Bölüm 9.4 ve 9.5 |
| 2026-12-28 | | **6.9:** kaynak doğrulaması sonucu ajana gerçekten ulaşır; testler; ayrıntı Bölüm 9.3 |

### 9.3 Sürüm 6.9'da düzeltilen hatalar

1. **Doğrulama sonucu hiç kullanılmıyordu.** `dogrula()` kanıtı olmayan kimlikleri okurken `defaultdict`'e boş anahtar ekliyor, imza ondan sonra hesaplanıyordu. 24–28 Aralık arasındaki 29 doğrulamanın 28'inde Actions ile ajanın imzası farklıydı: ajan her denetimde 8 dakika bekledi, sonucu alamadı, `YOK`/`SAYI` hataları görülmeden yayın yapıldı.
2. **Doğrulama işi tetiklenmeyebiliyordu.** Bekçi aynı içeriği `[skip ci]` ile az önce yazdıysa `denetim` kaydı yalnız `durum.json`'u değiştiriyordu. Artık `denetim` kaydı uzaktaki `kanit.tsv`'ye `# denetim ...` satırı ekler.
3. **Sıradaki tam sayının yerine kısa sayı çıkabiliyordu.** Ajan `yayinla` sonrası düzeltmeye dönüp yarıda kalırsa artık `hazir.html` yayımlanır.
4. **Kısa sayı** `hesap` alanındaki sayıları hata sayıp maddeyi atıyordu.
5. **`kriz` iki kaynak kuralı** alan adına bakıyordu; artık yayın grubuna bakar (`sahip()`: tagesschau ile WDR, `aa.com.tr` ile `www.aa.com.tr` tek kaynaktır).
6. **Süzgeçler:** `NFL` “Inflation”, `Promi` “prominent” içinde eşleşiyordu; “son dakika” ve “Liveblog” büyük olayları gizliyordu; `deal` geçen her teknoloji haberi alışveriş sanılıp atılıyordu.
7. **Çökmeler:** eksik alan, sıfıra bölme (`degisim`, `ilerleme`) ve düz `cizgi` serisi artık çökme yerine madde adıyla `HATA` verir veya çizilir.
8. **Kısmi ağ:** `ag()` dört adresten en az üçü açılmadıkça ağı kapalı sayar; tek açık site yüzünden hazır veri ezilmez.
9. **Açık sayfa,** aynı saatli tam sayı kısa sayının yerine geçince kendini yeniler.

Yeni komutlar: `oku` (sayfayı açar, metni ekrana yazar), `kanit` (kanıtı kaydedilmiş sayfalarda anında arar), `taze` (hazır veriden sonra çıkan başlıklar). `test.yml` kod değişince testleri çalıştırır, hiçbir dala yazmaz. TV rehberi, çekiliş ve burç başlıkları (`SERVIS`) her masada elenir. GitHub'ın açamadığı siteler `denetim.ACILMAZ` listesindedir. Sıradaki işler: [`DEVAM.md`](DEVAM.md).

### 9.4 Sürüm 7.0: beş yeni bölüm

`BOLUM` içindeki sıraya göre: `eylem` (sayfanın ilk haber bölümü; `tarih` = son gün, tarih sırasında, en çok 31 gün ileri), `degisen`, Almanya'dan sonra `aachen` ve `kariyer`, filmlerden önce `firsat`. Boş bölüm görünmez, Basic'te her birinden en çok üç madde kalır. `basla`, taslağı ezmeden önce önceki sayının büyük haberlerini `onceki.json` dosyasına alır; dosya taslakla birlikte devralan hesaba geçer ve `iskelet degisen` onu listeler. Bu liste kanıt sayılmaz.

`firsat` bölümünün altına mydealz listesi kendiliğinden gelir (`topla.mydealz`, `uret.firsatlar`): herkese açık genel, elektronik, seyahat, telefon/internet ve oyun akışları; son 7 gün; bir gündür hiçbir akışta görünmeyen ilan düşer. Teknoloji, tatil, SIM, Amazon ve diğer ilanlar dönüşümlü sıralanır: Pro'da en çok 15, Basic'te 3. Araç kiralama, kredi, bahis, alkol, tütün, yalnız bir şubede geçerli ve cihazlı sözleşme ilanları elenir. Site AI botlarını engellediği için ilan sayfaları açılmaz. Liste `ekran.json` içindeki `firsat` alanında durur.

“Kullanıcı yorumları” `ai` bölümünde tek maddedir. `topla.youtube` seçili kanalların herkese açık akışından son 7 günün başlık ve açıklamalarını `ekran.json` içindeki `yorum` alanına alır (altyazı otomatik erişime kapalıdır), `iskelet yorum` ajana listeler. Doğrulama video sayfası yerine bu kayda bakar. Kişi ve kanal adı yayımlanmaz.

---

### 9.5 Sürüm 7.1: Ar-Ge raporlarından alınanlar

Kaynak: Horizon, MinerU ve Agent-Reach incelemeleri (28 Aralık 2026) ve 28 Aralık akşam sayısının gözden geçirilmesi. Kod kopyalanmadı, fikirler standart kitaplıkla yazıldı.

- **Toplama (`topla.py`):** `temiz()` yalnız izleme parametresini siler. Yeni akışlar; Mastodon ve Bluesky için `gonderi`, hava uyarısı için `dwd`, konferanslar için `ccc` ayrıştırıcısı. `hn_yorum()` AI başlıklarının üst yorumlarını `ekran.json["yorum"]` listesine koyar. `esler()` başka dildeki aynı olayı `~` satırıyla işaretler, birleştirmez. 160'tan sonraki olaylar `basliklar.txt` sonunda durur. Spor ve burç başlıkları yalnız bu okuma listesinden düşer.
- **Ağ:** yanıt sınırı 25 MiB, site başına üç eşzamanlı istek, kısa `Retry-After` beklemesi, kopan bağlantıda sertifika denetimli tek `curl` denemesi. `ekran.json["bozuk"]` art arda kaç toplamada açılmadığını tutar. Bu bilgiler `ekran.json` içindedir, çünkü `taslak` dalındaki eski `topla.yml` yalnız bildiği dosyaları yazar.
- **Denetim:** `degisen` için `onceki` zorunlu; ortak görüş için üç bağlantı ve iki kaynak; hiçbir kaynağı açılmayan haber, tek yayına dayanan `hayat` maddesi ve diller arası sayı farkı UYARI. `duvar()` giriş ve robot kabuğunu ACILAMADI sayar. PDF `pdftotext` ile okunur, `#page=N` varsa yalnız o sayfa. `imza` bilerek yalnız Türkçeye bakar: DE ve EN'deki sayı yerelde her çalıştırmada denetlendiği için bir yazım düzeltmesi doğrulamayı yeniden başlatmaz.
- **Sayfa:** `once` ve `tablo` görselleri, `sayilar` bölümü, `etki` (her görünüm), `arkaplan` ve `kanit_notu` (yalnız Pro), `feed.xml`.
- **Daha az ajan kullanımı:** `adresler`, `iskelet aachen|kariyer|gorsel`, denetimde yinelenen uyarıların tek satıra inmesi.
- **Komutlar:** `akislar` (salt okunur kaynak denemesi; `test.yml` elle başlatılınca GitHub'da çalışır), `gecmis` (son 35 günün başlıkları, kanıt değildir).

**Alınmayanlar:** hızlı dizin ve filtre çipleri (`TASARIM.md` bölüm menüsünü yasaklar), MinerU ve OCR (ağır bağımlılık; dijital PDF için `pdftotext` yeter), video altyazısı (YouTube GitHub sunucularını engelliyor), GDELT ve Reddit (engelli), hesap veya anahtar isteyen kanallar, dış bildirim (hedef ve anahtar gerekir), sayfa metnini önceden indirip `veri` dalına koymak (dal herkese açık, telif). **Zaman isteyen:** 14 sayılık gölge karşılaştırma ve 200 çiftlik olay eşleştirme ölçümü.

### 9.6 Sürüm 7.2: 29 Aralık sabah sayısından çıkanlar

Sayı saatinde çıktı ama ajan 60 dakikanın 19'unu kullandı; `aachen`, `kariyer` ve `degisen` boş, `hafta` 3, `ay` 4 maddeydi. 81 haberin hepsi ilk taslakta vardı, sonraki turlarda yalnız HATA satırları düzeltildi.

| Bulgu | Düzeltme |
| --- | --- |
| `yayinla` eksik sayıda da `HAZIR` yazıyordu | `denetim.eksikler()`: `ASGARI` altındaki bölüm ve 5+ yayınlı atlanan olay varsa `EKSIK`, çıkış 4. Sayı yedek olarak yine sırada. `durum.json` içinde `eksik` listesi |
| Ajan bırakırsa kimse tamamlamıyordu | `eksik_kaldi()`: 15 dk (7.4'e kadar 20) kayıt yoksa ve 15 dk'dan çok varsa öteki hesap `DEVAM` alır |
| “Sayfa açılamadı”, “alan adı sınırı” gerekçe sayılıyordu | `gecerli()`: haberle ilgili neden veya denenen iki site gerekir |
| `hafta_ay.txt` son 7 günde yalnız bugünü, en az yaygından başlayarak gösteriyordu | `gunluk_sec()`: günde en çok 12, en yaygın üstte, aynı olay bir kez |
| Site son denemede kapanınca önceki doğrulama siliniyordu | `birlestir()` ve ikinci deneme |
| 12 YouTube kanalından 10'u 503 verdi | Üç deneme; açılmayan kanalın son 7 günü önceki toplamadan kalır |
| Testler yalnız 28 Aralık'ta geçiyordu | Test tarihi sabitlendi |

**7.3, 29 Aralık akşam sayısından:** boş bölüm kalmadı ama kısa haber hiç yoktu ve üç haber yalnız GitHub'ın açamadığı `nacionale.com`'a dayanıyordu.

| Kural | Yer |
| --- | --- |
| Kısa haber ve `manset` birlikte en az 12; aday azsa sınır iner | `KISA_AZ`, `kisa_adaylar()` |
| `ai` 6, `teknoloji` 8, `degisen` 3, `aachen` ve `kariyer` 2, `hafta` 6, `ay` 7 | `ASGARI` |
| Para, hak, sağlık ve siyaset haberi tek yayına dayanıyorsa ikinci kaynak adresiyle istenir | `tek_kaynakli()` |
| Market ve mağaza ürünü geri çağırması hiçbir bölüme girmez (kullanıcı kararı, 30 Aralık); araç geri çağırmaları bunun dışındadır | `geri_cagirma()`, `ATLA`; iki uyarı akışı kaldırıldı |
| Hiçbir kaynağı açılmayan haber `EKSIK` sayılır, düzeltilmezse yayında çıkarılır; sitelerin üçte biri birden kapalıysa arıza sayılır ve kural çalışmaz | `acilmayan()`, `_dogrulanmayani_cikar()` |

### 9.7 Sürüm 7.4: 30 Aralık–2 Ocak arasındaki altı sayının incelemesi

Altı sayının beşi tam çıktı (16–28 dakikada, 103–118 madde). Her sayı kendi verisi, doğrulama sonucu ve bir önceki sayıyla karşılaştırıldı.

| Bulgu | Ölçüm | Düzeltme |
| --- | --- | --- |
| 1 Ocak sabahı 109 madde yazılmıştı ama sayfaya kısa sayı çıktı, arşive girmedi | A 07:21'de durdu. 109 maddenin 105'i doğrulanmıştı; kalanlar 11 biçim kusuru (tanınmayan rozet, “A / B” kaynak adı) ve kaynağı tutmayan dört maddeydi | `onar()` bu kusurları kendiliğinden düzeltir; `_dolu()` bırakılmış ama dolu sayıyı tam çıkarır; `SURE` 20'den 15'e indi |
| Yedekteki tam sayı döngünün ikinci turunda “(ara)” diye yayımlanabilirdi | `saatinde` her turda `tam` değişkenini yeniden hesaplıyordu | Ayrı `hazir` değişkeni |
| Yayın çıkmayınca iş yeşil kalıyordu | | `::error::` ve çıkış 1; kısa sayıda `::warning::` |
| Aynı olay yeni gelişme yazılmadan üst üste veriliyor | Sayı başına 20–32 madde | `tekrarlar()`, `yeni` alanı, en çok `TEKRAR_EN_COK = 8`; `olaylar.txt` içinde `<< onceki sayida` işareti (`onceki_olay()`) |
| Üst kutu en üstteki büyük haberi tekrar ediyor | Altı sayının altısında | HATA |
| Üst kutudaki sayı haberde yok | 1 Ocak akşamı 2 kutu | HATA (`_rakam()`: 1.290 = 1,290) |
| Kaynak yalnız az bilinen site, oysa büyük yayın da yazmış | 2 Ocak'ta 9 haber | `EKSIK zayif`, adresiyle (`zayif_kaynak()`, `TANINAN`) |
| “Kullanıcı yorumları” yalnız videoya dayanıyor | Üç sayı | En az bir forum bağlantısı HATA; tartışma toplanamadıysa istenmez |
| Aachen “ücretli” diye geçiliyor | | Herkese açık aday varken gerekçe sayılmaz (`acik_aachen()`) |
| Güncel haberin bütün kaynakları eski | Yalnız uyarıydı | `EKSIK eski` |
| `radar` ve `takvim` zayıf kalabiliyordu | `radar` altı sayının dördünde 0–2, `takvim` birinde 3 madde | `ASGARI`: `radar` 3, `takvim` 5; aday listesi |
| Aynı olay aynı sayıda iki kez | 31 Aralık akşamı Küba | UYARI (`olay_yakin()`, `CIFT_ESIK`) |
| Türkçe Vikipedi'nin 2027 sayfası 404 | Adreste sabit `'da` eki | `yilda()` |
| Cumartesi MSCI World'e “bugün %0,00” yazılıyordu | Veri sağlayıcı hafta sonuna da kayıt koyuyor | Hafta sonu kaydı atılır, son seansın kapanış günü görünür (`chart()`) |
| PoliticoEU 30 toplamadır 403 | | Çıkarıldı; 20 yeni akış GitHub'dan denenerek eklendi |

**Yakalanmayan:** farklı sözcüklerle yazılmış aynı olay (2 Ocak: beyaz et ve tavuk üretimi) benzerlik ölçüsünün altında kalır; talimattaki “iki taraf tek maddede” kuralına bağlıdır. Benzerlik ölçüsü ara sıra komşu iki olayı da eşler (Fransa ve Yunanistan'ın sosyal medya yasası); sekiz maddelik pay bunun içindir.

## 10. Yeni Bir Yapay Zekâya Bu Repoyu Verirken Okuma Sırası

1. `AGENTS.md` — günlük haber görevi ile sistem geliştirme görevini ayıran kural.
2. **`docs/SISTEM.md`** (bu dosya) — mimari, dallar, şemalar, ortam kısıtları, harici trigger'lar ve pürüzler.
3. `docs/OPERASYON.md` — görev metinleri, komut özeti, sorun giderme.
4. `docs/TASARIM.md` — görsel ilkeler ve eski v4.6 sanat yönetimi arşivi.
5. `The-Daily-Briefing.md` — v7.4 editöryel ve doğrulama kuralları.
6. Kod: `araclar/brifing.py` → `araclar/topla.py` → `araclar/denetim.py` → `araclar/uret.py` → `sablon/sablon.html` → `.github/workflows/*.yml`.
