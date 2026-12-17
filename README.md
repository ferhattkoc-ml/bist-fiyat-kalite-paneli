# BIST Günlük Fiyat Verisi: Kalite Analizi ve Power BI Paneli

630 hissenin 2,24 milyon satırlık günlük fiyat verisinde (2000–2026) veri kalitesi sorunlarını kurallarla bulup işaretleyen bir Python hattı ve sonuçları gösteren üç sayfalık bir Power BI paneli.

**Öne çıkanlar**
- Ham satır silinmez; her sorun ayrı bir **bayrak kolonu** olur. Analizi yapan, bayraklı satırları dahil edip etmemeye kendisi karar verir.
- Kalite kuralları `src/kalite.py` içinde, dosya ve veritabanından bağımsız saf fonksiyonlar. **9 birim test** sentetik veriyle sınar.
- Power BI tarafında ilişkili veri modeli, tarih tablosu ve 17 DAX ölçüsü (zaman zekâsı dahil).
- Hat yeniden yazıldığında çıktının eski sürümle **hücre hücre aynı** olduğu doğrulandı (2.240.518 satır).

> **Fabric hakkında not:** Microsoft Fabric'e bağlanamadım. Panel Fabric üzerinde değil, **Power BI Desktop'ta doğrudan Parquet ve CSV dosyalarından** kuruldu. Veri ve `.pbix` dosyası bu depoda yok (`.pbix` veriyi içine gömer).

## Ne bulundu

Bayraklı satır oranı **%2,33**; neredeyse tamamı 2000–2004 arasında.

![Yıla göre bayraklı satır oranı](grafikler/yila_gore_bayrakli_oran.png)

| Bayrak | Satır | Anlamı |
|---|---|---|
| `negatif_fiyat` | 46.876 | open/high/low/close'tan biri ≤ 0 (52 hisse) |
| `high_low_tutarsiz` | 40.195 | high < low (52 hisse) |
| `olcek_kirilmasi` | 15 | Fiyat seviyesinin bir günde kalıcı olarak ≥20 kat değiştiği gün (14 hisse) |
| `olcek_farkli` | 5.235 | Bu kırılmalardan önceki satırlar, sonraki veriyle aynı ölçekte değil (14 hisse) |
| `aykiri_tik` | 1 | Kısa süreli, geri dönen tek günlük sıçrama (TRHOL, 2025-01-10) |
| `ohlc_tutarsiz` | 9.068 | Açılış/kapanış, [low, high] aralığının dışında |
| `hacim_sifir` | 81.139 | Hacim boş ya da sıfır |

![Bayrak türüne göre satır sayısı](grafikler/bayrak_turune_gore_satir.png)

### Bulgular

- **2000–2004:** Negatif fiyat ve high<low satırlarının büyük kısmı bu yıllarda. Veri kaynağının geriye dönük düzeltmesinden gelen bir artefakt gibi görünüyor, ama bunu doğrulamadım.
- **Ölçek kırılmaları:** 15 kırılmanın çoğu 2000–2004 arasında. 2005-01-03'teki THYAO ve KENT kırılmaları, 6 sıfır atılan kupür dönemine denk geliyor. THYAO kapanışı 2004 sonunda 0,0009, 2005 sonunda 0,96. Bu yüzden THYAO'nun 2005 yıllık değişimi paneldeki matriste 1.049,51 (yani %104.951) çıkıyor: gerçek getiri değil, ölçek farkı.

  ![THYAO ölçek kırılması](grafikler/olcek_kirilmasi_ornek.png)

- **Eksik günler:** "İşlem günü", en az 300 hissede kaydı olan gün olarak tanımlandı. 55 hissede toplam 507 eksik gün var. ZRGYO, SELEC, SARAE ve SSAAT'ın 2026-07-31 – 2026-10-15 arası (55 gün) kaydı yok.

  ![En çok eksik günü olan hisseler](grafikler/eksik_gun_en_cok.png)

- **Kaynaklar arası fark:** Günlük tablonun kapanışı ile 5 dakikalık barlardan türetilen kapanış arasında medyan %0,22 fark var. Sebebinin son barın resmî kapanıştan farklı olması olduğunu düşünüyorum, doğrulamadım.

## Power BI paneli

| Fiyat Paneli | Veri Kalitesi |
|---|---|
| ![Fiyat Paneli](ekran_goruntuleri/sayfa1_fiyat_paneli.png) | ![Veri Kalitesi](ekran_goruntuleri/sayfa2_veri_kalitesi.png) |

| Zaman Analizi | Veri Modeli |
|---|---|
| ![Zaman Analizi](ekran_goruntuleri/sayfa3_zaman_analizi.png) | ![Model](ekran_goruntuleri/model_gorunumu.png) |

Görüntülerde THYAO seçili. Kapanış ölçüleri tek hisse için tasarlandı (bkz. Sınırlamalar).

