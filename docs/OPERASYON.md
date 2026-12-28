# Kurulum ve işletim

## Nasıl çalışır?

| Parça | Nerede | Kota |
| --- | --- | --- |
| Toplama, saatte bir ve ajan her başladığında: yaklaşık 150 akış, 18 AI lab'i, Hacker News, GitHub Trending, JustWatch film ve dizi listesi, piyasa, son 7 ve 35 günün olayları | GitHub Actions, `Haber verisi topla` | Antigravity kotası harcanmaz |
| Araştırma, seçim, sentez, yazı | Antigravity, hesap A veya B | Kotanın neredeyse tamamı |
| Kaynak doğrulaması: alıntı ve sayılar sayfada var mı? | GitHub Actions, `Kaynaklari dogrula` | Harcanmaz |
| Sayfa, grafik, dört dil, mobil | `araclar/uret.py` ve `sablon/sablon.html` | Harcanmaz |
| Son piyasa verisi ve tam saatinde yayın | GitHub Actions, `Saatinde yayinla` | Harcanmaz |

| Dal | İçerik | Kim yazar |
| --- | --- | --- |
| `main` | Talimat, araçlar, şablon, belgeler | Yalnız sen |
| `veri` | Son toplama: başlık, adres, piyasa. Tek commit, zorla yazılır. | Actions |
| `taslak` | Yazılmakta olan sayı, kanıtlar, doğrulama sonucu, çalışma süreleri (`sureler.tsv`) | Antigravity ve Actions |
| `gh-pages` | `index.html`, `archive/`, `.nojekyll` | `Saatinde yayinla` işi, geç kalınırsa `yayinla` komutu; zorla yazma yok |

Repo herkese açık olduğu için `taslak` dalındaki taslak da herkese açıktır. Oraya kişisel bilgi yazılmaz.

## Saatinde yayın nasıl çalışır?

1. Ajan `basla` dediği anda `taslak` dalına bir kayıt düşer. Bu kayıt iki iş başlatır: `Haber verisi topla` son haberleri getirir, `Saatinde yayinla` saati bekler. Böylece GitHub'ın zamanlanmış işlerinin gecikmesi yayını etkilemez.
2. Ajan bitirince `yayinla` sayıyı sıraya koyar (`HAZIR`). Ajan orada durur, kota beklemeye gitmez.
3. Yayından 5 dakika önce GitHub piyasa verisini yeniden çeker ve sayfayı yeniden kurar. Kapalı borsada değerin altında kapanış günü yazar. Bir değer aniden %8'den çok oynarsa eskisi kalır.
4. Saatten 45 saniye önce `gh-pages` dalına yazar; GitHub Pages'in kurulumu yaklaşık bu kadar sürer.

| Durum | Ne olur |
| --- | --- |
| A zamanında bitirdi | Tam sayı 08:00 veya 20:00'de çıkar. B gelince `HAZIR` veya `YAYIN VAR` görür, hemen durur. |
| A hiç başlamadı | B ilk kontrolünde (07:10) işi alır. |
| A yarıda kaldı | Dosyalar iki dakikada bir yedeklidir. 20 dakika kayıt gelmezse B sonraki kontrolünde kaldığı yerden sürdürür. |
| Saat geldi, sayı bitmedi | En az 10 doğrulanmış madde varsa kısa sayı çıkar (üstte “kısa sayı” yazar). Tam sayı bitince yerine geçer; kısa sayı arşive girmez. |
| İki hesap aynı anda geldi | Yalnız biri sırayı alır, diğeri durur. |
| İki hesabın da kotası bitti | Yeterli doğrulanmış madde yoksa önceki sayı yerinde kalır. |
| GitHub işi çalışmadı | Saat 5 dakika geçtiyse sıradaki sayıyı B'nin kontrolü yayımlar. |

## Bir kerelik kurulum

Sıfırdan yeni repo kurulumu (dal oluşturma, `Akifulutas/the-daily-briefing` referanslarını güncelleme, Actions/Pages ayarları ve harici zamanlanmış görevler) adım adım [docs/SISTEM.md](SISTEM.md) Bölüm 8'de anlatılır. (Not: bu belgenin eski sürümünde anılan `kur.py` betiği repoda bulunmaz.)

