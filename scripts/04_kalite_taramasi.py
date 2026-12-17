"""Adım 4: birleşik tabloda kalite taraması. Rapor dosyaları üretir.

Girdi : veri/fiyat_gunluk.parquet (adım 3)
Çıktı : veri/kalite_eksik_gun_hisse.csv, veri/kalite_raporu_kaynak.csv, veri/fiyat_gunluk_taranmis.parquet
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

d = pd.read_parquet(os.path.join(a.veri, "fiyat_gunluk.parquet"))
d = d.sort_values(["ticker", "tarih"]).reset_index(drop=True)
d["tarih"] = pd.to_datetime(d.tarih)
yeni = d.kaynak != "gecmis_dosya"

# Ölçek kontrolleri tüm seri üzerinde çalışır (yeni satırlar için bağlam gerekir), sonuç yalnızca yeni satırlara yazılır
ob = kalite.olcek_bayraklari(d)
print("gecmis olcek_kirilmasi: yeni", int(ob.olcek_kirilmasi[~yeni].sum()), "eski", int(d.loc[~yeni, "olcek_kirilmasi"].sum()),
      "| aykiri tik: yeni", int(ob.aykiri_tik[~yeni].sum()), "eski", int(d.loc[~yeni, "aykiri_tik"].sum()))
d["yeni_olcek_kirilmasi"] = ob.olcek_kirilmasi & yeni
d["yeni_aykiri_tik"] = ob.aykiri_tik & yeni

d["ohlc_tutarsiz"] = kalite.ohlc_tutarsiz(d)
d["hacim_sifir"] = kalite.hacim_sifir(d)

eksik = kalite.eksik_gunler(d)
eksik.sort_values("eksik_gun", ascending=False).to_csv(os.path.join(a.veri, "kalite_eksik_gun_hisse.csv"), index=False)

kon = ["negatif_fiyat", "high_low_tutarsiz", "olcek_kirilmasi", "olcek_farkli", "aykiri_tik", "ohlc_tutarsiz", "hacim_sifir"]
d["olcek_kirilmasi"] = d.olcek_kirilmasi | d.yeni_olcek_kirilmasi
d["aykiri_tik"] = d.aykiri_tik | d.yeni_aykiri_tik
rapor = d.groupby("kaynak").agg(satir=("close", "size"), **{k: (k, "sum") for k in kon}).reset_index()
rapor.to_csv(os.path.join(a.veri, "kalite_raporu_kaynak.csv"), index=False)
print(rapor.to_string(index=False))
print("\nislem gunu esigi:", kalite.ISLEM_GUNU_MIN_HISSE, "| eksik gunu olan hisse:", int((eksik.eksik_gun > 0).sum()),
      "| toplam eksik:", int(eksik.eksik_gun.sum()))
print("en cok eksik gunu olan 8 hisse:")
print(eksik.sort_values("eksik_gun", ascending=False).head(8).to_string(index=False))
print("\nhacim_sifir yeni veri:", int((d.hacim_sifir & yeni).sum()), "| ohlc_tutarsiz yeni:", int((d.ohlc_tutarsiz & yeni).sum()))
d.to_parquet(os.path.join(a.veri, "fiyat_gunluk_taranmis.parquet"), index=False)
