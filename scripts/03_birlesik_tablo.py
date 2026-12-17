"""Adım 3: geçmiş dosya + günlük tablo + intraday türevi -> veri/fiyat_gunluk.parquet (kaynak kolonlu).

Girdi : veri/fiyat_gecmis_bayrakli.parquet (adım 2) ve iki CSV (bkz. docs/veri_sozlugu.md):
          --gunluk   ticker, as_of, close, volume   (günlük kapanış tablosu)
          --intraday ticker, gun, open, high, low, close, volume, adet   (5 dk barların günlüğe toplanmış hali)
Bu iki CSV, projenin kendi veritabanından alındı ve depoda yok. Betik veritabanına bağlanmaz.

Geçmiş dosyadan sonraki ilk gün ile intraday'in ilk günü arasını günlük tablo doldurur.
"""
import argparse
import os

import pandas as pd

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser()
ap.add_argument("--veri", default=os.path.join(KOK, "veri"))
ap.add_argument("--gunluk", required=True)
ap.add_argument("--intraday", required=True)
a = ap.parse_args()

g = pd.read_parquet(os.path.join(a.veri, "fiyat_gecmis_bayrakli.parquet"))
g["tarih"] = pd.to_datetime(g.tarih)
g["kaynak"] = "gecmis_dosya"
g["bar_sayisi"] = pd.NA
son = g.tarih.max()

s = pd.read_csv(a.gunluk, parse_dates=["as_of"]).rename(columns={"as_of": "tarih"})
s["ticker"] = s.ticker.str.replace(".IS", "", regex=False)
i = pd.read_csv(a.intraday, parse_dates=["gun"]).rename(columns={"gun": "tarih", "adet": "bar_sayisi"})
i["ticker"] = i.ticker.str.replace(".IS", "", regex=False)
ilk_intra = i.tarih.min()

s = s[(s.tarih > son) & (s.tarih < ilk_intra)].copy()
s["kaynak"] = "gunluk_tablo"
i["kaynak"] = "intraday_turev"

bay = ["negatif_fiyat", "high_low_tutarsiz", "olcek_kirilmasi", "olcek_farkli", "aykiri_tik"]
for x in (s, i):
    for b in bay:
        x[b] = False
    x["bayrakli"] = False
cols = ["ticker", "tarih", "open", "high", "low", "close", "volume", "kaynak", "bar_sayisi"] + bay + ["bayrakli"]
out = pd.concat([g[cols], s.reindex(columns=cols), i.reindex(columns=cols)], ignore_index=True)
# Yeni kaynaklarda yalnızca high<low kontrolü burada yapılır; diğerleri adım 4'te
out.loc[out.kaynak != "gecmis_dosya", "high_low_tutarsiz"] = out.high < out.low
out["bayrakli"] = out[bay].any(axis=1)
out = out.drop_duplicates(["ticker", "tarih"]).sort_values(["ticker", "tarih"]).reset_index(drop=True)
out["bar_sayisi"] = out.bar_sayisi.astype("Int64")
out.to_parquet(os.path.join(a.veri, "fiyat_gunluk.parquet"), index=False)
print("satir", len(out), "hisse", out.ticker.nunique(), out.tarih.min().date(), out.tarih.max().date())
print(out.groupby("kaynak").agg(satir=("close", "size"), ilk=("tarih", "min"), son=("tarih", "max"),
                                bayrakli=("bayrakli", "sum")).to_string())
