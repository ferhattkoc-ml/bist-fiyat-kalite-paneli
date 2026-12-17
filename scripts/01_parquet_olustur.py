"""Adım 1: günlük OHLCV pickle dosyaları -> tek Parquet. Kaynak klasöre yalnızca okuma yapılır.

Beklenen giriş: klasörde `*_IS.pkl` dosyaları; her biri {"ticker": "THYAO.IS", "ohlcv": DataFrame}
(ohlcv: tarih indeksli, open/high/low/close/volume kolonlu).

Kullanım: python scripts/01_parquet_olustur.py --kaynak /yol/ham-veri
"""
import argparse
import glob
import os

import pandas as pd

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ap = argparse.ArgumentParser()
ap.add_argument("--kaynak", required=True, help="*_IS.pkl dosyalarının klasörü")
ap.add_argument("--cikti", default=os.path.join(KOK, "veri"), help="Parquet'in yazılacağı klasör")
a = ap.parse_args()
os.makedirs(a.cikti, exist_ok=True)

parcalar = []
for yol in sorted(glob.glob(os.path.join(a.kaynak, "*_IS.pkl"))):
    d = pd.read_pickle(yol)
    o = d["ohlcv"].copy()
    o.index = pd.to_datetime(o.index).tz_localize(None).normalize()
    o = o[["open", "high", "low", "close", "volume"]]
    o.insert(0, "ticker", d["ticker"].replace(".IS", ""))
    o.index.name = "tarih"
    parcalar.append(o.reset_index())

df = pd.concat(parcalar, ignore_index=True)
df = df.dropna(subset=["close"]).drop_duplicates(["ticker", "tarih"]).sort_values(["ticker", "tarih"])
cikti = os.path.join(a.cikti, "fiyat_gecmis.parquet")
df.to_parquet(cikti, index=False)
print("satir", len(df), "hisse", df.ticker.nunique(), df.tarih.min().date(), df.tarih.max().date())
print("bos open/high/low/volume:", int(df.open.isna().sum()), int(df.high.isna().sum()),
      int(df.low.isna().sum()), int(df.volume.isna().sum()))
print("close<=0:", int((df.close <= 0).sum()), " high<low:", int((df.high < df.low).sum()))