1. Settings > Actions > General > Workflow permissions: **Read and write permissions** seçili olsun.
2. Actions > `Haber verisi topla` son çalışması yeşil olsun; `veri` dalında `ai_lablar.txt` ve `hn.txt` görünür.
3. Settings > Pages kaynağı `gh-pages` ve `/ (root)` olsun.
4. Antigravity'deki eski görevleri aşağıdaki iki görevle değiştir. Aynı hesapta ikinci bir haber görevi kalmasın.

`.github/workflows/` içindeki bir dosyayı ileride değiştirirsen aynı değişikliği `taslak` dalına da işle; `taslak` üzerindeki kayıtlar o daldaki sürümü çalıştırır.

## Zamanlama

| Görev | Cron (Europe/Berlin) | Saatler |
| --- | --- | --- |
| Hesap A | `0 7,19 * * *` | 07:00 ve 19:00 |
| Hesap B | `10,40 7,8,19,20 * * *` | 07:10, 07:40, 08:10, 08:40 ve akşam aynısı |

İkisinde de `resume_current_conversation: false` ve `skip_if_still_running: true`. B'nin boş kontrolü tek komuttur; talimat dosyasını bile okumadan biter.

**Saat ne zaman değişmeli?** Her sayının gerçek süresi `taslak` dalında `taslak/sureler.tsv` dosyasına yazılır. Bir hafta sonra bak: en uzun süre 35 dakikanın altındaysa A'yı `15 7,19 * * *` yap, 50 dakikayı geçiyorsa `45 6,18 * * *`. B'nin ilk kontrolü hep A'dan 10 dakika sonra olsun.

### Görev metni, hesap A

```text
Hesabın: A. Repo: https://github.com/Akifulutas/the-daily-briefing
1. Repoyu klonla; kopya varsa içinde: git fetch origin && git checkout main && git reset --hard origin/main
2. Çalıştır: python3 araclar/brifing.py basla A
3. Çıktıda BASLA veya DEVAM yazmıyorsa hiçbir dosya okumadan ve arama yapmadan bitir.
4. BASLA veya DEVAM yazıyorsa The-Daily-Briefing.md dosyasını baştan sona oku ve sonuna kadar uygula.
5. main dalına yazma, araclar/ sablon/ .github/ klasörlerini değiştirme. Bir komut hata verirse çıktısını aynen raporla, sonucu uydurma.
```

### Görev metni, hesap B

```text
Hesabın: B. Repo: https://github.com/Akifulutas/the-daily-briefing
1. Repoyu klonla; kopya varsa içinde: git fetch origin && git checkout main && git reset --hard origin/main
2. Çalıştır: python3 araclar/brifing.py basla B
3. Çıktıda BASLA veya DEVAM yazmıyorsa hiçbir dosya okumadan ve arama yapmadan bitir. Bu olağan durumdur: A çalışıyor veya sayı hazır demektir.
4. BASLA veya DEVAM yazıyorsa The-Daily-Briefing.md dosyasını baştan sona oku ve sonuna kadar uygula. DEVAM ise calisma/ içindeki taslağı sürdür, baştan başlama.
5. main dalına yazma, araclar/ sablon/ .github/ klasörlerini değiştirme. Bir komut hata verirse çıktısını aynen raporla, sonucu uydurma.
```

## Komutlar

| Komut | Ne yapar |
| --- | --- |
| `basla A` | Sırayı alır, veriyi getirir, otomatik yedeklemeyi açar. Çıkış kodu 0: çalış, 10: yayın var veya sırada, 11: başka oturum çalışıyor, 12: yayına 2 saatten çok var, 3: veri yok |
| `basla A erken` | 2 saat kuralını aşar; elle deneme içindir |
| `kaydet` | Taslağı hemen `taslak` dalına yazar (iki dakikada bir kendiliğinden de olur) |
| `iskelet github`, `iskelet ekran`, `iskelet kisa` | Adı, sayıları, adresi ve kanıt satırı dolu kalıp yazar; ajan yalnız cümleleri ekler |
| `guncelle` | Yayındaki sayıyı aynı saatle yeniden yazar: hata düzeltmek veya eksik bölüm eklemek için |
| `ornek zaman harita` | Seçilen görsel türlerinin kopyalanacak JSON'unu yazar; `ornek` listeyi verir |
| `galeri` | Bütün görsel türlerini `docs/galeri.html` sayfasında gösterir |
| `denetle` | Yapı, kapsama, kaynak dengesi, tarih, grafik ve kanıt denetimi. HATA varsa yayın olmaz |
| `uret` | HTML'yi yalnız yerelde üretir |
| `yayinla` | Denetler ve sıraya koyar; saat geçtiyse hemen yayımlar |
| `--json` (bayrak) | Tek JSON zarfı stdout'a, tanı stderr'e yazar (gizli değerler maskelenir; eski metin çıktısı değişmez) |
| `belge URL --sayfa N --limit M` | İzole belge/PDF meta ve sayfa okuma JSON zarfını döner (`MINERU_OCR=0`) |
| `gecmis SORGU` | 90 günlük kaynak olayı hafızasında sızıntısız arama (yalnız `event_id` ve yeniden araştır alanı) |
| `python3 araclar/kiyas.py --ham ham.json [--aday aday.json] --json` | Eski ve yeni olay kümeleme/seçici çıktısını çevrimdışı kıyaslar |