- **Model:** `dim_hisse` (1) → `fiyat_gunluk` (\*), `dim_tarih` (1) → `fiyat_gunluk` (\*), `kalite_eksik_gun_hisse` ayrı özet tablo.
- **Ölçüler:** [`dax/olculer.dax`](dax/olculer.dax). Toplamlar, günlük getiri, 20 günlük hareketli ortalama, `SAMEPERIODLASTYEAR` ile yıllık değişim ve yedi bayrak sayacı.
- **Kurulum adımları ve tuzaklar:** [`docs/power_bi_adimlari.md`](docs/power_bi_adimlari.md).

### Karşılaşılan sorunlar

- **Kaynak sınırı:** 26 yıllık günlük veride 20 günlük hareketli ortalama "sorgu mevcut kaynakları aştı" hatası verdi. Görsele tarih filtresi (2025 başı) eklenince çözüldü.
- **Ondalık ayracı:** Türkçe yerel ayarda `2.09` değeri `209` okundu (`eksik_yuzde`). Power Query'de İngilizce (ABD) yerel ayarıyla dönüştürülerek düzeltildi.
- **Yinelenen anahtar:** `dim_hisse` kaynağında iki hisse ikişer kez vardı, bire-çok ilişki kurulamadı. Yinelenenler kaldırıldı (823 → 821 satır).
- **−%100 yıllık değişim:** Önceki yıl verisi olmayan hisselerde `BLANK() - 1` −1 veriyordu. Ölçüye `ISBLANK` kontrolü eklendi.

## Veri kaynakları

Fiyat verisinin tamamı [yfinance](https://github.com/ranaroussy/yfinance) (Yahoo Finance) üzerinden alındı. yfinance, Yahoo Finance verisine erişen resmî olmayan bir istemcidir; veri Yahoo'nun kullanım şartlarına tabidir. Bu yüzden veri depoya konmadı. Yahoo Finance verisi borsanın resmî kaydı değildir; bu projede bulunan bozuklukların bir kısmı bu kaynağın özelliğinden gelebilir.

| Kaynak | Dönem | Satır |
|---|---|---|
| `gecmis_dosya` | 2000-05-10 – 2026-07-21 | 2.177.357 |
| `gunluk_tablo` | 2026-07-22 – 2026-07-30 | 2.748 (yalnızca kapanış ve hacim) |
| `intraday_turev` | 2026-07-31 – 2026-12-16 | 60.413 (5 dakikalık barlardan günlüğe toplanmış) |

Kolon açıklamaları: [`docs/veri_sozlugu.md`](docs/veri_sozlugu.md).

## Hat ve yeniden üretim

```
01_parquet_olustur    pickle dosyaları  ->  veri/fiyat_gecmis.parquet
02_kalite_bayraklari  fiyat_gecmis      ->  bayrakli + temiz Parquet, yıl/hisse özet CSV
03_birlesik_tablo     + günlük tablo + intraday türevi  ->  veri/fiyat_gunluk.parquet
04_kalite_taramasi    ohlc/hacim bayrakları, eksik gün raporu, kaynak raporu
05_grafikler          README grafikleri (matplotlib)
```

```bash
pip install -r requirements.txt
python -m pytest tests            # 9 test
python scripts/01_parquet_olustur.py --kaynak /yol/ham-veri
python scripts/02_kalite_bayraklari.py
python scripts/03_birlesik_tablo.py --gunluk gunluk.csv --intraday intraday.csv
python scripts/04_kalite_taramasi.py
python scripts/05_grafikler.py
```

Giriş biçimleri `docs/veri_sozlugu.md` içinde. Ham veri ve 3. adımın iki CSV'si depoda olmadığı için hat baştan sona bu depodan çalıştırılamaz; betikler yöntemi gösterir. Testler ve `src/kalite.py` ise veriye ihtiyaç duymadan çalışır (`.github/workflows/test.yml` her push'ta testleri koşar).

## Sınırlamalar

- Eşikler (günlük oran 50x, pencere medyan oranı 20x, işlem günü için 300 hisse) benim seçimim. Yalnızca TRHOL'un tek günlük sıçraması elle doğrulandı; 15 ölçek kırılması ve eksik gün tespiti kurallarla üretildi, tek tek incelenmedi.
- Bayraklar kural tabanlıdır. 2000–2004 sorunlarının kaynağı hakkındaki açıklamalar hipotezdir.
- `Son Kapanış`, `Önceki Kapanış`, `Geçen Yıl Kapanış` ve `Hareketli Ortalama 20` tek hisse seçiliyken anlamlıdır. Hisse seçilmezse tüm hisselerin en büyük kapanışı çıkar.
- 2005'ten önceki fiyatlar 6 sıfır atılmadan önceki ölçekte kaldığı için yıllık değişim 2005'te anlamsızdır. Düzeltme yapılmadı, işaretlendi.
- DAX ölçüleri için otomatik test yok; yedi bayrak sayacı Python çıktısıyla elle karşılaştırıldı.
- Panel yalnızca ekran görüntüleriyle belgelendi; `.pbix` yayınlanmadı.
