# 14 Dilimlik Gölge Gözlem Şablonu (7 Gün × Sabah/Akşam)

Bu tablo, üretim geçişi öncesinde **yeni gölge katmanlarını** (`olay.py`, `kaynaklar.py`, `pilot.py`, `kanit.py`) canlı akışta 7 gün boyunca (14 dilim) ölçmek için kullanılır.

> **Kural:** Henüz gözlenmemiş dilimler **`—`** bırakılır; hiçbir boş hücre `0` veya "temiz" olarak doldurulmaz. Mevcut durum: **0 / 14 dilim ölçüldü** (tüm canlı ölçümler **saha kabulü bekliyor**).

| # | Dilim (`YYYY-AA-GG-sabah\|aksam`) | Üretim (`tam`/`kisa`/`yok`) | Süre (dk) | `OLAY_V2` eski / yeni küme | Çelişki / Kayıp iz | `ACILAMADI` / Toplam URL | `regressed` akış | Pilot 72sa geçerli | Girdi özeti uyumu | Not / Geri alma gereği |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 01 | — | — | — | — | — | — | — | — | — | — |
| 02 | — | — | — | — | — | — | — | — | — | — |
| 03 | — | — | — | — | — | — | — | — | — | — |
| 04 | — | — | — | — | — | — | — | — | — | — |
| 05 | — | — | — | — | — | — | — | — | — | — |
| 06 | — | — | — | — | — | — | — | — | — | — |
| 07 | — | — | — | — | — | — | — | — | — | — |
| 08 | — | — | — | — | — | — | — | — | — | — |
| 09 | — | — | — | — | — | — | — | — | — | — |
| 10 | — | — | — | — | — | — | — | — | — | — |
| 11 | — | — | — | — | — | — | — | — | — | — |
| 12 | — | — | — | — | — | — | — | — | — | — |
| 13 | — | — | — | — | — | — | — | — | — | — |
| 14 | — | — | — | — | — | — | — | — | — | — |

## 14 Dilim Sonrası Karar Kapıları

- **Bayrak açma (`OLAY_V2`, pilot kaynaklar, `ATOM_AKTIF`, `MINERU_OCR`):** Her bayrak tek başına ve ayrı kararla açılır; hiçbir bayrak toplu etkinleştirilmez.
- **Durdurma / geri alma:** Herhangi bir dilimde `kayıp iz > 0`, eski `girdi_ozeti` ile yayın onayı, bozuk arşiv veya `regressed` patlaması görülürse ilgili bayrak kapatılır (`0` / `aktif: False`), önceki `gh-pages/archive/` ve `taslak/` denetim kayıtlarına dokunulmadan `main` @ `9afcefe` veya ilgili görev commit'i geri alınır.
- **Workflow uyarısı:** `.github/workflows/*.yml` değiştiğinde üretime geçişte `taslak` dalındaki workflow kopyası da senkronize edilmelidir.
