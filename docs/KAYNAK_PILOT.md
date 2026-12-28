# Kaynak Genişletme Pilotu (Görev 06)

> **Eksik dış dosyalar notu:** Görev 06'da anılan `pilot.txt`, `uyum.txt` ve `detay.txt` dosyaları bu oturumun yüklemelerinde ve depoda bulunamadı. Bu nedenle hiçbir canlı uyumluluk sonucu uydurulmamıştır; tüm pilot kaynaklar `araclar/pilot.py` içinde **`aktif: False`** olarak tanımlanmıştır (**saha kabulü bekliyor**).

## Kullanım, Yeniden Yayın ve Kapatma Koşulları

| Kaynak | Dalga | Bayrak | Yöntem | Kullanım / Yeniden Yayın Notu |
| --- | --- | --- | --- | --- |
| EPDK, BTK, Stadt Aachen, ASEAG | 1 | `PILOT_EPDK` / `PILOT_BTK` / `PILOT_AACHEN` / `PILOT_ASEAG` | Keşif sayfası → tarihli belge | Yalnız başlık, tarih ve özgün bağlantı alınır; keşif sayfası kanıt değildir. Hukuki koşullar saha kabulünde doğrulanacak. |
| RKI, Bundesagentur (BA), DWD | 2 | `PILOT_RKI` / `PILOT_BA` / `PILOT_DWD` | RSS / keşif / DWD sabit sarmal | DWD saat dilimi, uyarı bitişi, bölge ve tekrar kontrolü zorunludur; atıf şartı kontrol edilecek. |
| Quanta, LWN, vLLM Releases | 2 | `PILOT_QUANTA` / `PILOT_LWN` / `PILOT_VLLM` | RSS / GitHub Atom | Yalnız kısa özgün özet + kaynak bağlantısı; tam metin kopyalanmaz. |
| Krebs, Schneier, SemiAnalysis, Rust, KiCad | 3 | `PILOT_*` | Kapalı aday | Yalnız 14 sayılık gölge ölçümde ek katkı kanıtlanırsa açılır. |

## Geri Alma

- Tüm pilot kaynaklar varsayılan kapalıdır (`aktif: False`, ortam bayrakları verilmediği sürece devre dışı).
- Açılan bir kaynağı kapatmak için ilgili `PILOT_*` bayrağını `0` yap veya `araclar/pilot.py` içinde `aktif: False` bırak. `araclar/topla.py` içindeki `F` listesi değişmediği için ana üretim hattı etkilenmez.
