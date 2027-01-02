# Sistemi geliştirecek ajan için: sıradaki işler

Günlük sayıyı hazırlayan ajan bu dosyayı okumaz; o yalnız `The-Daily-Briefing.md` ile çalışır. Bu dosya kodu geliştiren ajan içindir. Bir işi bitirince buradan sil, sonucu `docs/SISTEM.md` Bölüm 9'a yaz.

## Kurallar

1. Üretim `main` dalındaki kodu çalıştırır. Bir düzeltme `main`'e girmeden 08:00 ve 20:00 sayılarını etkilemez.
2. Küçük, tek konulu değişiklik yap. Bitmemiş veya hiçbir yerden çağrılmayan modülü `main`'e taşıma.
3. Her değişiklikten sonra `python3 -m unittest discover -s testler`. `test.yml` aynısını GitHub'da çalıştırır.
4. Denetimi değiştirdiysen gerçek bir sayıyla da dene: `taslak` dalındaki `icerik.json` ve `kanit.tsv` dosyalarını geçici bir klasöre al, `BRIFING_CALISMA` ile orayı göster. Yapay test verisi aşağıdaki 1. hatayı göstermemişti.
5. Canlı dallara (`taslak`, `veri`, `gh-pages`) deneme için yazma. `BRIFING_REPO=file:///…` ile yerel bir çıplak kopya kullan.

## Dallar

Geliştirme yalnız `main` dalında yapılır (kullanıcı kararı, 28 Aralık 2026). Kullanıcı istemedikçe yeni dal açma. Sayı hazırlanırken (07:00–08:00 ve 19:00–20:00) `main`'e yazma.

| Dal | Görev |
| --- | --- |
| `main` | Kod, talimat ve belgeler |
| `veri`, `taslak`, `gh-pages`, `raporlar` | Geliştirme dalı değildir: toplanan veri, yazılan sayı, canlı site ve arşiv, inceleme raporları. **Silinirse yayın durur** (`raporlar` hariç). |

`gelistirme/uygulama-00-13` ve `erisim-denemesi` artık kullanılmaz, silinebilir. İlkinin uygun fikirleri 7.1'de yeniden yazıldı (`SISTEM.md` 9.5). Son kaydı `11fb39b`.

## Sayı raporları

`raporlar` dalında her incelenen sayının klasörü vardır (`DİLİM/rapor.md`). Yeni bir işe başlamadan son rapora bak: orada tekrar eden hata varsa bu listeye ekle.

## Açık geliştirme fikirleri

| Fikir | Neden | Kabul ölçütü |
| --- | --- | --- |
| `ACILMAZ` listesini `dogrulama.json` geçmişinden kendiliğinden güncelle | Liste elle yazıldı; siteler açılıp kapanıyor. 24–28 Aralık'ta 293 adres denemesi açılmadı, 115'i yalnız ekonomim.com ve dunya.com | Haftada bir yenilenir, bir kez açılan site listeden çıkar |
| Toplamanın seyrekliğini gider | “Saatte bir” iş günde 1–4 kez çalıştı; 28 Aralık öğleden sonra veri 8 saat eskiydi. `basla` yeni toplamayı tetikler ama 5 dakika bekletir | Ajan başladığında veri 60 dakikadan yeni |
| Doğrulama hatalarının özetini tut | 29 çalışmada 238 `YOK`, 171 `SAYI` hatası çıktı. Hangi masada toplandığı bilinirse talimat düzeltilir | `docs/` altında kaynak ve bölüm başına sayım |
| 7.4'ün etkisini ölç | Tekrar, zayıf kaynak ve süre ölçüldü (`SISTEM.md` 9.7); yeni kurallar bunları azaltmalı, sayıyı inceltmemeli | 10 sayıda tekrar en çok 8, madde sayısı 95'in altına inmiyor, `EKSIK` ile biten sayı en çok 2 |
| Son 15 dakikada duran ajan | Ajan 07:45'ten sonra durursa 07:59'da henüz “bıraktı” sayılmaz; kısa sayı çıkar ve B gelmezse öyle kalır | Saat geçtikten sonra 15 dk sessizlik dolunca dolu taslak tam sayıya dönüşür (`yayin.yml` ikinci adım ister, aynı dosya `taslak` dalında da değişmeli) |
| Açık Aachen kaynağı | antenneac.de, filmpost.de, lebendiges-aachen.de, aachen.de ve staedteregion-aachen.de akışları 2 Ocak'ta GitHub'dan açılmadı; iki yerel akış eklendi ama az haber veriyor | Sayfadan başlık ayıklayan ve haftada 5+ haber veren bir kaynak |
| 14 sayılık kalite ölçümü | Kaç yayının yazdığı olayın kaçı sayıda, kaç bölüm zayıf, süre kaç dakika: 7.1'in etkisi ancak böyle görülür | 14 ardışık sayının tablosu |
