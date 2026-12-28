# Geliştirme İlerlemesi (00 → 13)

- **Başlangıç kesiti:** `main` @ `9afcefe` (v6.8)
- **Geliştirme dalı:** `gelistirme/uygulama-00-13` (yalnız yerel değişiklik; `main` dokunulmadı, push yok)
- **Eksik bulunan dış referans dosyaları:** `Rapor.md`, `pilot.txt`, `uyum.txt`, `detay.txt`, `tarife.py`, `mineru.json`, `middle.json` (yükleme dizininde ve repoda yok; uydurulmadı, ilgili görevlerde sentetik fikstür kullanıldı ve saha kabulü bekliyor olarak işaretlendi).
- **Ortam:** Python 3.12.16, SQLite FTS5 (`unicode61 remove_diacritics 2`) mevcut, `google-chrome` ve `playwright` mevcut, `curl` ve `git` mevcut.

| Görev | Durum | Özet / Komut / Not |
| --- | --- | --- |
| 00 | yerelde doğrulandı | `yardimci.py`, `test_karakterizasyon.py`, `test.yml`; 8/8 geçti. Sentetik HTML: 86.766 B, gzip: 19.990 B. `ornekler.json` 15 üst + 2 `taraf` eski sayısal `kaynak` temizlendi. |
| 01 | yerelde doğrulandı | `araclar/ag.py`, `topla.py` (`temiz`/`url_anahtari`/`get`/`sayfa`/`arsivle`), `test_ag.py`; 16/16 geçti. `id=42` vs `id=43` hatası düzeltildi, PDF/duvar/SSRF/Retry-After/maskeleme eklendi. Canlı site kabulü bekliyor. |
| 02 | yerelde doğrulandı | `araclar/kanit.py`, `test_kanit.py`; 20/20 geçti. `Belge`/`BagimsizKoken`/`Iddia`/`DogrulamaKaydi`, `topla.F` sahiplik eşleme, `kanit_meta.json` şema/hata denetimi, risk sınıfı, `Decimal`/birim/`%`-puan/tarih/durum/çeviri farkı ve `golge_rapor` hazır. Yaptırım 03'te bağlandı. |
| 03 | yerelde doğrulandı | `denetim.py` (`girdi_ozeti`/`karar_ver`/`hazir_html_gecerli`), `uret.py` (`girdi-ozeti` meta), `brifing.py` (`TASLAK`+`kanit_meta.json`, yarış koruması, sıkı `_kisa_sayi`), `dogrula.yml`; 25/25 geçti. |
| 04 | yerelde doğrulandı | `araclar/olay.py`, `topla.DOSYA`/`topla.yml` (`olaylar_tam.jsonl`, `kritik_kuyruk.json`, `olay_gunluk_v2.jsonl`), `test_olay.py`; 29/29 geçti. `OLAY_V2=0` gölge mod; 200 çift etiketli kıyas saha kabulü bekliyor. |
| 05 | yerelde doğrulandı | `araclar/kaynaklar.py`, `brifing.py` (`--json`, `json_zarf`, `_yerel`/`tazele`+`kaynak_saglik.json`), `test_kaynak_saglik.py`; 33/33 geçti. |
| 06 | yerelde doğrulandı (saha kabulü bekliyor) | `araclar/pilot.py`, `docs/KAYNAK_PILOT.md`, `test_pilot.py`; 38/38 geçti. Tüm pilot kaynaklar varsayılan kapalı; `pilot.txt`/`uyum.txt`/`detay.txt` eksik olduğu için canlı uyumluluk ve 14 sayılık gölge ölçüm bekliyor. |
| 07 | yerelde doğrulandı | `araclar/profiller.py`, `docs/EDITOR_PROFILLERI.md`, `The-Daily-Briefing.md` (10 soru + alt blok şema atfı), `test_profiller.py`; 41/41 geçti. |
| 08 | yerelde doğrulandı (görsel onay bekliyor) | `uret.py` (hızlı/eylem 6/3, alt blok, `data-olay-id`/`olay-*`, koşullu `piyasa_notu`, `atom_links`), `sablon.html` (Pro filtre çubuğu, `innerHTML` yok, `?lang=`, gizli hedef aç/odakla), `test_erisilebilirlik_80.py`; 44/44 + Playwright (1280 light / 390 dark / reduced-motion / taşma=0 / js_errors=0). HTML: 99.569 B, gzip: 22.372 B. `docs/onizleme.png` insan onayı sonrası yenilenecek. |
| 09 | yerelde doğrulandı (saha kabulü bekliyor) | `araclar/belge.py`, `.github/workflows/belge.yml` (`contents: read`, `MINERU_OCR=0`), `docs/BELGE_VE_LISANS.md`, `test_belge.py`; 48/48 geçti. `tarife.py`/`mineru.json`/`middle.json` eksik; sentetik testler tamam, gerçek PDF/MinerU deneyi saha kabulü bekliyor. |
| 10 | yerelde doğrulandı (saha kabulü bekliyor) | `araclar/topluluk.py`, `test_topluluk.py`; 53/53 geçti. Tüm kanallar varsayılan kapalı, dış ses işleme kapalı, topluluk yorumu kanıt olamaz. Canlı kanal kabulü bekliyor. |
| 11 | yerelde doğrulandı | `araclar/hafiza.py`, `.gitignore` (`*.sqlite`/`*.db`), `test_hafiza.py`; 90 günlük kaynak olayı indeksi, FTS5 `unicode61 remove_diacritics 2` + standart arama yedeği, günlük modda sızıntı engeli ve bozuk indeks koruması. |
| 12 | yerelde doğrulandı (saha kabulü bekliyor) | `araclar/dagitim.py`, `brifing.py` (`_bas` güvenli `ek_dosyalar`, `uret` `ATOM_AKTIF` kapılı `atom_links`), `test_dagitim.py`; 58/58 geçti. Mix/TR/DE/EN Atom 1.0, 30 sayı sınırı, `tarih-dilim` tekil kimlik, `https://`/saat dilimi doğrulaması ve sahte bildirim katmanı hazır; canlı Pages Atom kontrolü ve gerçek bildirim yetkilendirmesi saha kabulü bekliyor. |
