# Veri sözlüğü

## fiyat_gunluk (2.240.518 satır, anahtar: ticker + tarih)

| Kolon | Tür | Açıklama |
|---|---|---|
| ticker | metin | Hisse kodu (`.IS` soneki kırpılmış) |
| tarih | tarih | İşlem günü |
| open, high, low, close | ondalık | Günlük OHLC. Kaynak ve dönemine göre ölçek farklı olabilir (bkz. `olcek_farkli`) |
| volume | ondalık | İşlem hacmi |
| kaynak | metin | `gecmis_dosya`, `gunluk_tablo` ya da `intraday_turev` |
| bar_sayisi | tamsayı | Yalnızca `intraday_turev`: güne toplanan 5 dakikalık bar sayısı |
| negatif_fiyat | mantıksal | open/high/low/close'tan biri ≤ 0 |
| high_low_tutarsiz | mantıksal | high < low |
| olcek_kirilmasi | mantıksal | Fiyat seviyesinin kalıcı olarak ≥20 kat değiştiği gün (ör. 2005 kupür) |
| olcek_farkli | mantıksal | Ölçek kırılmasından önceki tüm satırlar (sonraki veriyle aynı ölçekte değil) |
| aykiri_tik | mantıksal | Kısa süreli, geri dönen sıçrama (tek günlük bozuk değer) |
| ohlc_tutarsiz | mantıksal | open/close, [low, high] aralığının dışında (close > 0 iken) |
| hacim_sifir | mantıksal | volume boş ya da ≤ 0 |
| bayrakli | mantıksal | negatif_fiyat, high_low_tutarsiz, olcek_kirilmasi, olcek_farkli ya da aykiri_tik'ten biri. `ohlc_tutarsiz` ve `hacim_sifir` bu tanıma dahil değil |

## kalite_eksik_gun_hisse (hisse başına)

| Kolon | Açıklama |
|---|---|
| beklenen_gun | Hissenin ilk-son tarihi arasındaki işlem günü sayısı |
| eksik_gun | Bunlardan tabloda olmayanlar |
| ilk_eksik, son_eksik | İlk ve son eksik gün (eksik yoksa boş) |
| eksik_yuzde | eksik_gun / beklenen_gun × 100. Ondalık ayracı nokta; Power BI'da İngilizce (ABD) yerel ayarla okunmalı |

"İşlem günü": o gün en az 300 hissede kaydı olan gün (eşik seçimdir).

## Adım 3 girdileri (veritabanından alınmış, depoda yok)

- `--gunluk` CSV: `ticker, as_of, close, volume` (günlük kapanış tablosu; sütun adları DB'ye aittir)
- `--intraday` CSV: `ticker, gun, open, high, low, close, volume, adet`: 5 dakikalık barların İstanbul tarihine göre günlüğe toplanmış hali (ilk open, en yüksek high, en düşük low, son close, toplam volume, bar sayısı = `adet`)

## Adım 1 girdisi

`*_IS.pkl` dosyaları. Her biri `{"ticker": "THYAO.IS", "ohlcv": DataFrame}`; `ohlcv` tarih indeksli, `open/high/low/close/volume` kolonlu.
