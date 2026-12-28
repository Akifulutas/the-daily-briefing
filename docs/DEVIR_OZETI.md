# Geliştirme ve İnceleme Devir Özeti (`gelistirme/uygulama-00-13`)

Bu dosya, bu dalı GitHub üzerinden açan diğer ajanlar ve geliştiriciler için **tek giriş noktasıdır**: ne yapıldı, hangi kararlar alındı, test/inceleme sonuçları ne çıktı ve sırada ne var.

> **Önemli dal güvenliği:** Üretim **`main`** dalı (`9afcefe65f6e36dfdbfbbe6c12984669941b1c60`), `taslak`, `veri` ve `gh-pages` **değiştirilmemiştir**. Bu dal henüz üretime birleştirilmeye **hazır değildir** (aşağıdaki P0 ve P1 bulgularına bakın). Günlük haber üretimi yapan ajanlar bu dalı değil `main` dalını izler (`AGENTS.md`).

---

## 1. Okuma sırası

1. **Bu dosya (`docs/DEVIR_OZETI.md`)** — özet durum, kararlar ve sonraki adımlar
2. **[`docs/inceleme/INCELEME_TUR2.md`](inceleme/INCELEME_TUR2.md)** — `a5591f7` üzerindeki ikinci tur bağımsız denetim (bulgular ile önerilen düzeltmeler ayrı)
3. **[`docs/ILERLEME.md`](ILERLEME.md)** — Görev `00` → `13` uygulama kaydı ve commit listesi
4. **[`docs/SISTEM.md`](SISTEM.md) §11** — yeni modüller, iş akışları ve özellik bayrağı matrisi
5. **[`docs/AR_GE_PLANI.md`](AR_GE_PLANI.md)** — `Thysrael/Horizon`, `opendatalab/MinerU` ve `Panniantong/Agent-Reach` Ar-Ge değerlendirmesi
6. **[`docs/OLCUM_SOZLUGU.md`](OLCUM_SOZLUGU.md)** ve **[`docs/GOLGE_14_DILIM.md`](GOLGE_14_DILIM.md)** — kabul metrikleri ve 14 dilimlik gölge şablon (`0/14`, boş hücreler `—`)

---

## 2. Ne yapıldı? (Zaman sırası)

1. **Mimari belgeleme (`main` @ `9afcefe`):** Sistemin yeniden kurulabilmesi için `docs/SISTEM.md`, `docs/OPERASYON.md`, `docs/TASARIM.md`, `AGENTS.md` güncellendi.
2. **Birleşik Ar-Ge planı ([`docs/AR_GE_PLANI.md`](AR_GE_PLANI.md)):** Horizon v2.1.0, MinerU 4.5 ve Agent-Reach v1.6.3 incelenip proje standartlarına (sıfır dış bağımlılık, gizlilik, kapalı bayrak) göre uyarlama planı çıkarıldı.
3. **Görev 00–13 uygulaması (`gelistirme/uygulama-00-13`, `27f2d00`..`a5591f7`):**
   - 15 atomik commit (`00`, `00b`, `01`–`13`), 48 dosya, `+4.724 / -111` satır.
   - 11 yeni stdlib-only modül (`ag.py`, `kanit.py`, `olay.py`, `kaynaklar.py`, `pilot.py`, `profiller.py`, `belge.py`, `topluluk.py`, `hafiza.py`, `dagitim.py`, `kiyas.py`), 2 salt okunur CI işi (`test.yml`, `belge.yml`), `testler/` (59 test).
4. **İkinci tur bağımsız inceleme (`a5591f7` kesiti, [`docs/inceleme/`](inceleme/)):**
   - Sürüm sabitleme, `degisiklik.patch` gizlilik/sır taraması, 256 durumlu Playwright matrisi ([`matris.csv`](inceleme/matris.csv)), 11 yan yana ekran görüntüsü (`docs/inceleme/gorseller/`), izole 59 test ve uçtan uca çağrı zinciri denetimi ([`entegrasyon_ozet.json`](inceleme/entegrasyon_ozet.json)).

---

## 3. Alınan temel kararlar

- **Çekirdek Python standart kitaplıkla kalır:** `araclar/*.py` içinde sıfır dış pip bağımlılığı (`NON_STDLIB_IMPORTS: []`). MinerU ve Agent-Reach çekirdeğe import edilmez.
- **Tüm yeni/dış erişimli özellikler varsayılan kapalıdır:** `OLAY_V2=0`, `PILOT_*` (`aktif: False`), `MINERU_OCR="0"`, `DIS_SES_ISLEME_AKTIF=False`, `ATOM_AKTIF="0"`.
- **Minimal görünüm önceliklidir:** Basic görünümde kalabalık hızlı dizin / görev paneli / tekrar eden açıklama / filtre çipi istenmiyor; manşet ve iki yönlendirme referans alınır, ayrıntılar ve filtreler Pro'da kalır.
- **Ölçülmemiş veri sıfırla doldurulmaz:** `docs/GOLGE_14_DILIM.md` `0/14` ölçülmedi (`—`). Canlı erişim veya insan görsel onayı alınmadan "geçti" yazılmaz.
- **Workflow senkronu körlemesine yapılmaz:** `test.yml` ve `belge.yml` `taslak` dalına kopyalanmaz; yalnız `topla.yml` ve `dogrula.yml`'nin gerekli en küçük farkları üretime geçişte ayrı onayla senkronize edilir.
- **Harici bildirim, ücret, cookie, CAPTCHA aşma, kullanıcı sırrı yok.**

---

## 4. Alınan sonuçlar

