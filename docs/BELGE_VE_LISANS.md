# PDF / Belge Kanıtı, Lisans ve Atıf Notu (Görev 09)

> **Eksik dış dosyalar notu:** Görev 09'da anılan `tarife.py`, `mineru.json` ve `middle.json` örnekleri repoda ve yüklemelerde bulunamadı; sınır durum testleri `testler/test_belge.py` içinde açıkça sentetik fikstürlerle yazılmıştır (**saha kabulü bekliyor**).

## Mimari ve Sınırlar
- `araclar/` çekirdeği **hiçbir koşulda MinerU import etmez**.
- `.github/workflows/belge.yml` yalnızca `permissions: contents: read` iznine sahiptir; hiçbir dala yazmaz.
- OCR varsayılan olarak **kapalıdır** (`MINERU_OCR="0"`). Kıyas raporu ve lisans kontrolü sonrasında seçili sayfalarda açılabilir.
- Uzun belge metinleri kamu dallarına yüklenmez; yalnızca `belge_id` ve doğrulanmış açık metadata tutulur.

## MinerU Lisans ve Atıf Koşulu
- MinerU Open Source License (Apache 2.0 + eşik ve atıf eki) uyarınca, kamuya açık çevrim içi bir hizmette MinerU çıktısı kullanıldığında **görünür atıf** (`README.md`, `docs/SISTEM.md` ve site altbilgisi) zorunludur.
- Şu an üretim hattında MinerU **etkin değildir**; HTML haber üretimi belge işi olmadan aynı şekilde devam eder.

## Geri Alma / Kapatma
- `MINERU_OCR="0"` varsayılanıdır. `belge.yml` yalnızca elle `workflow_dispatch` ile tetiklenir; devre dışı bırakmak için workflow'u kapatmak yeterlidir.
