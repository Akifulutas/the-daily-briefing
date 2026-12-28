# `the-daily-briefing` (v6.8) × `Thysrael/Horizon` (v2.1.0) × `opendatalab/MinerU` (4.5) × `Panniantong/Agent-Reach` (v1.6.3): Ar-Ge ve Entegrasyon Raporu

> **İnceleme tarihi:** 28 Aralık 2026  
> **İncelenen repolar:**  
> - Bizim projemiz: `Akifulutas/the-daily-briefing` (`main` @ `9afcefe`, v6.8 — **4 Python dosyası, 2.144 satır, 0 dış pip bağımlılığı, 0 test dosyası**)  
> - Referans 1: [`Thysrael/Horizon`](https://github.com/Thysrael/Horizon) (v2.1.0, MIT lisansı, 22.255 ⭐, son commit `2026-12-28` — **92 Python dosyası, 16.471 satır, 88 test dosyası, 21 temel pip bağımlılığı + opsiyonel eklentiler**)  
> - Referans 2: [`opendatalab/MinerU`](https://github.com/opendatalab/MinerU) (v4.5.x, MinerU Open Source License = Apache 2.0 + atıf şartı, 87.923 ⭐, son commit `2026-12-28` — **2.070 dosya, 40+ bağımlılık; PDF/Office/HTML/tarama OCR → Markdown/JSON/Doclib**)  
> - Referans 3: [`Panniantong/Agent-Reach`](https://github.com/Panniantong/Agent-Reach) (v1.6.3, MIT lisansı — *yalnız `CloakBrowser` ikilisi ayrı lisanslı*, 128.095 ⭐, son commit `2026-12-28` — **166 dosya, `agent_reach/` altında 51 Python dosyası / 9.726 satır, 4 doğrudan Python bağımlılığı**)  
> **Not:** Üç referans repo da çalışma alanı dışındaki geçici alana klonlanıp kaynak kodu, şemaları, lisansları, profilleri, ekran görüntüleri ve sıfır-anahtarlı uç noktaları **canlı HTTP çağrılarıyla** denendi (CAPTCHA/bot engeli aşılmadan, çerez/anahtar kullanılmadan). Üretim kodumuza (`araclar/`, `sablon/`, `.github/`) henüz hiçbir değişiklik uygulanmadı; bu belge onaylanacak Ar-Ge ve uygulama planıdır.

---

## 1. Üç Referans Projenin Amacı ve Karşılaştırma Özeti

Dört proje birbirinin rakibi değil, **dört ayrı katmanda** birbirini tamamlıyor: `the-daily-briefing` = *sıfır maliyetli, katı doğrulamalı, Apple-Newsroom estetikli çok dilli gazete*; `Horizon` = *geniş kaynak + topluluk tartışması + çok açılı editöryel profiller + sağlamlık*; `MinerU` = *resmî PDF, tablo, formül, taranmış belge ve sayfa/blok düzeyinde kanıt zekâsı*; `Agent-Reach` = *video/altyazı, GitHub README/PR bağlamı, sahte-200/giriş-duvarı algılama, hata sınıfları ve devre kesici (`circuit breaker`) mimarisi*.

| Boyut | `the-daily-briefing` (v6.8) | `Thysrael/Horizon` (v2.1.0) | Kazanan / Strateji |
| --- | --- | --- | --- |
| **Çalışma modeli** | Antigravity ajanı (araştırır, açar, yazar) + GitHub Actions (toplar, doğrular, saatinde yayımlar) | Tam otomatik CLI / Actions + harici LLM API (OpenAI, Claude, Gemini, DeepSeek, Ollama) + MCP | **Bizim modelimizi koru** (sıfır API faturası, derin araştırma, 08:00/20:00 hassas yayın) |
| **Kaynak genişliği** | **152 akış satırı** (151 benzersiz akış, 127 yayın grubu), 18 AI lab, HN başlıkları, GitHub Trending, JustWatch DE, piyasa/makro, Vikipedi | 11 kaynak türü: RSS, HN (**yorumlarıyla**), Reddit, Telegram, Bluesky, Mastodon, GitHub (user events + releases + trending), OpenBB, GDELT, Google News, X/Twitter | **Hibrit:** Horizon'un sıfır-anahtarlı çalışan **Bluesky, Mastodon, Telegram, HN yorumları, GitHub Releases ve yüksek sinyalli RSS** kaynaklarını `topla.py`'ye ekle |
| **Doğruluk / Halüsinasyon koruması** | **Önce aç → `kanit.tsv` → GitHub Actions yeniden açsın ve sayı/alıntı arasın** + 2 kaynak (`kriz`) + 9+ kelime kopya yasağı | `source_refs` kimlik denetimi + `UNTRUSTED_INPUT_RULE` + `EVIDENCE_RULES` + `url_security.py` (SSRF, 5 MiB sınır) | **Bizimki çok daha katı!** Horizon'dan SSRF/boyut sınırı, `source_refs` blok düzeyinde atıf ve `science-news` kanıt gücü kurallarını al |
| **Editöryel derinlik & çok yönlülük** | Tek paragraf (ort. **47,9 TR sözcük**), haber türü başına 1 satırlık `Yorumla` tablosu; alt blok yok | **Processing Profiles** (`tech-news`, `tech-blog`, `finance-news`, `science-news`, `ai-creator`, `flightsim-news`): `summary`, `background`, `impact`, `evidence`, `solution`, `takeaway`, `community_discussion` | **Horizon'un en güçlü fikri!** Bizim `icerik.json` şemasına isteğe bağlı alt bloklar (`etki`, `arkaplan`, `kanit_notu`, `topluluk`) ekle |
| **Süreklilik / Hafıza** | "Önceki sayıyı okuma" (metin sızıntısı ve bağımsız sayı kuralı) | **`history_search`:** geçmiş sayılarda yerel **BM25** arama (sıfır DB, sıfır embedding, yalnız değişimi göstermek için aday döner) | **Keşif-amaçlı uyarlama:** geçmişten metin kopyalamadan "önceki sayıdan bu yana ne değişti?" ipucu veren yerel BM25 aracı |
| **Tekilleştirme & URL temizleme** | TF-IDF kümeleme (`grupla()`, `0.34` eşik) — **ama `temiz()` işlevinde gerçek hata var!** (bkz. Bölüm 2) | `deduplication_url_key()` (tracking param temizleme + host/port/slash normalizasyonu) + **AI tabanlı konu tekilleştirme** (`topic_dedup`) + **kaynak birleştirme** (`merged_sources`, yorum birleştirme) | **Hemen düzelt + geliştir:** `temiz()` hatasını Horizon yöntemiyle düzelt, `merged_sources` + yorum birleştirme ekle |
| **Uzun makale okuma** | `topla.sayfa()` ham regex ile tüm `<article>` + tüm sayfa metnini döker | **`trafilatura`** + BOM/charset-superset çözme + **`head-middle-tail` örnekleme** (%40 baş / %30 orta / %30 son) | **`head-middle-tail` + charset çözme** sıfır bağımlılıkla eklenir; opsiyonel `trafilatura` Actions'ta denenebilir |
| **Web sitesi & Okunabilirlik** | **Apple Newsroom estetiği**, açık/koyu mod, sıfır CDN, 4 dil (`MIX/TR/DE/EN`), **Basic/Pro**, 20 native grafik/harita, canlı piyasa tablosu | Jekyll Cayman teması; **ama üstte 10 saniyede taranabilen puanlı içindekiler (TOC)** ve haber içinde **temiz blok hiyerarşisi** + **RSS/Atom çıktısı** (`feed.xml`) | **Görünümde biz açık ara öndeyiz.** Horizon'dan yalnız **hızlı özet indeksi**, **yapılandırılmış alt bloklar**, **etiket/filtre** ve **RSS çıktısı** al |
| **Dağıtım & Bildirim** | GitHub Pages (`index.html` + `archive/`) | Pages + **RSS/Atom** (`feed-*.xml`) + **E-posta** + **Webhook** (Feishu, Slack, Discord, özel) + WeChat/WeCom | **Hafif ek:** `feed.xml` (RSS okuyucuları için) + opsiyonel Webhook (ntfy/Discord/Telegram bot) |
| **Kalite / Dayanıklılık** | `0` birim testi, `Retry-After` yok, host başına hız limiti yok, bozuk akış geçmişi tutulmuyor | **88 pytest testi**, `Retry-After` bütçesi (`<=60 sn`), **host başına seri kilit**, `FetchReport` (`success/empty/partial_failure/failure`), **HorizonHub kaynak sağlığı** (SNR, ardışık hata, düşüş uyarısı) | **Tamamını uyarla** (sıfır dış bağımlılıkla!) |

### Ekran Görüntüsü Karşılaştırması (Gerçek Çıktılar)
- **Bizim `docs/onizleme.png`:** Tipografi, boşluk, kontrast, koyu mod ve mobil deneyim Horizon'un Cayman/Jekyll görünümünden çok daha sakin, modern ve okunması keyifli.
- **Horizon `overview_en.png`:** Tek güçlü avantajı, **en üstte 10 saniyede taranan numaralı/sıralı başlık dizini** (`"From 38 items, 16 important content pieces were selected"`). Bizde 91 madde varken okuyucu tek bakışta bugünün omurgasını göremiyor (Basic'te bile ~25+ kart kaydırılıyor).
- **Horizon `one_news_en.png`:** `Summary` → `Background` → `References` → `Discussion` → `Tags` ayrımı sayesinde tek bir uzun paragraf yerine gözün hızla yakaladığı **çok açılı kart yapısı** sunuyor. (Ayrıca bizde `docs/onizleme.png` içindeki telefon çerçevesi masaüstü kartının `"kontrol et."` metninin üstüne hafifçe biniyor; bu da yenilenebilir.)

---

## 2. Canlı Test ve Kod Deneyleri (28 Aralık 2026)

Horizon'un gerçekten bizim ortamımızda ve **sıfır API anahtarıyla** hangi özelliklerinin çalıştığını tahmin etmek yerine tek tek test ettik:

### 2.1 Sıfır-Anahtarlı Kaynak Denemeleri (Canlı HTTP)

| Kaynak / Uç Nokta | Sonuç | Gerçek Örnek / Bulgu | Karar |
| --- | --- | --- | --- |
| **Bluesky `getAuthorFeed`** (`public.api.bsky.app`) | ✅ **200 OK** | `@heise.de` (40C3 güvenlik açıkları), `@simonwillison.net`, `@netzpolitik.org` çalıştı (`@tagesschau.de` ve `@zdfheute.de` handle'ları 400 döndü; doğru handle kontrol edilmeli) | **EKLE (P1)** |
| **Bluesky `searchPosts`** (`api.bsky.app`) | ✅ **200 OK** | `de:Deutschlandticket` (taz/dpa haberi), `tr:enflasyon` (SPK eylemi), `tr:TCMB` (`"Kredi kartı faiz dilimlerinde yeni sınırlar 1 Ocak'ta devreye giriyor"`), `en:AI benchmark` canlı veri döndürdü! | **EKLE (P1)** — `public.api.bsky.app` aramayı reddeder, Horizon'un bulduğu `api.bsky.app` ayrımını aynen kullan |
| **Mastodon REST API** (`ard.social`, `social.bund.de`, `mastodon.social`) | ✅ **200 OK** | `@tagesschau@ard.social` (96.251 takipçi), `@bsi@social.bund.de` (32.046), `@bundesregierung@social.bund.de` (39.874), `@Gargron@mastodon.social` (382.478) ve `#opensource@mastodon.social` çalıştı! | **EKLE (P1)** — Almanya resmî kurumları için altın değerinde |
| **Mastodon `chaos.social`** | ❌ **402 / 422** | `#ccc` etiketi 422, `@netzpolitik`/`@ccc` lookup 402 döndü | **Ekleme** (instance bazlı bot/API kısıtı) |
| **Hacker News Firebase API** (`topstories` + `item/{id}` yorumlar) | ✅ **200 OK** | Günün #1 haberi (`OpenSSH 10.7 Released`, 113 puan) için en üstteki 3 teknik yorum (ECDSA nonce-reuse, Ubuntu 24.04 PQC PPA linki) eksiksiz geldi! | **EKLE (P0/P1)** — şu an yalnız Algolia başlık/puan alıyoruz |
| **Telegram Public Preview** (`t.me/s/...`) | ✅ **200 OK** | `t.me/s/durov` HTML önizlemesi döndü (Horizon'un `telegram.me/s` → `telegram.dog/s` → `t.me/s` yedek zinciri + landing-page kontrolü temiz) | **Opsiyonel (P2)** — yalnız güvenilir resmî kanallar için |
| **Horizon Preset RSS Akışları** | ✅ **200 OK (10/11)** | `LWN.net`, `Krebs on Security`, `Schneier on Security`, `Quanta Magazine`, `Brendan Gregg`, `vLLM Blog`, `SemiAnalysis`, `Sean Goedecke`, `CNBC Finance`, `CSS-Tricks` hepsi **200 OK**! (`AIHOT-Daily` 406 döndü) | **EKLE (P0)** — neredeyse sıfır emekle çok yüksek teknik/bilim/güvenlik kalitesi |
| **GitHub Repo Releases API** | ✅ **200 OK** | `vllm-project/vllm`, `KiCad/kicad-source-mirror` çalıştı (Actions'ta `.atom` beslemesiyle API kotasız da izlenebilir!) | **EKLE (P1)** — `STM32`, `KiCad`, `RISC-V`, `vLLM`, `Rust`, `Zig`, `FreeCAD`, `Neovim` sürümleri için |
| **GDELT 2.0 DOC API** | ❌ **429 Too Many Requests** | Hem DE hem TR hem tekli `Germany` sorgusunda 429 döndü | **Şimdi ekleme** (paylaşımlı bulut IP'lerinde agresif hız limiti) |
| **Reddit anonim erişim** | ❌ **403 / 429 / 404** | `www.reddit.com` JSON (403), RSS (404/429), `old.reddit.com` HTML (403) hepsi engelli | **Ekleme** (OAuth veya proxy olmadan Actions'ta güvenilir değil) |
| **Mevcut sorunlu kaynaklarımız** | ❌ **403 / 503** | `PoliticoEU` (403), `Nature` (503) hâlâ erişilemiyor | Alternatif/yedek kaynak veya sağlık takibi ekle |

### 2.2 Kendi Kodumuzda Yakalanan Gerçek Hata (`araclar/topla.py` satır 191)

Horizon'un `src/processing/deduplication.py` içindeki `deduplication_url_key()` işlevini bizim `topla.temiz()` ile aynı URL çiftlerinde çalıştırdığımızda **kritik bir hata** ortaya çıktı:

```text
Girdi:   "https://example.com/haber?utm_source=rss&id=777"
topla.temiz(): "https://example.com/haber"    <-- &id=777 parametresini de SİLİYOR!

Girdi A: "https://Example.COM/haber/123/?utm_source=x&id=5"
Girdi B: "https://example.com/haber/123?id=5&fbclid=abc"
  topla.temiz() eşleşti mi?   False
  Horizon key eşleşti mi?     True -> ('https', 'example.com', None, '/haber/123', 'id=5')

Girdi A: "https://example.com/story?id=42&mc_cid=xyz#section2"
Girdi B: "https://example.com/story?id=42&igshid=123"
  topla.temiz() eşleşti mi?   False
  Horizon key eşleşti mi?     True -> ('https', 'example.com', None, '/story', 'id=42')
```

Bu hata yüzünden `topla.py` bazı haberlerde gerçek `id=` parametresini kaybedip URL'yi bozuyor, bazılarında ise `fbclid`/`gclid`/`igshid`/`mc_cid` yüzünden aynı haberi iki farklı olay gibi sayıyor!

---

## 3. Horizon'dan ALINACAK ve ALINMAYACAK Özellikler

### Alınacak Altın Fikirler (Yüksek Etki, Bizim Felsefeyle Tam Uyumlu)

1. **Çok açılı haber yapısı (Profile-driven Enrichment Blocks):**
   - Horizon'un 6 profilinden bizim okuyucu ve bölümlerimize uyan **5 editöryel profil** çıkarabiliriz:
     - `hayat-ve-hak` (tüketici, yasa, ücret, ulaşım): `ozet` + **`etki`** (bugün sana ne değişiyor / yapılacak somut iş) + `arkaplan` (önce neydi?)
     - `teknoloji-ai` (`tech-news` + `tech-blog`): `ozet` + **`arkaplan`** + **`etki`** + **`topluluk`** (HN/Bluesky/Mastodon tartışmaları)
     - `bilim-arastirma` (`science-news`): `ozet` + **`kanit_notu`** (çalışma türü: hücre/hayvan/insan/ön baskı, örneklem, belirsizlik, sınırlar) + `arkaplan`
     - `ekonomi-finans` (`finance-news`): `ozet` (baz çizgisi + birim + dönem + gerçekleşen/tahmin ayrımı) + **`etki`** (hanehalkı/öğrenci/ETF etkisi)
     - `derin-okuma` (`tech-blog` — `LWN`, `Sean Goedecke`, `Brendan Gregg`, `SemiAnalysis`): `sorun` + `cozum` + `cikarim`
   - **Kritik kural (Horizon'dan aynen alınmalı):** Alt bloklar **isteğe bağlı (`optional`)**. Kanıtı olmayan blok **asla uydurulmaz, tamamen atlanır**. *"Yorum yoktu / kaynak belirtmedi"* gibi dolgu cümleleri yasaktır.

2. **Üstte 10 saniyede taranabilen "Bugünün Özeti / Hızlı İndeks" şeridi (`overview_en.png` fikri):**
   - Apple Newsroom estetiğini bozmadan, manşet kartının hemen altında veya yanında (ince çizgili, kompakt, **Pro/Basic duyarlı**): en önemli 6–10 gelişmenin tek satırlık atlama listesi (`#haber-N` çapaları + küçük bölüm rozeti). Okuyucu 91 madde arasında kaybolmadan 10 saniyede günün haritasını görür.

3. **Yerel BM25 "Önceki Sayılarda Ne Vardı?" (`history_search`) — Keşif ve Değişim Takibi:**
   - Mevcut *"önceki sayıları okuma"* kuralımız kopya/halüsinasyon önlemek için harika. **Bunu bozmadan** şöyle birleştiriyoruz: `history_search` yalnız **ajanın gördüğü keşif ipucu** olarak çalışır (`gh-pages/archive/` HTML'lerinden değil, `taslak` veya `veri` dalında saklanan kompakt `gecmis_indeks.jsonl` başlık+URL+özet+tarih dosyasından BM25 ile ilk 3 adayı döner).
   - Kullanım kuralı: aynı ürünün önceki sürümü, aynı krizin önceki aşaması veya aynı yasanın/fiyatın önceki tutarıysa *"önceki aşamadan bu yana ne değişti?"* bağlamını kurmak için **yeni kaynakla doğrulanarak** yazılır. Alıntı `source_refs` gibi işaretlenir; eski sayı bağımsız doğrulama sayılmaz.

4. **Topluluk Tartışması & Çoklu Bakış Açısı (`comments` katmanı):**
   - `topla.py`'ye **HN Firebase top-5 yorum** çekme (`hn_yorumlar`) eklenir; Bluesky/Mastodon'da yüksek etkileşimli uzman tepkileri `topluluk` alanına aday olur.
   - `taraflar` görsel türü zaten bizde var; şimdi buna **yapısal metin karşılığı** (`topluluk` alt bloğu + *"kim neye itiraz ediyor, gerçek deneyim ne?"*) eklenmiş olur.
   - `The-Daily-Briefing.md`'ye açık kural: yorum/sosyal medya görüşleri **olgu değil görüştür**, kaynağa atfedilir, popülerlik = doğruluk değildir.

5. **Kaynak Genişletme + Sağlık İzleme (`HorizonHub` fikrinin kişisel sürümü):**
   - 10 adet canlı testte `200 OK` veren yüksek sinyalli RSS + GitHub Releases `.atom` + **Bluesky (DE/TR/AI arama + uzman hesaplar)** + **Mastodon (`ard.social`, `social.bund.de`, `mastodon.social`)**.
   - `veri` dalında **`kaynak_saglik.json`** tutulur: her akışın ardışık hata sayısı, son başarılı tarih, `KESIK` oranı, son 14 günde `olaylar.json` ve yayımlanan sayılara katkı oranı (**SNR** = seçilen haber / toplanan aday). 5 gün üst üste ölen akış (ör. `PoliticoEU` 403) otomatik raporlanır.

6. **Mühendislik Sağlamlığı (sıfır dış bağımlılıkla!):**
   - `deduplication_url_key()` (düzeltilmiş `temiz()` + host/port/slash + `fbclid`/`gclid`/`igshid`/`_ga`/`mc_*`/`sara_ref`/`wt_mc`/`at_medium` temizliği).
   - `url_security.py` eşdeğeri: `safe_get()` (özel/loopback/link-local IP engeli, redirect başına doğrulama, **5 MiB byte sınırı**).
   - `retry.py` eşdeğeri: `Retry-After` (sayısal ve HTTP-date) bütçe kontrollü bekleme (en çok 60 sn) + **host başına seri kilit** (`aa.com.tr`, `tagesschau.de`, `wdr.de` gibi aynı sunucuyu eşzamanlı boğmamak için!).
   - `content.py` eşdeğeri: **`head-middle-tail` örnekleme** (%40 baş / %30 orta / %30 son) + `trafilatura.py`'deki BOM ve charset-superset (`iso8859-1 -> cp1252`) çözme mantığı.
   - `Feed` doğrulaması (`validate_feed`) + `FetchReport` (`success`, `empty`, `partial_failure`, `failure`).
   - **`unittest` birim testi paketi** (`testler/`): Horizon'un 88 testlik disiplinini sıfır dış bağımlılıkla bizim kritik fonksiyonlarımıza uygula (`temiz`, `grupla`, `sayilar`, `turkce_sayi`, `denetle`, `onem`, `sirala`, `kisa_sayi`, `piyasa` sıçrama filtresi, `harita` kırpma).

7. **Web Sitesi Okunabilirlik + Abonelik İyileştirmeleri:**
   - **Kompakt "Bugünün Özeti" atlama listesi** (Basic/Pro uyumlu).
   - **Haber kartında isteğe bağlı alt bloklar** (`Arka plan`, `Sana etkisi`, `Kanıt notu`, `Topluluk`): Apple Newsroom çizgisinde sade sol kenar çizgili / küçük etiketli; yalnız doluysa görünür; Basic'te isteğe bağlı daraltılmış veya sade `etki` tek satırı!
   - **Konu etiketleri + istemci taraflı filtre çipleri** (Pro modda: `Tümü`, `Günlük hayat`, `Teknoloji/AI`, `Ekonomi`, `Bilim`, `Güvenlik`, `Hızlı okuma`). Çevrimdışı, sıfır CDN, JS kapalıyken gizli.
   - **Otomatik `feed.xml` (RSS/Atom) üretimi** (`gh-pages/feed.xml` — dil bazlı `feed-tr.xml`, `feed-de.xml`, `feed-en.xml` opsiyonel): okuyucu isterse Feedly/NetNewsWire/Reeder'da da takip eder!
   - **Konuya göre opsiyonel Webhook bildirimi** (`yayin.yml` son adımında): yeni sayı canlıya çıkıp `canli()` doğrulandığında `ntfy.sh` / Discord / Telegram bot'a günün 3 ana başlığı + bağlantı. Secret yoksa tamamen atlanır (sıfır zorunlu yapılandırma!).

8. **AI Prompt Güvenliği & Tutarlılık:**
   - Horizon'un `EVIDENCE_RULES` + *"kaynakta yoksa 'kaynak belirtmedi' yazma, bölümü sessizce atla"* kuralı + `science-news` *"ilişkiyi nedenselliğe çevirme, göreli ve mutlak riski birlikte ver"* kuralı + `tech-blog` *"yazarın iddiasını olgu gibi sunma"* kuralı `The-Daily-Briefing.md`'ye eklenmeli.
   - **Kategori/profil kotası (`digest.category_groups`)**: `uret.py`'nin `basic()` kesitinde zaten bölüm başı 3 sınırı var; bunu `topla`/`olaylar` tarafında **profil kotasıyla** destekleyerek tek bir gündemin (ör. sadece siyaset veya sadece AI) diğer tüm masaları bastırmasını önleyebiliriz.

### Alınmayacak Özellikler (Neden?)

- **`OpenBB`, `Playwright` X/Twitter kazıyıcı, `Apify`, `Firecrawl`/`Outcrawl`/`SpecStream`:** Ücretli API anahtarı veya ağır tarayıcı bağımlılığı gerektirir; bizim "sıfır anahtar, sıfır pip paketi" avantajımızı bozar.
- **`GDELT` ve anonim `Reddit`:** Canlı testte sırasıyla `429` ve `403`/`429` ile engellendi.
- **`WeChat`, `Feishu`, `WeCom`, `OpenCC` (Çince), Jekyll Cayman teması:** Kullanıcının dil/platform ekosistemine ve Apple Newsroom tasarım kalitesine uymuyor.
- **Horizon'un tam `LiteLLM`/OpenAI SDK boru hattı:** Antigravity'nin ücretsiz/abonelikli ajan kotası + GitHub Actions mimarisi hem daha ucuz hem de çok daha yüksek doğruluk sağlıyor. (`MCP` sunucusu ise ancak ileride harici masaüstü Claude/Codex gibi araçlarla doğrudan kullanılmak istenirse düşünülebilir — şu an gereksiz.)

---

## 4. `opendatalab/MinerU` (4.5) İncelemesi: Belge Zekâsı ve Birincil Kaynak Derinliği

Horizon **haber kaynakları ve çok açılı anlatım** sorununu çözerken, **MinerU 4.5** tamamen farklı ve kritik bir boşluğu dolduruyor: **resmî PDF'ler, tablolar, çok sütunlu raporlar, formüller ve taranmış belgeler**.

### 4.1 Canlı Kanıt: Bizim Bugünkü PDF Kör Noktamız (`2026-12-28`)

Bugünkü `veri/adaylar.tsv` dosyasında **4 doğrudan PDF bağlantısı** vardı:
- `https://www.resmigazete.gov.tr/eskiler/2026/12/20261228-6.pdf` (**T.C. Resmî Gazete**)
- `https://www.resmigazete.gov.tr/eskiler/2026/12/20261227-3.pdf` (**T.C. Resmî Gazete**)
- `https://www.resmigazete.gov.tr/eskiler/2026/12/20261227-4.pdf` (**T.C. Resmî Gazete**)
- `https://assets.kad8.com/vistara_camera_ready.pdf` (Lobsters araştırma makalesi)

`araclar/topla.py` içindeki mevcut `get()` + `duz()` işlevini canlı olarak `20261228-6.pdf` üzerinde çalıştırdığımızda sonuç:

```text
HTTP: 200 | Content-Type: application/pdf | Boyut: 123.084 bayt | PDF header: %PDF-1.4
topla.get + duz ilk 160 karakter:
'%PDF-1.4 % 5 0 obj > endobj xref 5 38 0000000016 00000 n 0000001277 00000 n ...'
```

Yani **Resmî Gazete tebliğleri, BGBl, Bundestag Drucksachen, ECB/Fed/Bundesbank/TCMB raporları, Destatis/ifo/TÜİK bültenleri, mahkeme kararları, Apple güvenlik belgeleri ve `HF-Makaleler` arXiv PDF'leri** bugünkü `topla.py` ve `dogrula.yml` içinde **ikili çöp metin** olarak okunuyor ve kanıt doğrulamasından geçemiyor.

### 4.2 MinerU 4.5'in Mimarisi, Donanım ve Lisans Sınırları

| Özellik | Gerçek Durum (MinerU 4.5 kaynak kodu) | Bizim Sistemimize Uygunluk |
| --- | --- | --- |
| **4 Kademeli Çözümleme (`tiers`)** | `flash` (yerel/native PDF, Office, HTML, MHTML, CSV, EPUB → **`DocVortex`** kullanır, **model indirmez**), `basic` (~400 MB küçük ONNX CPU modeli, OmniDocBench 1.6 **93,07**), `standard` (küçük model + VLM, **95,71**), `advanced` | GitHub Actions `ubuntu-latest` (**4 vCPU, 16 GB RAM, GPU yok**) için MinerU'nun kendi önerisi: **`flash`** (sıfır model) ve **`basic`** (4–11 çekirdek CPU)! `standard`/`advanced` GPU ister, Actions'ta **uygun değil** |
| **Güven Eşiği Yönlendirmesi** | `flash` modunda `layout_confidence_threshold = 0.90`: yalnız güven skoru `0.90`'ın altındaki sayfalara ağır düzen modeli çalıştırır (`tiers.md`) | **Altın desen:** önce ucuz yerel PDF çıkarımı, yalnız taranmış/bozuk sayfada ağır OCR! |
| **Çok Dilli FTS5 Arama** | `005_fts_multilingual_tokenizer.sql`: Python'un gömülü **`sqlite3` FTS5** motoruyla `tokenize="unicode61 remove_diacritics 2 categories 'L* N* Co Mn Mc'"` | **Sıfır pip bağımlılığı!** Horizon'un `history_search` BM25 indeksini elle yazmak yerine doğrudan **stdlib `sqlite3` FTS5** ile kurabiliriz (Almanca `ä/ö/ü`, Türkçe `ş/ğ/ç/ö/ü` otomatik katlanır; `ı`/`ß` için küçük ön-dönüşüm yeter) |
| **Sayfa / Blok Konumlandırıcı (`locator`)** | `doc:<id>/tier:<tier>/page:7/block:3` biçimi + `bbox` (`0–1000` normalize, bilinmiyorsa `null`, yerel dosya yolu **asla sızdırılmaz**) | **`kanit.tsv`'ye sayfa/blok atfı!** 40 sayfalık Resmî Gazete veya TCMB raporunda `"url#page=7"` düzeyinde doğrulanabilir kanıt |
| **Kademeli Okuma (`next_request`)** | Varsayılan ilk 10 sayfa + `--limit 30000` karakter bütçesi + `page_range` / `after` imleci | Uzun rapor/yasa okurken Antigravity bağlam penceresini patlatmadan bölüm bölüm okuma |
| **Tablo ve Formül Çıkarma** | `TableStructureRec` + `LynxTSR` (birleşik hücreli karmaşık tablolar → Markdown/HTML) + `PP-FormulaNet` (LaTeX/Unicode formüller) | **Haber grafiği üretim hattımız için dev sıçrama:** Destatis/TCMB/TÜİK/ifo/seçim PDF tablolarından doğrudan doğrulanmış `cubuk`, `sutun`, `cizgi`, `karsilastir` grafiği! |
| **Desteklenen Formatlar** | `pdf`, görseller, `doc/docx/ppt/pptx/xls/xlsx/rtf/odt/ods/odp`, `html/mhtml`, `csv/tsv`, `epub`, `ofd` (`filetypes.py`) | Haberlerde bağlantısı verilen resmî **Excel/XLSX tabloları, DOCX tebliğleri ve MHTML arşivleri** de okunabilir |
| **Bağımlılık Yükü** | `pyproject.toml` **40+ paket** (`onnxruntime`, `pypdfium2`, `pillow`, `numpy`, `fastapi`, `openai`, `modelscope`, `huggingface-hub`, `shapely` vb.) | Ana `araclar/` klasörümüz **0 pip bağımlılıklı kalmalı**; MinerU yalnız **izole bir Actions işinde** veya `uv tool` CLI'si olarak opsiyonel çalışmalı |
| **Lisans Şartı (`LICENSE.md`)** | **MinerU Open Source License** (Apache 2.0 + ek koşul): 100M MAU / \$20M aylık gelir altı serbest, **AMA Bölüm 2:** kamuya açık çevrim içi hizmette **MinerU kullanıldığını görünür biçimde belirtmek zorunlu** | Herkese açık GitHub Pages sitemizde MinerU kullanılırsa **altbilgide / `README.md` / `SISTEM.md`'de açık atıf** şart! (Sadece `docvortex` veya `pypdf` kullanılırsa onların lisansları ayrı kontrol edilmeli) |
| **İlgili Ekosistem Araçları** | MinerU README'de bağlantılı: **`docvortex`** (yerel PDF/Office motoru), **`magic-html`** (karmaşık web sayfası çıkarıcı), **`Dingo`** (AI veri kalitesi denetleyicisi) | `magic-html`, `trafilatura`'ya alternatif olarak `ACILAMADI`/gürültülü HTML testlerinde denenebilir |

### 4.3 MinerU'dan ALINACAK ve ALINMAYACAK Özellikler

**Alınacaklar:**
1. **PDF ve resmî belge desteği (`Content-Type: application/pdf` veya `.pdf`):** `topla.py`/`denetim.py` artık `%PDF-` dosyalarını metin sanmayacak; önce **`flash` düzeyinde yerel PDF çıkarma** (`pypdfium2`/`docvortex` veya `mineru-kit parse --tier flash`), yalnız metin çıkmayan/taranmış PDF'te (ör. taranmış Resmî Gazete eki veya mahkeme kararı) izole `basic` OCR (~400 MB önbellekli ONNX CPU).
2. **`kanit.tsv` ve sitede sayfa/blok düzeyinde birincil kaynak atfı:** `kanit.tsv` isteğe bağlı 4. sütun `sayfa:N` alabilir; sitede Resmî Gazete/Merkez Bankası/makale bağlantılarının yanında sade `(s. 7)` göstergesi ve doğrudan `#page=7` bağlantısı! Bu, sıradan haber agregatörleriyle aramıza **dev bir güven farkı** koyar.
3. **Python stdlib `sqlite3` FTS5 çok dilli geçmiş indeksi:** Horizon'un `history_search` fikrini MinerU'nun `unicode61 remove_diacritics 2` şemasıyla birleştirerek **sıfır bağımlılıkla** Türkçe/Almanca/İngilizce aksan-duyarsız, BM25 sıralamalı arşiv araması!
4. **Kademeli okuma (`sayfa --sayfa 1-5 --limit 25000`):** Uzun PDF'leri (Bundesbank, TCMB, arXiv, EU AI Act) `next_request` imleciyle bütçe aşmadan parça parça okuma komutu (`brifing.py belge URL`).
5. **Resmî PDF tablolarından doğrudan doğrulanmış grafik:** Merkez bankası/Destatis/TÜİK/seçim PDF tablolarının yapısal Markdown/JSON olarak çıkarılması → `cubuk`, `sutun`, `degisim`, `karsilastir` grafiklerine sıfır kopyalama hatasıyla beslenmesi.
6. **Kod hijyeni ve sağlamlık desenleri (`invariants.md`, `ftfy`, `json-repair`):**
   - Bilinmeyen/geçersiz koordinat veya değerde `[0,0,0,0]` gibi sahte değer yerine `null` kullan.
   - `locator` veya hata mesajlarında yerel dosya yolu sızdırma.
   - `cp1254`/`iso8859-1` mojibake karakterleri için küçük UTF-8 onarım kontrolü.

**Alınmayacaklar:**
- **MinerU WebUI (`mineru-webui`), FastAPI sunucusu, `vLLM`/`LMDeploy`, `standard`/`advanced` GPU VLM katmanı:** GitHub Actions ücretsiz CPU çalıştırıcısında aşırı ağır ve gereksiz.
- **Zorunlu uzak API (`mineru.net`):** Belgeleri/URL'leri izinsiz dış servise yüklememek için varsayılan olarak kapalı tutulmalı.
- **MinerU'yu `araclar/` çekirdeğinin zorunlu bağımlılığı yapmak:** Ana boru hattı **0 pip paketiyle** çalışmaya devam etmeli; PDF çözümleme isteğe bağlı bir eklenti/ayrı Actions adımı olarak izole edilmeli.
- **Bilimsel/PDF görsellerini doğrudan sayfaya gömmek:** Telif ve ağırlık riski nedeniyle şimdilik sitede yalnız kendi ürettiğimiz SVG grafik/tablolar kalmalı (WebP kırpma yalnız ileride lisanslı/kamu malı belgelerde düşünülebilir).

---

## 5. `Panniantong/Agent-Reach` (v1.6.3) İncelemesi: Çok Kanallı Erişim, Video/Ses ve Hata Dayanıklılığı

`Horizon` haber keşfi ve çok açılı anlatımı, `MinerU` resmî PDF ve tablo çözümlemesini çözerken, **`Agent-Reach` (v1.6.3)** ajanlara yönelik **tek tip CLI + JSON zarfı, video/altyazı ve ses çözümleme, GitHub bağlamı okuma ve katı hata/devre-kesici mimarisi** sunuyor. Kod tabanı temiz ve iyi korunmuş; ancak **çerez yeniden kullanımı, `CloakBrowser` ve sponsor proxy'ler** nedeniyle seçici davranmak şart.

### 5.1 Mimari ve Dikkat Çeken Mühendislik Desenleri

| Bileşen / Dosya | Agent-Reach Ne Yapıyor? | Bizim Sistemimize Uygunluk |
| --- | --- | --- |
| **Tek tip JSON zarfı ve `FINAL_CODES`** (`runtime/result.py`) | Her komut tek satır JSON döner (`{schema_version, ok, channel, action, backend, items, meta, error}`). `FINAL_CODES = {NOT_FOUND, BAD_INPUT, PLATFORM_BLOCKED, RATE_LIMITED, NEED_LOGIN, BUSY}`: bu hatalarda **başka arka uca geçilmez ve tekrar denenmez**. | **Altın desen!** `brifing.py` alt komutları ve `topla.py` ağ çağrıları için deterministik hata sınıflandırması (403/CAPTCHA/429'da boşa yeniden deneme yok). |
| **Devre kesici (`backend_health` + `cooldowns`)** (`runtime/dispatch.py`) | Geçici hatalarda yalnız sorunlu arka ucu duraklatır (`TIMEOUT: 60 sn`, `UPSTREAM_BROKEN: 120 sn`, `NEED_SETUP: 60 sn`), `RATE_LIMITED` gelince kanalı **3600 sn** soğutmaya alır. Teşhis kaydına **sorgu, sonuç, çerez veya ham metin yazılmaz**. | **Doğrudan uyarla:** `kaynak_saglik.json` içine `son_hata_kodu` ve `bekleme_bitis` alanı; bozuk/hız-sınırlı kaynak koşuyu 40–50 dk şişirmez. |
| **Çevrimdışı `doctor` + `regressed` takibi** (`runtime/manage.py`) | `doctor` sıfır ağ çağrısıyla yerel durumu okur, `check` canlı test yapar. `fingerprint()` sürüm + `code_signature()` + araç sürümleri + proxy değişince eski geçer notları iptal eder. **`regressed: true`**, *"önceki kontrolde çalışıyordu, şimdi bozuldu"* alarmıdır. | **Çok değerli:** `topla_out.txt` sonunda yalnız *"hatalı"* listesi yerine **"yeni bozulan akışlar (`regressed`)"** uyarısı. |
| **Önce açık web + `_readable()` duvar algılayıcısı** (`runtime/public_web.py`) | Giriş duvarı/boş kabuk sayfalarını (`title`-only, `please sign in`, `access denied`, `security verification`) eler ve sonuçta dürüstçe **`completeness_verified: false`** bayrağı döner. | **`denetim.py` için kritik!** HTTP 200 dönüp aslında *"Oturum açın"* / *"Güvenlik doğrulaması"* kabuğu veren sahte başarıları yakalar (*aşağıdaki regex hatası düzeltilerek*). |
| **Web yedek okuyucu (`web.py`)** | `r.jina.ai` (`Accept: text/plain`, 5 MiB sınır, `_is_antibot_page()`, `_jina_target_status()` ile 404/410 ayrımı) + ücretsiz barındırılan `mcp.exa.ai/mcp` (`_EXA_LIMIT_RE` metin içi kota algılama). | **Desen alınır, anonim servis alınmaz** (canlı testte paylaşımlı bulut IP'sinde ikisi de engellendi/kotalandı; bkz. 5.2). |
| **YouTube altyazı + ses çözme** (`channels/youtube.py`, `transcribe.py`) | `yt-dlp` ile altyazı önceliği: **1) insan yazımı manuel → 2) konuşulan dilde otomatik (`-orig`) → 3) varsayılan dil → 4) en son makine çevirisi** (YouTube makine çevirisinde daha hızlı 429 veriyor!). `vtt_to_text()` tekrarlayan WebVTT satırlarını temizler. İsteğe bağlı `ffmpeg` (mono 16kHz 32kbps, max 512 MiB / 4 sa / 24×10 dk parça) + Groq/OpenAI Whisper (`allow_provider_fallback=False`). | **Yüksek editoryal değer:** Basın toplantıları, ECB/Fed/TCMB/Bundestag, Apple keynote ve 40C3 konuşmalarını metne döküp birincil kaynak yapmak için ideal (izole opsiyonel eklenti). |
| **GitHub README + Issue/PR yorumları** (`channels/github.py`) | `gh api` öncelikli, ardından `api.github.com` yedekli (60/sa anahtarsız). Repo bilgisi + **raw README (50K karakter)** veya issue/PR gövdesi + **ilk 50 yorum**! (`GH_TELEMETRY=false` temiz hijyeniyle.) | **`github` bölümümüze derinlik katar:** yalnız 1 satırlık repo açıklaması yerine *"ne çözüyor, lisansta/kullanımda geliştiriciler neye itiraz ediyor?"* bağlamı. |
| **TLS EOF → yerel `curl` yedeği** (`channels/v2ex.py`) | Python `urllib` zaman aşımı, `IncompleteRead` veya OpenSSL `UNEXPECTED_EOF_WHILE_READING` verdiğinde **sertifika doğrulamasını kapatmadan** tek seferlik yerel `curl --proto =https` yedeği. | **Pratik ve temiz:** Bazı Avrupa/Türkiye haber sitelerinde görülen `urllib` TLS EOF kopmalarını güvenliği delmeden azaltır. |
| **Sertleştirilmiş URL/gizlilik yardımcıları** (`utils/url.py`, `utils/text.py`) | `inet_aton` kısayol IP'leri (`127.1`, `2130706433`, `0x7f000001`), `.internal`/`.lan`/`.local`/`metadata.google.internal` engeli, `host_matches()` (sahte alt alan adı/`@` koruması) ve `scrub_url_credentials()` (URL kullanıcı bilgisi ve `api_key`/`token`/`sig`/`cookie` maskeleme). | **Sıfır bağımlılıkla doğrudan `araclar/` içine kopyalanabilecek/uyarlanabilecek** 150 satırlık güvenlik standardı. |

### 5.2 Canlı Test ve Yerel Yardımcı Deneyleri (28 Aralık 2026)

Bu sanal makinede (`yt-dlp`, `ffmpeg`, `deno` kurulu değil; `node`, `curl`, `gh` mevcut; sistem Python'unda `PyYAML` yok) sıfır kimlik bilgisiyle çalıştırdığımız testler:

| Test / Uç Nokta | Sonuç | Gerçek Bulgu | Karar |
| --- | --- | --- | --- |
| **`r.jina.ai` anonim** (`example.com` ve `python.org/about/`) | ❌ **HTTP 401** | `"You have been blocked from performing anonymous queries: suspicious activities were observed previously from your IP address."` (Paylaşımlı bulut/datacenter IP'si engelli!) | **Çekirdeğe ekleme** — yalnız isteğe bağlı `JINA_API_KEY` varsa yedek olabilir |
| **`mcp.exa.ai/mcp` ücretsiz barındırılan MCP** | ⚠️ **HTTP 200 ama kotalı** | JSON-RPC yanıtında `_meta: {"ai.exa/rateLimited": true}` (`"You've hit Exa's free MCP rate limit"`). **Önemli ders:** HTTP 200 ≠ başarı! | **Çekirdeğe ekleme** — yalnız isteğe bağlı API anahtarıyla + gövde içi hata taramasıyla |
| **`api.github.com/repos/yt-dlp/yt-dlp` + `/readme`** | ✅ **200 OK (395 ms)** | JSON meta verisi ve ham README sıfır anahtarla temiz geldi (Actions'ta yerleşik `GITHUB_TOKEN` ile 5.000/sa kota). | **EKLE (P1)** — `github` bölümü derinleştirme |
| **YouTube resmî RSS** (`videos.xml?channel_id=...`) | ✅ **200 OK** | `Tagesschau` (**171 ms**, canlı + Sondersendung başlıkları) ve `OpenAI` (**195 ms**, `GPT-6.3 Astra`) sıfır anahtarla çalıştı! *(Tahminle denediğimiz ECB/Bundesbank channel ID'leri 404 döndü; eklemeden önce gerçek ID doğrulanmalı.)* | **EKLE (P1)** — resmî/keynote kanallar |
| **`api.media.ccc.de/public/events/recent`** *(bonus keşif)* | ✅ **200 OK (1046 ms)** | **40C3** konuşmaları canlı ve anahtarsız döndü (`40c3-2700-hacking-the-human-code-...`). Almanca teknoloji/güvenlik için altın kaynak! | **EKLE (P1)** — `MUH`/`GUV` masası |
| **`v2ex.com/api/topics/hot.json`** | ✅ **200 OK (120 ms)** | Desen doğrulandı; Çince geliştirici forumu olduğu için editoryal kapsamımıza alınmayacak. | **İçerik alma, `curl` TLS desenini al** |
| **`scrub_url_credentials()`** *(doğrudan kaynak koddan test)* | ✅ **Geçti** | `https://user:s3cret@...?api_key=ABCDEF&ok=1` → `https://***@...?api_key=***&ok=1`; `#sig=999` → `#sig=***`. | **EKLE (P0)** — hata log güvenliği |
| **`vtt_to_text()`** *(doğrudan kaynak koddan test)* | ✅ **Geçti** | `<c>Hello</c> world` + tekrarlayan satır + `NOTE metadata` → `'Hello world\nNext sentence.'`. | **EKLE (P2)** — sıfır bağımlılıklı altyazı temizleyici |
| **`_readable()`** *(doğrudan kaynak koddan test)* | ⚠️ **BUG YAKALANDI!** | `login-only` (`False`), `title-only` (`False`), `Access Denied` (`False`), normal ve Almanca `"Anmeldung zur Konferenz"` (`True`) doğru çalıştı; **AMA** `{"title": "Just a moment... - Example", "text": "Checking your browser..."}` → **`True` döndü!** Neden: `public_web.py:41` regex'i `just a moment` hemen ardından `[-|·:]` bekliyor, `...` karakterini atlıyor! | **Düzeltip al (P0):** `(?:\s*[-|·:…]|\.{3}|$)` + gövde içi challenge taraması ekle |

### 5.3 Agent-Reach'ten ALINACAK ve ALINMAYACAK Özellikler

**Alınacaklar:**
1. **Sahte-200 / giriş-duvarı / anti-bot algılayıcı (`denetim.py` + `topla.py`):** `_readable()` (*`...` regex hatası düzeltilmiş ve gövde taraması eklenmiş*), `_is_antibot_page()`, `_jina_target_status()` mantığı ve `completeness_verified: false` dürüstlük bayrağı.
2. **Hata taksonomisi, `FINAL_CODES`, devre kesici ve `regressed` izleme:** `topla.py` ve `kaynak_saglik.json` içine `TIMEOUT`/`RATE_LIMITED`/`PLATFORM_BLOCKED`/`NOT_FOUND`/`UPSTREAM_BROKEN` ayrımı, 1 saatlik kanal soğutma ve *"önceki koşuda sağlamdı, şimdi bozuldu (`regressed`)"* uyarısı.
3. **Sıfır bağımlılıklı güvenlik ve ağ sağlamlığı:** `inet_aton` kısayollu SSRF kontrolü, `host_matches()`, `scrub_url_credentials()` ve `urllib` → yerel `curl --proto =https` TLS EOF yedeği.
4. **`brifing.py` için makine-okur JSON zarfı (`--json`):** Gözetimsiz A/B ajanlarının serbest metin ayrıştırmak yerine `ok`, `error.code`, `error.hint` ile kesin dallanması.
5. **YouTube resmî RSS + `media.ccc.de` + izole `yt-dlp` altyazı hattı:** Basın toplantısı, merkez bankası açıklaması, Bundestag/Apple/40C3 videoları için önce resmî RSS/API (`0` bağımlılık), seçilen önemli videolarda izole `yt-dlp` ile **manuel → `-orig` → makine çevirisi en son** önceliğinde altyazı + saf Python `vtt_to_text()`. *(Whisper ses çözümlemesi yalnız kullanıcı Groq/OpenAI anahtarı eklerse opsiyonel açılır.)*
6. **GitHub README + Issue/PR tartışma derinliği:** `github` bölümündeki öne çıkan repoların raw README özeti ve ilgili sürüm/issue yorumlarının eklenmesi (Actions `GITHUB_TOKEN` ile rahat kota).

**Alınmayacaklar:**
- **Çerez yeniden kullanımı, yerel Chrome CDP ve `OpenCLI` kanalları** (`twitter`, `reddit`, `facebook`, `instagram`, `linkedin` girişli arama, `xiaohongshu`, `boss`): Hesap kısıtlaması, ToS ve açık GitHub reposunda gizli bilgi sızdırma riski yüksek. *(Zaten `twitter.py` de `twitter-cli`'nin sessizce tarayıcı çerezi okuduğunu not ederek reddetmiş.)*
- **`CloakBrowser` (`docs/cloakbrowser.md`):** Wrapper'ı değil ama **tarayıcı ikilisi ayrı, MIT olmayan lisansa (`BINARY-LICENSE.md`) sahip**; şeffaf ve açık kaynaklı haber hattımıza uymuyor.
- **Sponsor anti-bot/CAPTCHA proxy servisleri (`BrightData`, `RapidProxy`, `BrowserAct`):** CAPTCHA/bot duvarı aşma yaklaşımlarını kesinlikle benimsemiyoruz.
- **Çince odaklı platformlar (`bilibili`, `v2ex`, `xueqiu`, `xiaoyuzhou`) ve ücretli `Agent Reach Cloud` MCP.**
- **Anonim `r.jina.ai` veya anonim `mcp.exa.ai/mcp`'ye güvenmek:** Canlı testte ikisi de paylaşımlı bulut IP'sinde başarısız/kotalı oldu; yalnız kullanıcı anahtar tanımlarsa opsiyonel yedek olabilir.
- **PyPI `agent-reach` paketi:** Upstream README'nin açık uyarısı var — PyPI'deki aynı adlı paket bu proje değildir (kurulacak olsa dahi yalnız GitHub kaynağından/release'ten incelenmeli).

---

## 6. Birleşik Aşamalı Uygulama Planı (Horizon + MinerU + Agent-Reach, P0 → P3)

Her aşama bağımsız test edilebilir, geri alınabilir ve üretim sistemini bozmadan `main` + `taslak` workflow senkronizasyonuyla devreye alınabilir.

### Aşama P0 — Hızlı Kazanımlar ve Kritik Hatalar (1–2 oturum, yüksek getiri / düşük risk)

1. **`araclar/topla.py` URL temizleme düzeltmesi (`temiz()` → `url_anahtari()`):**
   - `urlsplit` ile yalnız izleme parametrelerini (`utm_*`, `fbclid`, `gclid`, `igshid`, `msclkid`, `ttclid`, `twclid`, `li_fat_id`, `_ga`, `mc_cid`, `mc_eid`, `dclid`, `vero_id`, `wt_mc`, `at_medium`, `sara_ref`, `xtor`, `traffic_source`) temizle; `id=`, `p=`, `article=` gibi gerçek parametreleri koru!
   - Host küçük harf, varsayılan port (`:80`/`:443`) ve sondaki `/` normalizasyonu ekle.
2. **Güvenli indirme + hız limiti + hata hijyeni (`araclar/ag.py` veya `topla.py` içinde ~120 satır):**
   - `Retry-After` bütçe kontrolü (en çok 60 sn, sayısal veya HTTP-date) + host başına seri kilit (`threading.Lock` dict — `aa.com.tr`, `tagesschau.de`, `wdr.de` için).
   - 5 MiB byte sınırı + redirect başına public IP doğrulaması (`inet_aton` kısayolları ve `.internal`/`.lan`/`metadata.google.internal` engeli dahil — `Agent-Reach utils/url.py` + `Horizon url_security.py`) + `host_matches()`.
   - `scrub_url_credentials()` ile tüm hata/log mesajlarında URL parola/anahtar/token maskeleme.
   - `urllib` TLS EOF / `IncompleteRead` durumunda **sertifika doğrulamasını koruyarak** tek seferlik `curl --proto =https` yedeği (`v2ex.py` deseni).
   - `topla.sayfa()` içine BOM + charset-superset (`iso8859-1 -> cp1252`) çözme, mojibake temizliği ve `head-middle-tail` (%40/%30/%30) örnekleme (`--tam` opsiyonuyla tam metin korunur).
   - `Content-Type: application/pdf` veya `%PDF-` imzasını tanı: binary PDF'i HTML gibi çözüp çöp üretme.
   - **Sertleştirilmiş `_readable()` + `_is_antibot_page()`** (`Agent-Reach` `...` regex hatası düzeltilerek + gövde taramasıyla): sahte HTTP 200 giriş/doğrulama kabuklarını yakala, `ACILAMADI` raporunda gerçek neden kodunu (`PLATFORM_BLOCKED`/`NEED_LOGIN`/`RATE_LIMITED`/`TIMEOUT`) ayır.
   - Daha iyi tarayıcı uyumlu `Accept`/`Accept-Language` başlıkları (14 adet `ACILAMADI` sayısını düşürmek için; **CAPTCHA/bot engeli aşmadan**).
3. **Canlı testte `200 OK` veren 10 yüksek sinyalli RSS + GitHub Releases `.atom` eklenmesi:**
   - `TEK`/`MUH`/`GUV`/`BILIM`/`EKO` masalarına: `LWN.net`, `Krebs on Security`, `Schneier on Security`, `Quanta Magazine`, `Brendan Gregg`, `vLLM Blog`, `SemiAnalysis`, `Sean Goedecke`, `CNBC Finance`, `CSS-Tricks`.
   - `MUH`/`TEK`/`AI` masalarına sıfır-API-kotalı GitHub `.atom` sürümleri: `vllm-project/vllm`, `KiCad/kicad-source-mirror`, `rust-lang/rust`, `ziglang/zig`, `neovim/neovim`.
   - **Bilinen pürüz temizliği:** `araclar/uret.py`'de tanımlı olup çağrılmayan `piyasa_notu()` için karar ver (çağır veya kaldır) ve `sablon/ornekler.json`'daki eski 15 `"kaynak": 0|1` alanını temizle.
4. **Sıfır bağımlılıklı `unittest` test paketi (`testler/`):**
   - `test_url_ve_grupla.py`, `test_denetim.py` (*`_readable` Cloudflare `...` testi dahil!*), `test_uret.py`, `test_piyasa_ve_kisa.py`, `test_ag_guvenlik.py` (`scrub_url_credentials`, `inet_aton` SSRF, `host_matches`) + GitHub Actions PR/push testi (yalnız `testler/**`, `araclar/**`, `sablon/**` değiştiğinde koşar).
5. **README `docs/onizleme.png` yenileme** (masaüstü kartı ve telefon çerçevesi çakışmasını düzelt).

### Aşama P1 — Kaynak Çeşitliliği, Topluluk Sesleri, PDF/Video Birincil Kaynak ve Kaynak Sağlığı (2–3 oturum)

1. **`topla.py` içine Bluesky, Mastodon, YouTube RSS ve `media.ccc.de` toplayıcıları (sıfır API anahtarı, saf `urllib`):**
   - **Bluesky (`bluesky()`):** `public.api.bsky.app` üzerinden uzman hesaplar (`heise.de`, `simonwillison.net`, `netzpolitik.org` + doğrulanacak DE/TR gazeteci/kurum hesapları) VE `api.bsky.app` üzerinden DE/TR/EN günlük hayat & AI aramaları (`Deutschlandticket`, `BAföG`, `Kindergeld`, `TCMB`, `enflasyon`, `40C3`, `AI benchmark`).
   - **Mastodon (`mastodon()`):** `@tagesschau@ard.social`, `@bsi@social.bund.de`, `@bundesregierung@social.bund.de` ve `#opensource@mastodon.social` (402/422 verirse sessizce atla, `kaynak_saglik.json`'a yaz).
   - **YouTube resmî RSS** (doğrulanmış `Tagesschau`, `OpenAI` + eklenecek doğrulanmış ECB/Bundesbank/TCMB/Anthropic/Google DeepMind channel ID'leri) ve **`api.media.ccc.de/public/events/recent`** (40C3 ve Almanya güvenlik/teknoloji konuşmaları).
2. **Hacker News top-5 yorum + GitHub README/Issue yorum toplama:**
   - HN: Algolia'dan seçilen ilk 15–20 yüksek puanlı başlık için `hacker-news.firebaseio.com/v0/item/{id}.json` üzerinden ilk 5 `kids` yorumunu çek (500 karakter sınır, HTML temizleme, `deleted`/`dead` atlama).
   - GitHub (`github` bölümü): öne çıkan repolar için `api.github.com/repos/{owner}/{repo}/readme` (ilk bölüm) ve release/issue yorum özeti (Actions `GITHUB_TOKEN` ile 5.000/sa kota).
3. **PDF ve resmî belge okuyucu (MinerU `flash` / `DocVortex` + opsiyonel `basic` — izole katman):**
   - `dogrula.yml` içinde PDF bağlantıları (`resmigazete.gov.tr`, `bgbl`, `ecb`, `bundesbank`, `tcmb`, `destatis`, `arxiv`, `hfpaper`) tespit edildiğinde **hafif `docvortex` veya `pypdfium2` / `mineru-kit parse --tier flash`** ile **sayfa numaralı Markdown** çıkar.
   - `brifing.py belge URL --sayfa 1-5 --limit 25000` komutu: ajana MinerU'nun `next_request` / `locator` deseninde parça parça PDF okuma ve tablo çıkarma imkânı verir.
   - `kanit.tsv` isteğe bağlı 4. sütun: `sayfa:7` (doğrulayıcı alıntıyı doğrudan 7. sayfada arar; sitede kaynak bağlantısının yanında zarif `(s. 7)` ve `#page=7` çıkar).
   - **Lisans uyumu:** MinerU kullanılırsa `README.md`, `docs/SISTEM.md` ve altbilgide açıkça MinerU atfı eklenir.
4. **Kaynak sağlığı, devre kesici ve `regressed` izleme (`kaynak_saglik.json` — `veri` dalında):**
   - Her kaynak için: `son_basari`, `ardisik_hata`, `son_durum` (`ok`/`kesik`/`hata`), `son_hata_kodu` (`FINAL_CODES` dahil), `bekleme_bitis` (cooldown), `onceki_durum` (`regressed: true` alarmı için!), `son_30g_aday`, `son_30g_olay_katki`, `son_30g_yayin_secim` (SNR!).
   - `topla_out.txt` sonunda `yeni bozulan (regressed)` ve `3+ gündür erişilemeyen / düşen akışlar` tablosu (`PoliticoEU` 403, `Nature` 503 otomatik raporlanır).
5. **`denetle()` güncellemeleri + `brifing.py --json` zarfı:**
   - Yeni isteğe bağlı `etki`, `arkaplan`, `kanit_notu`, `topluluk` alt bloklarını çizgi yasağı (`CIZGI`), dil kontrolü (`dil_bul`), ortam notu (`ORTAM`), kopya kontrolü (9+ kelime) ve **sayı kanıt doğrulamasından** geçir.
   - `brifing.py` komutlarına isteğe bağlı `--json` çıkış zarfı (`{schema_version, ok, action, result, error: {code, message, hint}}`).

### Aşama P2 — Daha İyi Web Sitesi, Çok Açılı Haber, Video Altyazısı ve SQLite FTS5 Hafıza (2–3 oturum)

1. **İsteğe bağlı yapılandırılmış alt bloklar (`icerik.json` + `uret.py` + `sablon.html`):**
   - Mevcut `tr`/`de`/`en` alanları **%100 geriye uyumlu** kalır! Yeni isteğe bağlı alanlar (`[tr, de, en]`):
     - `etki`: *"Sana etkisi / Bugün yap"* — yalnız somut, kanıtlı tüketici/öğrenci/geliştirici/yatırımcı etkisi veya eylem varsa!
     - `arkaplan`: *"Bağlam"* — haberi anlamak için gereken önceki gelişme veya kısa kavram açıklaması.
     - `kanit_notu`: *"Kanıt gücü ve sınırı"* — bilim/araştırma/benchmark haberlerinde örneklem, ön baskı, hayvan/insan, kendi ölçümü/bağımsız ayrımı.
     - `topluluk`: *"Topluluk ne diyor?"* — HN/Bluesky/Mastodon/GitHub yorumlarındaki en yararlı deneyim veya itiraz (olgu değil görüş olarak atıflı).
   - **Görsel tasarım (`sablon.html`):** Apple Newsroom sadeliğini koru! Alt bloklar ince sol renkli çizgi (`2px`, nude palet uyumlu) + küçük `11–12px` üst etiketle akar. **Basic** görünümde kartlar sade kalır (varsa tek satırlık `etki` vurgusu görünür); **Pro** görünümde tüm dolu alt bloklar açılır.
2. **Üst "Bugünün Özeti / Hızlı İndeks" şeridi (`uret.py` + `sablon.html`):**
   - Manşet kartının hemen altında kompakt, 2 sütunlu (mobilde 1 sütunlu), en önemli 6–10 maddenin tek satırlık `#haber-N` atlama listesi + küçük kategori/ülke etiketi (`"Bugün 91 maddeden en önemli 8 gelişme"`). JS kapalıyken de çalışır.
3. **Konu filtreleme çipleri (Pro görünüm, çevrimdışı JS):**
   - `Tümü`, `Günlük hayat`, `Teknoloji/AI`, `Ekonomi`, `Bilim`, `Güvenlik` süzme çipleri (`data-cat` rozet gruplarından otomatik türetilir, sıfır ek veri!).
4. **Sayı-arası hafıza / değişim takibi (`gecmis_indeks.jsonl` + stdlib `sqlite3` FTS5 + `brifing.py gecmis SORGU`):**
   - Horizon'un `history_search` BM25 mantığı + **MinerU'nun FTS5 `unicode61 remove_diacritics 2` şeması** (Python stdlib `sqlite3`, sıfır pip paketi, Türkçe/Almanca/İngilizce aksan katlama).
   - Her `yayinla`/`hazir` tamamlanınca yalnız `tarih, baslik, url, ozet_300` eklenir (90 gün). `brifing.py gecmis "Deutschlandticket"` yalnız **değişim ipucu** döner; kanıt yine yeni birincil kaynaktır.
5. **İzole YouTube altyazı okuyucu (`brifing.py video URL`, opsiyonel `yt-dlp`):**
   - `Agent-Reach`'in **`manual` → konuşulan `auto`/`-orig` → varsayılan → makine çevirisi en son** önceliği + saf Python `vtt_to_text()`. Yalnız günün önemli basın toplantıları/keynote/40C3 videoları için çağrılır; `araclar/` çekirdeği **0 pip bağımlılıklı** kalır.
6. **5 Editöryel Profil Kuralları (`The-Daily-Briefing.md`):**
   - `hayat-ve-hak`, `teknoloji-ai`, `bilim-arastirma`, `ekonomi-finans`, `derin-okuma` (`tech-blog`) için net *"neyi yaz / neyi atla / kanıt sınırını nasıl söyle"* kuralları.

### Aşama P3 — Dağıtım, RSS, Bildirim, Taranmış OCR ve Opsiyonel Uzantılar (1–2 oturum)

1. **RSS / Atom yayını (`gh-pages/feed.xml`, `feed-tr.xml`, `feed-de.xml`, `feed-en.xml`):**
   - `uret.py` HTML üretirken aynı `icerik.json` verisinden geçerli Atom/RSS XML de üretir + `sablon.html` içine `<link rel="alternate">` + satır içi SVG favicon (`data:image/svg+xml`).
2. **Opsiyonel yayın bildirimi (`yayin.yml`):**
   - `canli()` başarılı olduğunda **eğer** `NOTIFY_WEBHOOK_URL` secret'ı tanımlıysa (ntfy.sh, Discord veya Telegram bot) günün 3 ana başlığını + bağlantıyı gönderir; yoksa sessizce atlanır.
3. **Taranmış PDF OCR yedek katmanı (MinerU `basic` ONNX CPU, önbellekli Actions):**
   - Yalnız P1'deki yerel `flash` PDF çıkarıcı `<100` karakter metin döndürdüğünde (`layout_confidence < 0.90`) ~400 MB'lık önbellekli `mineru-kit parse --tier basic` devreye girer.
   - Resmî raporlardaki karmaşık birleşik hücreli tabloları Markdown/HTML'e çevirip doğrudan `icerik.json` grafik verisine besler.
4. **Opsiyonel anahtarlı yedekler (yalnız kullanıcı secret eklerse):**
   - **Ses → metin (Whisper):** `Agent-Reach transcribe.py` sınırlarıyla (`512 MiB / 4 sa / 24×10 dk parça / mono 16kHz 32kbps`) altyazısız kritik basın toplantısı/podcast için Groq/OpenAI anahtarıyla.
   - **Web okuyucu yedeği:** `JINA_API_KEY` veya `EXA_API_KEY` tanımlıysa (anonim bulut IP'leri engellendiği için!) normal `urllib` başarısız olan, anti-bot duvarı olmayan sayfalarda yedek; ayrıca `trafilatura` / `magic-html` karşılaştırması.
5. **Opsiyonel Telegram kamu kanalları (`t.me/s/`):**
   - RSS'i olmayan 2–5 yüksek sinyalli kamu/teknoloji kanalı için Horizon'un 3 alan adlı yedek zinciriyle.

---

## 7. Beklenen Somut Etki (Önce / Sonra)

| Metrik | Bugün (v6.8, 28 Ara 2026) | Plan Sonrası Hedef |
| --- | --- | --- |
| **Günün özeti tarama süresi** | ~2–3 dk kaydırma (91 kart, atlama listesi yok) | **~10 sn** (üstte 6–10 maddelik puanlı hızlı indeks + konu çipleri) |
| **Haber başına çok yönlülük** | Tek yoğun paragraf (47,9 sözcük) | Kısa ana özet + yalnız gerektiğinde **`Sana etkisi`**, **`Arka plan`**, **`Kanıt gücü`**, **`Topluluk ne diyor?`** |
| **PDF / Resmî belge okuma** | `%PDF-1.4 ... xref` çöp metin (Resmî Gazete dahil **4 PDF bugün okunamadı**) | Sayfa numaralı dijital PDF çıkarımı (`flash`) + taranmışta OCR (`basic`) + **`#page=N` kanıt atfı** |
| **Video / Konferans / GitHub derinliği** | 0 video/altyazı kaynağı; GitHub'da yalnız kısa açıklama | **YouTube resmî RSS** (`Tagesschau`, `OpenAI`...) + **`media.ccc.de` (40C3)** + izole altyazı + **GitHub README/PR bağlamı** |
| **Kaynak ağı** | 152 RSS/özel akış, 0 sosyal tartışma, 0 yorum | **162+ RSS/GitHub Release**, **Bluesky DE/TR/AI**, **Mastodon DE resmî kurumlar**, **HN top-5 yorumlar** |
| **URL tekilleştirme doğruluğu** | `temiz()` `&id=` gibi gerçek parametreleri kesiyor | Sıfır veri kaybı, `fbclid`/`gclid`/`igshid`/`mc_*` dahil tam temizlik |
| **Sahte-200 ve hata dayanıklılığı** | HTTP 200 kabukları/403/429 ayrımı zayıf; TLS EOF düşüyor | Düzeltilmiş **`_readable()`**, **`FINAL_CODES`**, **`circuit breaker`**, **`regressed`** alarmı, `curl` TLS yedeği, `scrub_url_credentials()` |
| **Süreklilik / Değişim takibi** | Yok (her sayı sıfırdan) | Stdlib **`sqlite3` FTS5** (`unicode61 remove_diacritics 2`) + `brifing.py gecmis` |
| **Otomatik test kapsamı** | `0` birim testi | Kritik çekirdek için **sıfır bağımlılıklı `unittest` paketi** |
| **Okuma kanalları** | Yalnız web HTML | Web HTML + **RSS/Atom (`feed.xml`)** + opsiyonel Webhook bildirimi |
| **API / Ücret maliyeti** | **\$0** | **\$0** (yalnız sıfır-anahtarlı kaynaklar, CPU ONNX ve mevcut Antigravity + Actions kotası; Whisper/Jina/Exa tamamen opsiyonel) |

---

## 8. Önerilen İlk Karar Noktaları (Başlamadan Önce Onayın İçin)

1. **Aşama P0'ı hemen uygulayalım mı?** (`temiz()` bug fix + güvenli indirme/`Retry-After`/host kilidi/`curl` TLS yedeği/`scrub_url_credentials` + düzeltilmiş `_readable()` + PDF tespit koruması + `head-middle-tail` + 10 yeni `200 OK` RSS/GitHub Releases akışı + `unittest` paketi + `ornekler.json`/`piyasa_notu()` temizliği)
2. **Yeni alt bloklar (`etki`, `arkaplan`, `kanit_notu`, `topluluk`) nasıl görünsün?**
   - **Seçenek A (Önerilen):** Basic görünümde yalnız ana özet + varsa tek satırlık `Sana etkisi`; Pro görünümde tüm dolu alt bloklar ince sol çizgili sade tipografiyle açık.
   - **Seçenek B:** Hem Basic hem Pro'da tüm dolu alt bloklar açık.
3. **PDF / MinerU stratejisi hangisi olsun?**
   - **Seçenek A (Önerilen):** Çekirdek `araclar/` sıfır bağımlılıklı kalsın; yalnız `dogrula.yml`/Actions içinde önce hafif yerel PDF çıkarıcı (`flash` düzeyinde `docvortex`/`pypdfium2`), yalnız taranmış/bozuk PDF'lerde önbellekli **MinerU `basic` (ONNX CPU)** devreye girsin + **MinerU lisans atfı** altbilgi ve `README.md`'ye eklensin.
   - **Seçenek B:** İlk aşamada yalnız dijital PDF (`docvortex`/`pypdf`) kullanılsın; MinerU `basic` OCR daha sonra eklensin.
4. **Video / Konferans / Altyazı (`Agent-Reach` hattı):**
   - **Seçenek A (Önerilen):** YouTube resmî RSS (doğrulanmış kurum/keynote kanalları) + `api.media.ccc.de` (40C3) hemen P1'de eklensin; `yt-dlp` altyazı çekme ise P2'de izole opsiyonel komut olarak eklensin. *(Whisper anahtarsız kalabilir.)*
   - **Seçenek B:** Şimdilik yalnız metin kaynaklar; video/altyazı kapsam dışı kalsın.
5. **İsteğe bağlı anahtarlı yedekler (Jina / Exa / Groq Whisper):** Anonim `r.jina.ai` (401) ve `mcp.exa.ai` (rate-limited) bulut IP'lerinde çalışmıyor; bunlar hiç eklenmesin mi, yoksa yalnız kullanıcı secret tanımlarsa açılan opsiyonel yedek olarak mı kalsın?
6. **`sqlite3` FTS5 geçmiş arama (`brifing.py gecmis`):** *"Önceki sayıyı okuma"* ilkesiyle çelişmemesi için yalnız **değişim tespiti ipucu** (yeni kaynakla yeniden doğrulama şartı!) olarak ekleyelim mi?
7. **`brifing.py --json` + opsiyonel bildirim/RSS:** Ajanların güvenilir dallanması için `--json` hata zarfı, `gh-pages/feed.xml` (RSS/Atom) ve opsiyonel Webhook bildirimi (ntfy/Discord/Telegram) eklensin mi?
8. **Bluesky & Mastodon & YouTube kaynakları:** Hangi DE/TR/AI hesaplarını veya anahtar kelimelerini (ör. `BAföG`, `Deutschlandticket`, `RWTH Aachen`, `TCMB`, `enflasyon`, `vLLM`, `Apple`, `ECB`, `Bundesbank`) özellikle takip edelim?