- **İzole testler (ağ/DNS/`HOME`/`CAL`/`DEPO` tamamen izole):** `59/59` geçti, `0` hata. (6 mevcut `ResourceWarning`: `brifing.py:92,100`, `denetim.py:26`.)
- **Playwright (`9afcefe` vs `a5591f7`, toplam 256 durum):** `0` yatay taşma, `0` JS hatası, `0` çift `id`, `0` harici istek, 200% zoom `0 px`, klavye odağı `3px solid #0066cc`, `reduced-motion: 0s`, JS kapalı `17/17` görünür.
- **Boyut (`tam_2026_12_28`):** HTML/gzip `265.201 / 94.900 B` → `290.411 / 99.188 B` (`+4,5%` gzip, `%20` eşiğinin altında).
- **Güvenlik taraması:** `degisiklik.patch` ve belgelerde gerçek token/sır/ham haber metni/kişisel veri yok.

---

## 5. Ne henüz tamamlanmadı / İncelemede yakalanan açıklar

### Yayın öncesi P0 (önce düzeltilmeli)
1. **`denetim.py:190` (`rapor_ozet=None` atlaması):** `dogrulama.json` içinde `"imza"` alanı eksikse `karar_ver(..., mod="tam")` bozulmuş DE metninde bile `onay=True` döndü. Ayrıca `meta` şeması `meta_yukle()` ile doğrulanmıyor.
2. **`denetim.py:202` (aynı ajans/sahip kontrolü):** `kanit_meta.json` yokken `www.aa.com.tr` + `aa.com.tr` ve `tagesschau.de` + `wdr.de` (ikisi de `ARD`) farklı `netloc` sayıldığı için krizde `onay=True` geçti; tek URL'li `hayat` (`para`/`hak`) haberi geçti. `ceviri_sayisi` (`denetim.py:211`) yalnız `UYARI`.
3. **`uret.py:692-708, 753-762` (Basic minimalizm sapması):** Basic'te 6 `Hızlı geçiş` + 2–3 `Bugün bak` bağlantısı basılıyor (`tam_2026_12_28` ilk habere kaydırma: **390 px `+51,0%`**, **1280 px `+34,6%`**, kontrol sayısı `7 → 16`, 2/3 eylem linki tekrarlı, 48 sentetik Basic satırında `#haber-11:hidden`). Etki kartında iki ayrı sol çizgili etiketli blok var (`+41 px`). Görsel kanıt: [`tam_2026_12_28_hizli_eylem_1280_basic.png`](inceleme/gorseller/tam_2026_12_28_hizli_eylem_1280_basic.png).

### P1 (entegrasyonu bekliyor)
4. **`topla.py` gölge bağlantıları:** `olay.py`, `kaynaklar.py`, `pilot.py`, `topluluk.py`, `profiller.py` henüz `topla.py` tarafından çağrılmıyor (`olaylar_tam.jsonl`, `kritik_kuyruk.json`, `olay_gunluk_v2.jsonl`, `kaynak_saglik.json` gerçek toplamada üretilmiyor).
5. **`belge.py` / `belge.yml`:** `cli()` yalnız stub (`izole_is_bekliyor`); `mineru`/`mineru-kit` VM'de kurulu değil; `belge.yml` `${{ inputs.belge_url }}` değerini `run:` satırına doğrudan gömüyor (`env:` kullanılmalı).
6. **`dagitim.py` / `brifing.py` (Atom):** `saatinde()`/`:422,:438`, `yayinla()`/`:324`, `guncelle()`/`:337`, `basla()`/`:138` `_bas()`'a `ek_dosyalar` göndermiyor; `gh-pages/archive`'den son 30 sayıyı okuyan mekanizma yok.

### P2 (küçük hijyen & uyum)
7. `pilot.py` içindeki `Quanta` ve `SemiAnalysis` URL'leri `pilot.txt` ile uyuşmuyor; Dalga 1–2 keşif/DWD adresleri kök alan adı halinde.
8. `test.yml`'ye `branches: [main]` eklenmeli; `docs/SISTEM.md:538` EOF boş satırı silinmeli (`git diff --check`); `brifing.py:92,100` ve `denetim.py:26` `with open(...)` ile 6 `ResourceWarning` kapatılmalı; `brifing.py:186` `bekci` mtime listesine `kanit_meta.json` eklenmeli; `hafiza.indeks_kur()` günlük akışa bağlanmalı.

### Bekleyen canlı/saha ölçümleri
- **0/14** gerçek dilim gölge gözlem (`docs/GOLGE_14_DILIM.md`)
- **200** etiketli çok dilli/aynı-gün olay çifti kıyası (`TP/(TP+FP) >= %98`)
- 15 pilot kaynağın canlı 72 saatlik benzersiz katkısı
- Gerçek PDF / `mineru-kit` OCR kıyası (20 dijital, 10 taranmış, 10 tablo)
- Canlı Pages Atom kontrolü ve gerçek bildirim yetkilendirmesi
- Basic ilk ekran ve sade etki kartı için **insan görsel onayı** (ardından `docs/onizleme.png` yenilenmesi)

---

## 6. Sıradaki ajan için önerilen iş sırası

1. Yalnız bu `gelistirme/uygulama-00-13` dalında **P0 (1–3)**, ardından **P1 (4–6)** ve **P2 (7–8)** düzeltmelerini ayrı commit'lerle uygula.
2. İzole `unittest` (`59+`) ve Playwright `9afcefe` vs yeni dal yan yana karşılaştırmasını yeniden çalıştır; Basic ekranı insan onayına sun.
3. Onay sonrası yalnız gerekli minimal `topla.yml` / `dogrula.yml` farklarıyla üretime geçiş planla; ardından tüm yeni bayraklar kapalıyken **14 gerçek dilim** gölge gözlemi başlat.
