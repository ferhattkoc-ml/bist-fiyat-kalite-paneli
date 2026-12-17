"""Adım 5: README için grafikler (Python/matplotlib). Girdi: veri/ altındaki rapor dosyaları. Çıktı: grafikler/*.png

Bu grafikler Power BI panelinden bağımsızdır; aynı rapor dosyalarından üretilir.
"""
import argparse
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser()
ap.add_argument("--veri", default=os.path.join(KOK, "veri"))
ap.add_argument("--cikti", default=os.path.join(KOK, "grafikler"))
ap.add_argument("--hisse", default="THYAO", help="Ölçek kırılması grafiği için hisse")
a = ap.parse_args()
os.makedirs(a.cikti, exist_ok=True)

ANA, VURGU, METIN, IZGARA = "#2f5d8a", "#d1542b", "#2b2b2b", "#e3e3e3"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": "#999", "axes.labelcolor": METIN,
    "text.color": METIN, "xtick.color": METIN, "ytick.color": METIN, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": IZGARA, "grid.linewidth": 0.8,
    "axes.axisbelow": True, "figure.dpi": 150, "savefig.bbox": "tight", "savefig.facecolor": "white",
})


def kaydet(fig, ad):
    fig.savefig(os.path.join(a.cikti, ad))
    plt.close(fig)


def tr(n):
    """Türkçe binlik ayracı (nokta)."""
    return f"{int(n):,}".replace(",", ".")


# 1) Yıla göre bayraklı satır oranı
y = pd.read_csv(os.path.join(a.veri, "kalite_ozeti_yil.csv"))
fig, ax = plt.subplots(figsize=(8, 3.6))
renk = [VURGU if v >= 5 else ANA for v in y.bayrakli_yuzde]
ax.bar(y.yil, y.bayrakli_yuzde, color=renk, width=0.75)
ax.set_title("Yıla göre bayraklı satır oranı", loc="left", fontweight="bold")
ax.set_ylabel("Bayraklı satır (%)")
ax.set_xlim(1999.3, 2026.7)
ax.grid(axis="x", visible=False)
ax.text(0.99, 0.93, "2000–2004: negatif fiyat, high<low, ölçek farkı", transform=ax.transAxes, ha="right", color=VURGU, fontsize=9)
kaydet(fig, "yila_gore_bayrakli_oran.png")

# 2) Bayrak türüne göre satır sayısı
r = pd.read_csv(os.path.join(a.veri, "kalite_raporu_kaynak.csv"))
turler = {"hacim_sifir": "Hacim sıfır", "negatif_fiyat": "Negatif fiyat", "high_low_tutarsiz": "High < Low",
          "ohlc_tutarsiz": "OHLC tutarsız", "olcek_farkli": "Ölçek farklı", "olcek_kirilmasi": "Ölçek kırılması",
          "aykiri_tik": "Aykırı tik"}
t = pd.Series({ad: int(r[k].sum()) for k, ad in turler.items()}).sort_values()
fig, ax = plt.subplots(figsize=(8, 3.6))
ax.barh(t.index, t.values, color=ANA)
ax.set_xscale("log")
ax.set_xlim(0.7, 5e5)
ax.set_xticks([1, 10, 100, 1000, 10000, 100000])
ax.set_xticklabels([tr(v) for v in [1, 10, 100, 1000, 10000, 100000]])
ax.minorticks_off()
ax.set_title("Bayrak türüne göre satır sayısı (logaritmik eksen)", loc="left", fontweight="bold")
for i, v in enumerate(t.values):
    ax.text(v * 1.15, i, tr(v), va="center", fontsize=9)
ax.grid(axis="y", visible=False)
kaydet(fig, "bayrak_turune_gore_satir.png")

# 3) Ölçek kırılması: seçili hissenin kapanışı (logaritmik)
h = pd.read_parquet(os.path.join(a.veri, "fiyat_gunluk.parquet"), columns=["ticker", "tarih", "close", "olcek_kirilmasi"],
                    filters=[("ticker", "=", a.hisse)]).sort_values("tarih")
h = h[h.close > 0]
fig, ax = plt.subplots(figsize=(8, 3.6))
ax.plot(h.tarih, h.close, color=ANA, lw=1.1)
ax.set_yscale("log")
k = h[h.olcek_kirilmasi]
if len(k):
    ax.axvline(k.tarih.iloc[0], color=VURGU, lw=1, ls="--")
    ax.annotate(f"{k.tarih.iloc[0]:%d.%m.%Y}\nölçek kırılması", (k.tarih.iloc[0], h.close.min() * 1.6), xytext=(12, 0),
                textcoords="offset points", color=VURGU, fontsize=9)
ax.set_title(f"{a.hisse} kapanış fiyatı (logaritmik eksen): ölçek kırılması", loc="left", fontweight="bold")
ax.set_xlim(h.tarih.min(), h.tarih.max())
ax.set_ylabel("Kapanış (TL)")
kaydet(fig, "olcek_kirilmasi_ornek.png")

# 4) En çok eksik günü olan hisseler
e = pd.read_csv(os.path.join(a.veri, "kalite_eksik_gun_hisse.csv")).sort_values("eksik_gun", ascending=False).head(10)
e = e.iloc[::-1]
fig, ax = plt.subplots(figsize=(8, 3.8))
ax.barh(e.ticker, e.eksik_gun, color=ANA)
ax.set_title("Eksik işlem günü en çok olan 10 hisse", loc="left", fontweight="bold")
ax.set_xlabel("Eksik gün")
for i, (v, b) in enumerate(zip(e.eksik_gun, e.beklenen_gun)):
    ax.text(v + 0.8, i, f"{int(v)} / {tr(b)}", va="center", fontsize=9)
ax.set_xlim(0, e.eksik_gun.max() * 1.25)
ax.grid(axis="y", visible=False)
kaydet(fig, "eksik_gun_en_cok.png")
print("yazildi:", sorted(os.listdir(a.cikti)))
