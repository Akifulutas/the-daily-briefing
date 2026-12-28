# Ölçüm Sözlüğü ve Başarı Eşikleri

Bu sözlük, geliştirme dalında (`gelistirme/uygulama-00-13`) eklenen gölge ve üretim kontrollerinin canlı kabul kararında kullanılacak ölçümlerini tanımlar.

> **Not:** `Promptlar.md` içinde atıf yapılan `Rapor.md` dosyası yükleme dizininde ve repoda yer almamaktadır. Aşağıdaki eşikler mevcut sistem gözlemleri (`docs/SISTEM.md`, 28 Aralık 2026) ve çalışma kitabındaki somut koşullara (`Promptlar.md` Görev 00–13) dayanır. Canlı saha ölçümü yapılmadan hiçbir metrik "sağlandı" yazılmaz.

| Ölçüm | Tanım / Hesaplama | Birim / Hedef Yönü | Kabul veya Devreye Alma Eşiği |
| --- | --- | --- | --- |
| **Girdi özeti uyumu** | `dogrulama.json` (`rapor_ozet`) == `durum.json` (`girdi_ozeti`) == güncel `denetim.girdi_ozeti()` | Boolean (1 = tam uyum) | Her yayında `%100` (eksik veya eski raporla tam yayın = `0`) |
| **200 çift kümeleme precision / recall** | Editörce etiketlenmiş 200 çok dilli/aynı-gün olay çiftinde `olay.kumele` vs `topla.grupla` | Oran (0–1), yüksek iyi | `OLAY_V2=1` açılmadan önce ölçülmesi zorunlu; yanlış birleştirme `topla.grupla`'dan kötü olmamalı |
| **Kayıp iz sayısı (`iz_eksik_sayisi`)** | `olay.iz_denetle()` ile tekil/küme çıktılarından izi kaybolan ham belge | Adet, `0` olmalı | `0` |
| **Kritik kuyruk sızıntısı** | İlk 160 dışında kalıp `kritik_kuyruk.json`'a düşmeyen yüksek öncelikli/kriz adayı | Adet, `0` olmalı | `0` |
| **SNR (seçici sinyal/gürültü)** | Seçilen sayılarda doğrulanmış + bağımsız dayanaklı + tekrar etmeyen haber oranı | Yüzde, yüksek iyi | 14 dilimlik gölgede tabandan düşmemeli |
| **Kaynak sağlığı `regressed`** | `kaynak_saglik.json` içinde daha önce başarılı olup `ardisik_hata >= 2` durumuna düşen akış | Adet, düşük iyi | Erken uyarı üretir; tek başına yayını durdurmaz |
| **Pilot kaynak katkısı** | Son 72 saatte geçerli tarihli kayıt + önceki `topla.F` içinde olmayan özgün olay (`HTTP 200` tek başına sayılmaz) | Adet, pozitif | Yalnız ölçülmüş ek katkı sağlayan kaynak `aktif: True` yapılır |
| **`ACILAMADI` oranı** | `dogrulama.json` içindeki `ACILAMADI` satırı / toplam doğrulanan URL | Yüzde, düşük iyi | 28 Aralık tabanı: 14 / ~247 (`%5,7`); yükselişte kaynak/engel analizi |
| **`kisa_sayi` oranı** | 14 dilimde tam sayı yerine kısa sayı (`ara=True`) çıkan dilim sayısı | Adet / 14 | Hedef: `0` (üst üste arıza yok) |
| **HTML / gzip boyutu** | Sentetik veya gerçek üretilen tek HTML ve `gzip -9` baytı | Bayt, düşük iyi | Sentetik taban: `86.766 B / 19.990 B` → Görev 08 sonrası `99.569 B / 22.372 B` (+2.382 B gzip) |
| **Görsel taşma ve JS hatası** | Playwright 1280 açık / 390 koyu / `reduced-motion` kontrolü | Adet, `0` olmalı | Taşma `0`, `js_errors == 0`; insan görsel onayı sonrası `docs/onizleme.png` |
| **Belge / OCR farkı** | Dijital metin vs `mineru-kit parse` (`middle_json`) tablo/sayfa/dipnot doğruluk kıyası | Oran, yüksek iyi | `MINERU_OCR=1` yalnız seçili sayfa kıyasından sonra açılır |
| **DST zaman sapması** | `Europe/Berlin` ilkbahar (`2026-03-29`) ve sonbahar (`2026-10-25`) geçişinde hedef yayın saati sapması | Saniye, `0` olmalı | `0 sn` (`test_karar.py` ve `test_son_prova.py` ile yerelde doğrulandı) |
| **Canlı Atom doğrulama** | `ATOM_AKTIF=1` sonrası `feed*.xml` XML geçerliliği, tekil `id`, `archive/` linkleri | Boolean | `saha kabulü bekliyor` (canlı GitHub Pages üzerinde henüz açılmadı) |
