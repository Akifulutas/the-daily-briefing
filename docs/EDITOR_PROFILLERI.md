# Editöryel Profiller ve Örnekler (Görev 07)

Bu belge `araclar/profiller.py` şemasının insan/ajan referansıdır. Günlük ajan yalnız `The-Daily-Briefing.md` dosyasını okur; zorunlu kurallar orada kısa tutulmuştur, araç doğrulaması `profiller.py` içindedir.

## 6 Profil

| Profil | İsteğe bağlı alt bloklar (`[tr, de, en]`) | Basic görünümde gösterilen | Temel kural |
| --- | --- | --- | --- |
| `hayat_ve_hak` | `etki`, `arkaplan`, `degisim`, `topluluk` | Ana özet + `etki` + kritik uyarı | Somut etki, kapsam dışı gruplar ve aşama (tasarı/kabul/yürürlük/ilk ödeme). |
| `teknoloji_ai` | `arkaplan`, `etki`, `topluluk`, `kanit_notu`, `degisim` | Ana özet + `etki` | Kendi ölçümü vs bağımsız ölçüm ayrımı; topluluk görüşü olgu değildir. |
| `bilim_arastirma` | `kanit_notu`, `arkaplan`, `etki`, `degisim` | Ana özet + `kanit_notu` | Çalışma türü (ön baskı/hayvan/insan), örneklem ve sınırlar; basın bülteni sonuç sayılmaz. |
| `ekonomi_finans` | `etki`, `arkaplan`, `degisim` | Ana özet + `etki` | Baz çizgisi, birim, dönem, gerçekleşen/tahmin ayrımı. |
| `derin_okuma` | `arkaplan`, `etki`, `topluluk` | Ana özet | Yazarın iddiası olgu gibi sunulmaz; sorun, çözüm ve çıkarım ayrılır. |
| `kriz_ve_dunya` | `arkaplan`, `etki`, `degisim`, `topluluk` | Ana özet + `etki` + kritik uyarı | En az iki bağımsız kaynak; çelişkiler aktörlere atfedilir. |

Eksik opsiyonel alt blok ana haberi düşürmez ve boş kutu basmaz; ancak ana iddia desteksizse haber yayınlanmaz.

## Kurgusal İyi ve Kötü Örnekler

### 1. Ulaşım (`hayat_ve_hak`)
- **Kötü:** “Bilet kuralları 2027'de güncellendi, herkes etkilenecek.” *(Tutar, kapsam dışı grup, yürürlük tarihi ve yapılacak iş yok.)*
- **İyi:** “Aylık bilet fiyatı 1 Ocak 2027 itibarıyla 58 avrodan 63 avroya çıkıyor. Mevcut aboneler değişiklikten önce sözleşmelerini kontrol etmeli; eyalet destekli öğrenci indirimi kapsam dışında bırakıldı.”

### 2. Bilim (`bilim_arastirma`)
- **Kötü:** “Üniversite basın bülteni yeni ilacın hastalığı çözdüğünü kanıtladı.” *(Basın bültenini olumlu sonuç gibi sunuyor.)*
- **İyi:** “Üniversite ekibinin 42 fare üzerinde yürüttüğü ön baskı çalışmada yeni bileşik belirtileri azalttı. İnsan deneyi henüz yapılmadı ve bulgu bağımsız olarak tekrarlanmadı.”

### 3. Yapay Zekâ (`teknoloji_ai`)
- **Kötü:** “Yeni model rakibini geride bıraktı; geliştiricilerin tamamı ona geçiyor.” *(Kendi ölçümü ile bağımsız test karışmış, temelsiz topluluk genellemesi.)*
- **İyi:** “Şirketin kendi ölçümüne göre model kod testinde yüzde 4 daha yüksek puan aldı; bağımsız benchmark sonucu henüz yayımlanmadı. Kamuya açık forum yorumlarında düşük bellek kullanımı olumlu, Türkçe doğruluk ise tartışmalı değerlendirildi.”
