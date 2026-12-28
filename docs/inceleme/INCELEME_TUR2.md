# The Daily Briefing · İkinci Tur Yayın Öncesi Bağımsız İnceleme

- **İncelenen dal:** `gelistirme/uygulama-00-13` (yerel, salt okunur inceleme; **birleştirme, push, canlı yayın, bildirim, uzak ayar ve `taslak` değişikliği yapılmadı**)
- **HEAD:** `a5591f71e0e4620ce7cbe850dfadee39b258a22c` (beklenen `a5591f7` — **eşleşti**)
- **Taban:** `9afcefe65f6e36dfdbfbbe6c12984669941b1c60` (`main` ve `origin/main` dokunulmadı)
- **Çalışma ağacı:** temiz (`## gelistirme/uygulama-00-13`)
- **Teslim klasörü:** depo dışı geçici klasör (`Inceleme-Sonucu.zip`)
- **İnsan görsel onayı:** **alınmadı** (bu belge yalnızca teknik ve ölçüm incelemesidir)

> Bu belgede **bulgular** ile **önerilen en küçük düzeltmeler** ayrı bölümlerde tutulmuştur. Hiçbir dosya repo içinde değiştirilmemiştir.

---

## 1. Sürüm sabitleme ve diff kontrolü

- **Commit sayısı:** 15 (`00`, `00b`, `01`–`13`)
- **Değişiklik özeti (`git diff --stat 9afcefe HEAD`):** 48 dosya, `+4.724` / `-111` satır
- **`git diff --check 9afcefe HEAD`:** Çıkış kodu `2` → `docs/SISTEM.md:538: new blank line at EOF.`
- **Referans paket kullanımı:** `pilot.txt`, `uyum.txt`, `detay.txt` önceki ölçümler olarak kullanıldı (yeni canlı deneme sayılmadı). `tarife.py`, `mineru.json`, `middle.json` aynı kurgusal örneğe ait kabul edildi; uygulama modülleri üzerine yazılmadı.
- **`degisiklik.patch` güvenlik/gizlilik taraması (304 KB, `--binary`):**
  - Gerçek token / API anahtarı / özel anahtar: **0**
  - E-posta eşleşmeleri (7): tamamı sentetik test metni (`a.com@evil.test`, `gizli@ornek.de`, `pass@example.org`, `s3cret@a.de`, `tagesschau.de@evil.test`, `test@example.invalid`) ve `+@contextlib.contextmanager`
  - Ham haber metni eşleşmesi (`Radomir`, `Saičić` vb.): **0** (yalnız kod ve sentetik fikstür)

---

## 2. Minimal görünüm ve 80 durum karşılaştırması (`9afcefe` vs `a5591f7`)

Üç veri setiyle aynı saat (`08:00`), aynı piyasa verisi ve aynı dil tercihlerinde ayrı geçici `git archive` dizinlerinden HTML üretildi ve Playwright Chromium ile dış ağ engellenerek sınandı (`matris.csv`, toplam **256 satır**):

1. **`ortak_sentetik` (sentetik, iki sürümde ortak):** 80/80 `9afcefe` + 80/80 `a5591f7` = 160 durum
2. **`yeni_alan_sentetik` (sentetik, `etki`/`kanit_notu`/`kritik_uyari`/`arkaplan`/`topluluk`/`degisim` dolu):** 16/16 + 16/16 = 32 durum
3. **`tam_2026_12_28` (yerel `calisma/depo` salt okunur public `taslak`/`veri` kesiti, fetch yok):** 32/32 + 32/32 = 64 durum

### Teknik sonuçlar

- **Sıfır teknik kırılma:** 256 satırda `overflow > 1 px`: **0**, JS hatası: **0**, yinelenen `id`: **0**, harici istek: **0**, dil değişimi hatası: **0**.
- **200% zoom reflow (`640×400`, `deviceScaleFactor=2`):** iki sürümde de `0 px` taşma.
- **Klavye odağı (2× Tab):** `solid 3px rgb(0, 102, 204)` (görünür, iki sürümde de aynı).
- **`prefers-reduced-motion: reduce`:** `animationDuration: 0s` (iki sürümde de).
- **JS kapalı:** `17/17` haber görünür, `#filtre-cubuk` gizli, `0 px` taşma.
- **HTML / gzip boyutları:**
  - `ortak_sentetik`: `91.045 / 20.688 B` → `103.035 / 22.950 B` (`+10,9%` gzip)
  - `yeni_alan_sentetik`: `91.045 / 20.688 B` → `105.869 / 23.888 B` (`+15,5%` gzip)
  - `tam_2026_12_28`: `265.201 / 94.900 B` → `290.411 / 99.188 B` (`+4,5%` gzip — `%20` eşiğinin altında)

