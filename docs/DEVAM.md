# Sistemi geliştirecek ajan için: sıradaki işler

Günlük sayıyı hazırlayan ajan bu dosyayı okumaz; o yalnız `The-Daily-Briefing.md` ile çalışır. Bu dosya kodu geliştiren ajan içindir. Bir işi bitirince buradan sil, sonucu `docs/SISTEM.md` Bölüm 9'a yaz.

## Kurallar

1. Üretim `main` dalındaki kodu çalıştırır. Bir düzeltme `main`'e girmeden 08:00 ve 20:00 sayılarını etkilemez. `main`'e birleştirme kararını kullanıcı verir.
2. Küçük, tek konulu değişiklik yap. Bitmemiş veya hiçbir yerden çağrılmayan modülü `main`'e taşıma.
3. Her değişiklikten sonra `python3 -m unittest discover -s testler`. `test.yml` aynısını GitHub'da çalıştırır.
4. Denetimi değiştirdiysen gerçek bir sayıyla da dene: `taslak` dalındaki `icerik.json` ve `kanit.tsv` dosyalarını geçici bir klasöre al, `BRIFING_CALISMA` ile orayı göster. Yapay test verisi aşağıdaki 1. hatayı göstermemişti.
5. Canlı dallara (`taslak`, `veri`, `gh-pages`) deneme için yazma. `BRIFING_REPO=file:///…` ile yerel bir çıplak kopya kullan.

## Dallar

| Dal | Durum |
| --- | --- |
| `main` | Sürüm 7.1, testleri geçiyor. **Taban bu olmalı.** |
| `gelistirme/uygulama-00-13` | 13 görevlik büyük paket. Kendi 59 testi geçiyor ama **olduğu gibi birleştirilemez** (aşağıda 1). 6.9 ile dört dosyada çakışır: `brifing.py`, `denetim.py`, `topla.py`, `OPERASYON.md`. |

## Sayı raporları

`raporlar` dalında her incelenen sayının klasörü vardır (`DİLİM/rapor.md`). Yeni bir işe başlamadan son rapora bak: orada tekrar eden hata varsa bu listeye ekle.

## 7.1 sonrası

Bu daldaki fikirlerin büyük bölümü 7.1 ile `main`'e daha küçük biçimde yazıldı (`docs/SISTEM.md` 9.5). Dalı birleştirmek yerine aşağıdaki listeden yalnız hâlâ eksik olanı al. Kalan iki ölçüm: 14 sayılık gölge karşılaştırma ve 200 etiketli olay çifti.

## Sırayla yapılacaklar (`gelistirme/uygulama-00-13`)

### 1. Yayını durduran hata, önce bu

`brifing.py` içindeki `dogrula()` önce `N.dogrula(I, K)` çalıştırıyor, özeti sonra hesaplıyor. `K` bir `defaultdict` olduğu için `K[n]` okumak boş anahtar ekler, `_kanonik_kanit` bunları da sayar ve özet değişir. `karar_ver(mod="tam")` eşleşmeyen özeti `HATA` sayar.

28 Aralık sabah sayısıyla ölçüldü: ajanın özeti `bb6452f6…`, Actions'ın özeti `2fded5a3…`, karar `onay=False`. Bu hâliyle birleştirilirse kanıtsız kimliği olan hiçbir tam sayı onaylanmaz.

- Düzeltme: özeti doğrulamadan önce hesapla ve `_kanonik_kanit` içinde boş listeleri atla.
- Kabul: aynı `icerik.json` ve `kanit.tsv` için ajan ile Actions özeti eşit; gerçek bir sayıyla da denendi.

### 2. `main` dalını (6.9) bu dala birleştir

- `sahip()` 6.9'dan gelir. `karar_ver` içindeki `urlsplit(u).netloc` yerine `N.sahip(u)` kullan: `INCELEME_TUR2.md` P0-2'nin AA ve ARD kısmı kapanır.
- `_yedek()` (6.9) ile `hazir_html_gecerli()` (bu dal) birbirini tamamlar: yedeği seç, sonra geçerliliğini denetle.
- Kısa sayıda iki koşulu birleştir: `hesap` alanındaki sayılar hata sayılmasın (6.9), her kanıt adresi `VAR` olsun (bu dal).
- `DOSYA` listesine yalnız gerçekten üretilen dosyaları ekle.
- Kabul: iki dalın bütün testleri birlikte geçer.

### 3. Kalan P0 maddeleri

- `rapor_ozet=None` tam sayıda onay vermesin. Ama GitHub işi hiç sonuç yazmazsa yayın tümüyle durmasın: bu durumda bugünkü davranış (uyarıyla devam) korunmalı, yoksa tek bir Actions arızası sayıyı yok eder.
- Basic görünümünden “Hızlı geçiş” ve “Bugün bak” şeritlerini kaldır. Kullanıcı sade görünüm istiyor.

### 4. Parça parça `main`'e hazırla

Sıra: `ag.py` (güvenli ağ katmanı), kanıt ve çeviri sayısı denetimi, `olay.py`. Her biri ayrı ve kendi testiyle. `pilot.py`, `topluluk.py`, `belge.py`, `hafiza.py`, `dagitim.py`, `profiller.py` günlük akışta kullanılana kadar beklesin.

## Açık geliştirme fikirleri

| Fikir | Neden | Kabul ölçütü |
| --- | --- | --- |
| `ACILMAZ` listesini `dogrulama.json` geçmişinden kendiliğinden güncelle | Liste elle yazıldı; siteler açılıp kapanıyor. 24–28 Aralık'ta 293 adres denemesi açılmadı, 115'i yalnız ekonomim.com ve dunya.com | Haftada bir yenilenir, bir kez açılan site listeden çıkar |
| Toplamanın seyrekliğini gider | “Saatte bir” iş günde 1–4 kez çalıştı; 28 Aralık öğleden sonra veri 8 saat eskiydi. `basla` yeni toplamayı tetikler ama 5 dakika bekletir | Ajan başladığında veri 60 dakikadan yeni |
| Doğrulama hatalarının özetini tut | 29 çalışmada 238 `YOK`, 171 `SAYI` hatası çıktı. Hangi masada toplandığı bilinirse talimat düzeltilir | `docs/` altında kaynak ve bölüm başına sayım |
| Denetimde `de` ve `en` sayılarını da ara | `dogrula()` yalnız Türkçe metindeki sayılara bakıyor; çeviri yanlış sayı taşıyabilir | Bilerek bozulmuş Almanca sayı `HATA` verir |
