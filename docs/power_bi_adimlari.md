# Power BI kurulum adımları ve tuzaklar

Power BI Desktop (Windows) ile, Fabric kullanmadan, doğrudan dosyalardan.

## Veri yükleme
1. **Veri al > Daha fazla > Parquet** ile `fiyat_gunluk.parquet` (`Klasör` bağlayıcısı Binary listeler, veriyi açmaz; "Dosyaları Birleştir" Parquet'i metin gibi okuyup bozuk karakter gösterir).
2. **Metin/CSV** ile `dim_hisse.csv` (UTF-8) ve `kalite_eksik_gun_hisse.csv`.
3. `kalite_eksik_gun_hisse` içinde `eksik_yuzde`: Power Query'de **Tür değiştir > Yerel ayar kullanarak > Ondalık sayı > İngilizce (ABD)**. Türkçe yerel ayarda `2.09` değeri `209` okunur.

## Model
- `dim_hisse[ticker]` 1 → \* `fiyat_gunluk[ticker]`. `dim_hisse`'te ticker benzersiz olmalı (kaynakta yinelenen satır olursa ilişki kurulmaz).
- `dim_tarih = CALENDAR(DATE(2000,1,1), DATE(2026,12,31))`, **Tarih tablosu olarak işaretle**, `Yıl = YEAR(dim_tarih[Date])`, `dim_tarih[Date]` 1 → \* `fiyat_gunluk[tarih]`.

## Bilinen tuzaklar
- Kapanış ölçüleri tek hisse seçiliyken kullanılmalı (dilimleyici). Seçim yoksa tüm hisselerin en büyük kapanışı çıkar.
- 20 günlük hareketli ortalama 26 yıllık günlük seride "sorgu mevcut kaynakları aştı" verdi; görsele tarih filtresi koyunca çözüldü.
- Ölçü biçimini (yüzde, ondalık basamak) **sol tıklayıp** Ölçü araçları şeridinden ayarla.
- 2005 öncesi fiyatlar 6 sıfır atılmadan önceki ölçekte; yıllık değişim 2005'te anlamsız çıkar.