### Ölçülen minimalizm ve görünüm farkları (TR, açık tema)

| Veri / Boyut / Mod | `firstHaberY` (`9afcefe` → `a5591f7`) | İlk haber üstü kontrol | `Hızlı geçiş` / `Bugün bak` (tekrar) | Toplam kaydırma | Gizli hedef |
| --- | --- | --- | --- | --- | --- |
| `ortak_sentetik` 390 Basic | `1537` → **`2175 px` (+638 px, +41,5%)** | `7` → **`15`** (+8) | `0/0` → `6/2` (**1 tekrar**) | `6524` → `7162` | `#haber-11:hidden` (**1**) |
| `ortak_sentetik` 1280 Basic | `1222` → **`1568 px` (+346 px, +28,3%)** | `7` → **`15`** (+8) | `0/0` → `6/2` (**1 tekrar**) | `4551` → `4898` | `#haber-11:hidden` (**1**) |
| `tam_2026_12_28` 390 Basic | `1982` → **`2993 px` (+1011 px, +51,0%)** | `7` → **`16`** (+9) | `0/0` → `6/3` (**2 tekrar**) | `16825` → `17836` | `0` |
| `tam_2026_12_28` 1280 Basic | `1502` → **`2021 px` (+519 px, +34,6%)** | `7` → **`16`** (+9) | `0/0` → `6/3` (**2 tekrar**) | `11457` → `11975` | `0` |
| `tam_2026_12_28` 1280 Pro | `2125` → **`2702 px` (+577 px, +27,2%)** | `7` → **`21`** (+14) | `0/0` → `6/3` (**2 tekrar**) | `26062` → `26639` | `0` |

### Minimalizm bulguları (kullanıcının önceliğine göre **yayın öncesi düzeltilmeli**)

1. **BASIC modunda kalabalık `.hizli` + `.eylem` bloğu (`araclar/uret.py:692-708`):** `tam_2026_12_28_hizli_eylem_1280_basic.png` görüntüsünde açıkça görülüyor: iki özetin hemen altında 6 uzun cümlelik `HIZLI GEÇİŞ` ve 3 uzun cümlelik `BUGÜN BAK` şeridi **Basic modda açık** basılıyor ve Piyasalar tablosunu ekran dışına itiyor.
2. **Aynı haber iki şeritte tekrar ediyor (`araclar/uret.py:696`):** `eylem` listesi `aday_hizli` içinden filtrelendiği için `tam_2026_12_28` sayısında 3 eylem bağlantısının **2'si** (`Deutsche Bahn`, `Türkiye elektrik`) hemen üstteki `HIZLI GEÇİŞ`'i birebir tekrarlıyor; 3. madde (`Bangladeş çatışma`) ise `rozet=="uyari"` yüzünden eylem bağlantısı gibi gösteriliyor.
3. **Basic'te gizli hedefe işaret eden bağlantı (`matris.csv`: 48 satır):** `ortak_sentetik` ve `yeni_alan_sentetik` Basic görünümünde `.hizli`, Basic'te gizli olan `#haber-11`'e link veriyor (tıklayınca JS Pro'yu açar ama Basic dizininde gizli kartı işaret ediyor).
4. **Etki kartı ağırlığı (`old_vs_new_1280_kart_etki.png`):** `yeni_alan_sentetik` Basic TR'de `15 Ocak` kartı `245 px` → `286 px` (+41 px). `SANA ETKİSİ` ve `KANIT VE SINIR` iki ayrı sol çizgili ve büyük harf etiketli kutu olarak eklenmiş; tek düz cümle hedefinden daha ağır. Sıradan kart yüksekliği değişmedi (`245 px` / `832 px`).

---

## 3. Gerçek akışa bağlantı denetimi (çağrı zinciri ve boşluklar)

