"""Adım 2: kalite bayrakları. Ham satır silinmez; bayrak eklenir, temiz sürüm ayrı yazılır.

Girdi : veri/fiyat_gecmis.parquet (adım 1)
Çıktı : veri/fiyat_gecmis_bayrakli.parquet, veri/fiyat_gecmis_temiz.parquet,
        veri/kalite_ozeti_yil.csv, veri/kalite_ozeti_hisse.csv
"""
import argparse
import os
import sys

import pandas as pd

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(KOK, "src"))
import kalite  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--veri", default=os.path.join(KOK, "veri"))
a = ap.parse_args()

d = pd.read_parquet(os.path.join(a.veri, "fiyat_gecmis.parquet"))
d = d.sort_values(["ticker", "tarih"]).reset_index(drop=True)

d["negatif_fiyat"] = kalite.negatif_fiyat(d)
d["high_low_tutarsiz"] = kalite.high_low_tutarsiz(d)
d = d.join(kalite.olcek_bayraklari(d))
bay = kalite.TARIHSEL_BAYRAKLAR
d["bayrakli"] = d[bay].any(axis=1)

d.to_parquet(os.path.join(a.veri, "fiyat_gecmis_bayrakli.parquet"), index=False)
temiz = d[~d.bayrakli].drop(columns=bay + ["bayrakli"])
temiz.to_parquet(os.path.join(a.veri, "fiyat_gecmis_temiz.parquet"), index=False)

ozet = (d.assign(yil=d.tarih.dt.year).groupby("yil")
          .agg(toplam_satir=("close", "size"), **{b: (b, "sum") for b in bay}, bayrakli=("bayrakli", "sum"))
          .reset_index())
ozet["bayrakli_yuzde"] = (ozet.bayrakli / ozet.toplam_satir * 100).round(2)
ozet.to_csv(os.path.join(a.veri, "kalite_ozeti_yil.csv"), index=False)
hisse = (d.groupby("ticker").agg(satir=("close", "size"), **{b: (b, "sum") for b in bay}, bayrakli=("bayrakli", "sum"))
           .reset_index())
hisse[hisse.bayrakli > 0].sort_values("bayrakli", ascending=False).to_csv(
    os.path.join(a.veri, "kalite_ozeti_hisse.csv"), index=False)

print("toplam", len(d), "temiz", len(temiz), f"({len(temiz) / len(d) * 100:.1f}%)", "temiz hisse", temiz.ticker.nunique())
for b in bay + ["bayrakli"]:
    print(f"{b:20s} satir {int(d[b].sum()):>7d}  hisse {d.loc[d[b], 'ticker'].nunique()}")
print("kalici kirilma:")
print(d[d.olcek_kirilmasi][["ticker", "tarih", "close"]].to_string(index=False))
print("aykiri tik:")
print(d[d.aykiri_tik][["ticker", "tarih", "close"]].to_string(index=False))