## Geliştirme testleri ve geri alma

- Çevrimdışı doğrulama: `python3 -m compileall -q araclar testler && python3 -m unittest discover -s testler -p 'test_*.py' -v`
- Yeni salt okunur iş akışları: `test.yml` (test ve 20 görsel türü) ile `belge.yml` (elle `workflow_dispatch`, `MINERU_OCR: "0"`).
- Geri alma: `main` dalı `9afcefe` kesitindedir; yeni özelliklerin tamamı varsayılan kapalı bayraklarla ayrılır (`OLAY_V2=0`, `PILOT_*`, `MINERU_OCR=0`, `DIS_SES_ISLEME_AKTIF=False`, `ATOM_AKTIF=0`). Üretimde sorun görülürse ilgili bayrak kapatılır veya ilgili görev commit'i geri alınır; `gh-pages/archive/` ve `taslak/` denetim kayıtlarına dokunulmaz.
- Ayrıntılı metrik ve 14 dilim gözlem planı: [OLCUM_SOZLUGU.md](OLCUM_SOZLUGU.md), [GOLGE_14_DILIM.md](GOLGE_14_DILIM.md), [BELGE_VE_LISANS.md](BELGE_VE_LISANS.md).

## Sorun giderme

| Belirti | Anlamı ve çözüm |
| --- | --- |
| `VERI YOK` | `veri` dalı oluşmamış. Actions'ta toplama işini elle çalıştır. |
| `VERI DALI ... << ESKI` | Zamanlanmış iş gecikmiş ve `basla` ile açılan toplama 5 dakikada bitmemiş. Actions'ta `Haber verisi topla` işine bak; ajan son saatleri aramayla tamamlar. |
| Film ve dizi listesi öncekiyle aynı | Ajan yeni liste yazamadığında son yayımlanan liste gösterilir; bölüm boş kalmaz. |
| `GitHub kaynaklari aciyor` sonrası sonuç yok | `Kaynaklari dogrula` işi çalışmamış. Actions iznini ve `taslak` dalında `.github/workflows/dogrula.yml` olduğunu kontrol et. Yayın durmaz ama UYARI kalır. |
| `HATA ... kanit ifadesi sayfada yok` | Alıntı uydurma, yanlış sayfa veya sayfa değişmiş. Sayfa yeniden açılıp haber düzeltilir. |
| `HATA ... yalniz baslik gibi` | Madde 10 sözcükten kısa. Olay araştırılıp bir iki cümleyle anlatılır veya çıkarılır. |
| `UYARI KAPSAMA` | Birçok yayının yazdığı olay sayıda yok. Önemliyse eklenir, değilse `disarida` alanında gerekçelenir. Yayını durdurmaz. |
| Çok sayıda `otomatik acilamadi` | Bazı siteler GitHub'ı engeller. Ajanın sayfayı kendi aracıyla açmış olması gerekir. |
| Zamanlanmış işler durdu | GitHub, 60 gün commit görmeyen herkese açık repolarda cron'u kapatabilir. Actions sekmesinden yeniden aç. |
| `ERKEN` | Yayına 2 saatten çok var. Gündüz denemesi akşam sayısının yerini kapmasın diye durur. |
| Sayfa 08:00'de değişmedi | Actions'ta `Saatinde yayinla` işinin günlüğüne bak. “kısa sayı için de yeterli madde yok” yazıyorsa iki hesap da çalışmamıştır. |
| Üstte “kısa sayı” yazıyor | Ajan yetişmemiş. `sureler.tsv` sürelerine bak, A'yı 15 dakika öne al. |

Repoya yazmadan denemek için yalnız `topla`, `uret`, `kiyas.py` ve `unittest` komutlarını kullan; `basla`, `kaydet`, `denetle` ve `yayinla` dallara yazabilir.