| Modül / Özellik | Giriş → Çağıran işlev ve satır → Üretilen veri → Denetim → Okur/Ajan | Gerçek durum |
| --- | --- | --- |
| `ag.py` | `topla.py:10,170,187,265,645` ve `denetim.py:148,155` → `AG.VARSAYILAN_ISTEMCI`, `url_anahtari`, `duvar_mi`, `metin_kes` | **Bağlı** (canlı site kabulü bekliyor) |
| `kanit.py` | `brifing.py:39-43` (`_kanit_meta_oku`) → `denetim.py:206-212` (`karar_ver` içinde `if meta:`) | **Kısmen bağlı** (meta yoksa/boşsa devre dışı — aşağıda P0 bulgular) |
| `denetim.py` (`girdi_ozeti`/`karar_ver`) | `brifing.py:253,271,309,328,368,418,441` → `dogrulama.json` / `durum.json` / `<meta name="girdi-ozeti">` | **Bağlı** (ancak `rapor_ozet=None` ve `bekci` boşlukları var) |
| `olay.py` | `topla.py` içinde import **yok**! Yalnız `kiyas.py:20` ve `test_olay.py` çağırıyor (`topla.DOSYA` ve `topla.yml` izin listesinde var ama üretici yok!) | **entegrasyonu bekliyor** |
| `kaynaklar.py` | `topla.py` içinde import **yok**! `brifing.py:216,229` ve `topla.yml` `kaynak_saglik.json`'ı kopyalıyor ama kimse üretmiyor! | **entegrasyonu bekliyor** |
| `pilot.py` | `araclar/` içinde hiçbir modül import etmiyor | **entegrasyonu bekliyor** |
| `profiller.py` | Yalnız `kiyas.py:21` import ediyor (`brifing`/`denetim`/`uret` çağrısı yok) | **entegrasyonu bekliyor** |
| `uret.py` + `sablon.html` | `brifing.py:283,422` → HTML / Basic / Pro / `.hizli` / `.altblok` / `.filtre` / `piyasa_notu` | **Bağlı** (minimalizm düzeltmesi gerekli) |
| `belge.py` + `belge.yml` | `brifing.py:544-545` → `BL.cli()` (`durum: "izole_is_bekliyor"` stub; indirme/ayrıştırma yok; VM'de `mineru` kurulu değil) | **entegrasyonu bekliyor** |
| `topluluk.py` | `araclar/` içinde hiçbir modül import etmiyor | **entegrasyonu bekliyor** |
| `hafiza.py` | `brifing.py:547-548` → `HF.cli()` (`ara()`, ancak `indeks_kur()` günlük akışta çağrılmıyor) | **Kısmen bağlı** (indeks üreticisi bekliyor) |
| `dagitim.py` | `brifing.py:284` yalnız `uret()` içinde `atom_links` ekler; `yayinla()` (`:324`), `guncelle()` (`:337`), `saatinde()` (`:422,:438`), `basla()` (`:138`) `_bas()`'a `ek_dosyalar` **vermez**, `ek_feed_dosyalari` hiç import edilmez, 30 sayılık geçmiş deposu yok | **entegrasyonu bekliyor** |

### 3.1 İzole 59 test ve `ResourceWarning` kaynağı

- `HOME`, `BRIFING_CALISMA`, `B.CAL`, `B.DEPO` geçici dizinde, `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=/dev/null`, `AF_UNIX` dışı `socket.connect` ve `getaddrinfo` engelli olarak koşuldu: **`59/59` geçti, `0` hata, `EXIT=0`**.
- **6 `ResourceWarning` kaynağı (tamamı mevcut kod):**
  - `araclar/brifing.py:92` (`open("durum.json", "w", ...)` — 1×)
  - `araclar/brifing.py:100` (`open("durum.json", ...)` — 3×)
  - `araclar/denetim.py:26` (`open(ad, ...)` — `icerik.json` ve `piyasa.json` — 2×)

### 3.2 Karar yolları sondaları (gerçek tespitler)

- **DE/EN tekil sayı değişikliği:** `girdi_ozeti` değişiyor (`True`), bayat raporla `tam` ve `guncelle` reddediliyor (`onay=False`). **Ancak** taze raporla `kanit_meta.json` yok/boş olduğunda `ceviri_sayisi` yalnız **`UYARI`** (`denetim.py:211-212`), `HATA` değil (`de_only_with_fresh_report_tam_no_meta: True`).
- **`rapor_ozet=None` atlaması (P0!):** `denetim.py:190` (`if rapor_ozet is not None and rapor_ozet != oz:`) nedeniyle `dogrulama.json` içindeki `"imza"` alanı eksikse/silinmişse `karar_ver(..., mod="tam")` bozulmuş DE verisinde bile **`onay=True`** döndü!
- **Aynı ajans / aynı sahip ikinci kaynak (P0!):** `kanit_meta.json` yokken:
  - `https://www.aa.com.tr/tr/a` ve `https://aa.com.tr/en/b` farklı `netloc` sayıldığı için kriz haberinde **`onay=True`**!
  - `tagesschau.de` ve `wdr.de` (ikisi de `ARD`) farklı `netloc` sayıldığı için kriz haberinde **`onay=True`**!
  - Tek URL'li `hayat` (`para`/`hak`) haberi **`onay=True`**!
- **Ek satır değişikliği (`lab`):** `girdi_ozeti` değişiyor (`True`), eski raporla `tam` reddediliyor (`onay=False`).
- **`hazir.html` yedeği (`brifing.py:416-427`):** `karar_ver` başarısız olduğunda `tam=False` yapılıyor; yedek yalnız `tam and not html` ve `hazir_html_gecerli(..., d.get("girdi_ozeti"))` geçerse kullanılıyor. (Ancak yukarıdaki `rapor_ozet=None` açığı kapatılmalı ve `bekci` mtime listesine `brifing.py:186` `kanit_meta.json` eklenmeli!)
- **Şema uyumsuzluğu notu:** `kanit_meta.json` `golge_rapor` içinde liste şeması (`belgeler: [...]`, `iddialar: [...]`, `belge_refs: [...]`) bekliyor; `denetim.karar_ver` `meta` verildiğinde `meta_yukle()` ile doğrulamıyor (`test_son_prova.py` boş `{}` dict'lerle geçmişti).

### 3.3 Olay kümeleme (gölge mod)

- `olay.kumele` yardımcı işlevi **doğru çalışıyor**: Sırbistan 3 dil → `1` küme / `3` üye; Van/Ege → `2` ayrı `event_id`; 165 ayrı olay + 1 kritik → `166` küme, `ilk_160=160`, `kritik_kuyruk=6`, `iz_eksiksiz=True`.
- **Ancak** `topla.py` `olay.py`'yi import etmediği için gerçek toplama akışında (`OLAY_V2=0` gölge mod) **henüz çalışmıyor**.
- **200 çift etiketli kıyas:** **bekliyor**. **14 gerçek dilim:** **bekliyor (`0/14`)**.

### 3.4 Belge (`mineru.json`/`middle.json`) ve pilot kaynaklar

- **Hazır JSON okuma (MinerU ÇALIŞTIRILMADI — VM'de `mineru`/`mineru-kit` kurulu değil):**
  - `middle.json` `page_idx=10` → okur sayfası `11`; `mineru.json` `content_ranges[0].end` = `doc:132f95e/tier:flash/page:11/block:8`.
  - `belge.konum_dogrula(..., hedef_sayfa=11)` → `{'ok': True, 'sayfa': 11}`; `hedef_sayfa=10` → `{'ok': False, 'sayfa': 11, 'beklenen': 10}`.
  - `middle.json` blok 6 gerçekte **`"Öğrenci* Tam"`** etiketlerini birleştiriyor (tutarlar ayrı bloklarda). `belge.tablo_grafik_uygun` bağı kopuk satırda `{'uygun': False, 'sebep': 'etiket veya deger baglantisi kopuk'}` döndürerek grafiği engelliyor.
- **Pilot kaynaklar (`pilot.py` vs önceki `pilot.txt`/`uyum.txt`/`detay.txt`):**
  - **15/15** pilot `aktif: False`.
  - **URL uyuşmazlıkları (düzeltilmeli):**
    - `Quanta`: `pilot.py` `https://www.quantamagazine.org/feed/` ↔ `pilot.txt` `https://api.quantamagazine.org/feed/`
    - `SemiAnalysis`: `pilot.py` `https://semianalysis.com/feed/` ↔ `pilot.txt` `https://newsletter.semianalysis.com/feed`
    - Dalga 1–2 keşif/DWD kaynakları (`EPDK`, `BTK`, `Aachen`, `ASEAG`, `RKI`, `BA`, `DWD`) `pilot.py`'de kök alan adı halinde; `detay.txt`'deki kesin duyuru/uyarı yolları henüz işlenmemiş.
  - **Önceki ölçüm özeti (`uyum.txt`, yeni canlı deneme değildir):** 14 XML akışı, 215 ayrıştırılmış tarihli/HTTP girdi, yalnız **8/215 kayıt son 72 saatte** (`LWN 3`, `Schneier 2`, `vLLM 1`, `Sean Goedecke 1`, `Neovim 1`). Benzersiz katkı: **ölçülmedi (bekliyor)**.

### 3.5 Atom dağıtımı (`ATOM_AKTIF=1`) ve bildirim

- `dagitim.atom_uret` yardımcı işlevi: kısa → tam → düzeltme = **1 `<entry>`** (doğru).
- **Ancak** gerçek yayın yolunda (`saatinde()` `:422,:438`, `yayinla()` `:324`, `guncelle()` `:337`, `basla()` `:138`) `_bas()`'a `ek_dosyalar` **geçilmiyor**, `brifing.py` `ek_feed_dosyalari`'yi import etmiyor ve **önceki 30 sayıyı `gh-pages/archive`'den okuyup beslemeye aktaran hiçbir mekanizma yok**.
- Dış bildirim varsayılan kapalı (`durum: "kapali"`); haricî mesaj gönderilmedi.

### 3.6 `.github/workflows/*.yml` analizi (taslak dalına körlemesine kopyalamayın!)

| Dosya | Tetikleyici dal | Çalıştırılan kod dalı | Yazdığı hedef | `taslak` dalına gerekli mi? |
| --- | --- | --- | --- | --- |
| `topla.yml` | `schedule`, `workflow_dispatch`, push **`main` ve `taslak`** | `main` | `veri` (`--force`) | **Yalnız değişen küçük bölüm** (`kaynak_saglik.json` + gölge dosya listesi) `taslak`'a senkronize edilmeli; çünkü `taslak` push olayı o daldaki `topla.yml` ile değerlendirilir |
| `dogrula.yml` | push **`taslak`**, `workflow_dispatch` | `ana` (`main`) + `taslak` veri | `taslak/dogrulama.json` | **Yalnız en küçük fark** (`kanit_meta.json` path ve SHA yarış kontrolü) |
| `yayin.yml` | push **`taslak`**, `workflow_dispatch` | `main` | `gh-pages` + Pages build | Bu dalda **değişmedi**; `taslak`'a kopyalamaya gerek yok |
| `test.yml` | push (**tüm dallar!**), `pull_request`, `workflow_dispatch` | tetikleyen dal | Yok (`contents: read`) | **Hayır!** `branches: [main]` eklenmeden `taslak`'a kopyalanırsa her taslak yedeğinde gereksiz çalışır |
| `belge.yml` | `workflow_dispatch` | tetikleyen dal | Yok (`contents: read`) | **Hayır!** Yalnız `main`'de durmalı ve `${{ inputs.* }}` `env:` üzerinden geçirilmeli |

---

## 4. Önem sırasına göre en küçük düzeltme listesi (öneri — henüz uygulanmadı)

1. **P0 · Güvenlik/Doğruluk (`denetim.py:190`):** `mod in ("tam", "guncelle")` iken `rapor_ozet is None` durumunu **açık `HATA`** yap; `meta` varsa `KN.meta_yukle()`/şema doğrulamasını uygula; `brifing.py:186` `bekci` mtime listesine `kanit_meta.json` ekle.
2. **P0 · Bağımsız kaynak kontrolü (`denetim.py:202`):** `urlsplit(u).netloc` yerine `kanit.sahip_bul(u)` (+ `www.` normalize) kullan; `kriz` ve yüksek riskli (`para`/`hak`/`saglik`/`savas`) iddialarda `meta` yokken de aynı grup/ajans ikinci kaynak sayılmasın.
3. **P0 · Minimal Basic görünümü (`uret.py:692-708, 753-762`):** Kullanıcının minimal tasarım tercihine göre `.hizli` ve `.eylem` bloklarını **Basic'ten kaldır** (yalnız manşet + 2 özet kalsın); gerekliyse Pro'da tekilleştirilmiş ve `rozet=="uyari"` dışındaki gerçek eylem öğeleriyle göster; gizli `#haber-11` hedeflerini önle; Basic etki notunu iki sol çizgili etiketli kutu yerine kısa, tek düz cümleye indir.
4. **P1 · Gerçek gölge bağlantıları (`topla.py`):** `olay.kumele` (gölge `OLAY_V2=0`) ve `kaynaklar.saglik_guncelle` çağrılarını `topla.calistir()` içine ekleyerek `olaylar_tam.jsonl`, `kritik_kuyruk.json`, `olay_gunluk_v2.jsonl`, `kaynak_saglik.json` dosyalarını gerçekten üret.
5. **P1 · `belge.yml` enjeksiyon sertleştirmesi:** `${{ inputs.belge_url }}` ve `${{ inputs.sayfa }}` değerlerini `run:` içine doğrudan koymak yerine `env:` değişkeni olarak aktar.
6. **P1 · Atom gerçek yayın bağlantısı (`brifing.py`):** `ATOM_AKTIF=1` açılmadan önce `saatinde()`/`yayinla()`/`guncelle()`/`basla()` içinde `atom_links` + `ek_dosyalar` bağla ve `gh-pages/archive/` içinden son 30 sayıyı okuyan indeksleyicisini ekle.
7. **P2 · `pilot.py` URL hizalaması:** `Quanta`, `SemiAnalysis` ve Dalga 1–2 keşif/DWD adreslerini `pilot.txt`/`detay.txt` ile birebir hizala (`aktif: False` kalsın).
8. **P2 · Küçük hijyen:** `test.yml`'ye `branches: [main]` ekle; `docs/SISTEM.md:538` son boş satırı sil (`git diff --check`); `brifing.py:92,100` ve `denetim.py:26` `with open(...)` ile 6 `ResourceWarning`'i kapat; `hafiza.indeks_kur()` günlük akış bağlantısını tamamla.

---

## 5. Canlıya geçmeden gölge gözlem planı

1. Önce yukarıdaki **P0 (1–3)** ve **P1 (4–5)** maddelerini geliştirme dalında uygulayıp tekrar `59+` test + Playwright side-by-side karşılaştırmadan geçir; Basic ilk ekran ve sade etki kartı için **insan görsel onayı** al.
2. Yalnız `topla.yml` ve `dogrula.yml`'nin en küçük gerekli farklarını (`test.yml`/`belge.yml` hariç) ayrı onayla senkronize et.
3. **`OLAY_V2=0`, `PILOT_*` kapalı, `MINERU_OCR=0`, `ATOM_AKTIF=0`, `DIS_SES_ISLEME_AKTIF=False`** iken 7 gün × sabah/akşam (**14 gerçek dilim**) gölge veri topla (`docs/GOLGE_14_DILIM.md` — şu an **0/14**; hiçbir boş hücre sıfırla doldurulmaz).
4. Paralelde 200 etiketli olay çifti (`TP/(TP+FP) >= %98` hedefi) ve ayrı PDF/MinerU kıyas seti (20 dijital, 10 taranmış, 10 tablo) hazırla.
5. Her bayrağı tek tek, ölçülmüş katkıyla ve ayrı onayla aç.

---

## 6. Teslim paketi içeriği

- `inceleme.md` — bu bağımsız inceleme raporu
- `matris.csv` — 256 satırlık Playwright karşılaştırma matrisi (`9afcefe` vs `a5591f7`)
- `test_ozeti.txt` — sürüm, izole test, `ResourceWarning` ve entegrasyon özeti
- `entegrasyon_ozet.json` ve `gorsel_ozet.json` — ham ölçüm çıktıları
- `degisiklik.patch` — `git diff --binary 9afcefe HEAD` (gizli/ham içerik taraması temiz)
- `gorseller/` — aynı ölçekte yan yana PNG ekran görüntüleri (`1280` ve `390` açık/koyu Basic, Pro, `2026-12-28` tam kesit ve `y=520` `hizli`+`eylem` karşılaştırması, sıradan kart, etki kartı)
