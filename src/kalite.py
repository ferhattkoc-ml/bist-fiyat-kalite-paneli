"""Veri kalitesi kuralları. Saf fonksiyonlar: dosya, ağ ya da veritabanı yok; testlenebilir.

Giriş tabloları şu kolonlara sahip olmalı: ticker, tarih, open, high, low, close, volume.
Ölçek fonksiyonları için tablo (ticker, tarih) sırasına dizilmiş ve RangeIndex'li olmalı.
"""
import numpy as np
import pandas as pd

ORAN_ESIK = 50          # iki gün arası kapanış oranı bu kadar kattan büyükse "aday kırılma"
SEVIYE_ESIK = 20        # sıçramanın iki yanındaki medyan oranı bu kadar kattan büyükse "kalıcı seviye değişimi"
PENCERE = 5             # medyanın hesaplandığı gün sayısı
ISLEM_GUNU_MIN_HISSE = 300   # bir gün en az bu kadar hissede varsa işlem günü sayılır

OLCEK_BAYRAKLARI = ["olcek_kirilmasi", "olcek_farkli", "aykiri_tik"]
TARIHSEL_BAYRAKLAR = ["negatif_fiyat", "high_low_tutarsiz"] + OLCEK_BAYRAKLARI


def negatif_fiyat(d: pd.DataFrame) -> pd.Series:
    """open, high, low ya da close değerlerinden biri sıfır veya negatif."""
    return (d[["open", "high", "low", "close"]] <= 0).any(axis=1)


def high_low_tutarsiz(d: pd.DataFrame) -> pd.Series:
    return d.high < d.low


def ohlc_tutarsiz(d: pd.DataFrame) -> pd.Series:
    """close/open, [low, high] aralığının dışında (kapanış pozitifse)."""
    disinda = (d.close > d.high) | (d.close < d.low) | (d.open > d.high) | (d.open < d.low)
    return disinda.fillna(False) & (d.close > 0)


def hacim_sifir(d: pd.DataFrame) -> pd.Series:
    return d.volume.fillna(0) <= 0


def olcek_bayraklari(d: pd.DataFrame) -> pd.DataFrame:
    """Ölçek kırılması, ölçek farkı ve aykırı tik bayrakları.

    Ardışık iki günün kapanış oranı >ORAN_ESIK ya da <1/ORAN_ESIK ise aday sıçramadır.
    Sıçramanın iki yanındaki PENCERE günlük medyanların oranına bakılır:
      - oran >SEVIYE_ESIK veya <1/SEVIYE_ESIK: fiyat seviyesi kalıcı değişmiş (ör. 2005 kupür).
        Sıçrama günü `olcek_kirilmasi`, öncesindeki tüm satırlar `olcek_farkli`.
      - aksi halde kısa süreli sıçrama: komşu medyandan en uzak gün `aykiri_tik`.
    Sıfır ve negatif kapanışlar ölçek analizine girmez.
    """
    if not d.index.equals(pd.RangeIndex(len(d))):
        raise ValueError("Tablo reset_index(drop=True) ile 0..n-1 indeksli olmalı")
    n = len(d)
    kir = np.zeros(n, bool)
    fark = np.zeros(n, bool)
    ay = np.zeros(n, bool)
    for _, g in d.groupby("ticker", sort=False):
        c = g.close.where(g.close > 0).to_numpy(dtype=float)
        pos = g.index.to_numpy()
        if len(c) < 2:
            continue
        oran = c[1:] / c[:-1]
        for i in np.where((oran > ORAN_ESIK) | (oran < 1 / ORAN_ESIK))[0] + 1:
            pre = c[max(0, i - PENCERE):i]
            post = c[i:i + PENCERE]
            if not (np.isfinite(pre).any() and np.isfinite(post).any()):
                continue
            pre_m = np.nanmedian(pre)
            post_m = np.nanmedian(post)
            r = post_m / pre_m
            if r > SEVIYE_ESIK or r < 1 / SEVIYE_ESIK:
                kir[pos[i]] = True
                fark[pos[:i]] = True
            else:
                j = i if abs(np.log(c[i] / pre_m)) > abs(np.log(c[i - 1] / pre_m)) else i - 1
                ay[pos[j]] = True
    return pd.DataFrame({"olcek_kirilmasi": kir, "olcek_farkli": fark, "aykiri_tik": ay}, index=d.index)


def eksik_gunler(d: pd.DataFrame, min_hisse: int = ISLEM_GUNU_MIN_HISSE) -> pd.DataFrame:
    """Hisse başına eksik işlem günü özeti.

    İşlem günü: en az `min_hisse` hissede kaydı olan gün. Her hisse için kendi ilk-son tarihi
    arasındaki işlem günlerinden, tabloda olmayanlar eksik sayılır.
    """
    gun_say = d.groupby("tarih").ticker.nunique()
    islem_gunu = gun_say[gun_say >= min_hisse].index
    ilk = d.groupby("ticker").tarih.min()
    son = d.groupby("ticker").tarih.max()
    satirlar = []
    for t, g in d.groupby("ticker"):
        beklenen = islem_gunu[(islem_gunu >= ilk[t]) & (islem_gunu <= son[t])]
        kayip = beklenen.difference(pd.DatetimeIndex(g.tarih))
        satirlar.append((t, len(beklenen), len(kayip),
                         kayip.min() if len(kayip) else pd.NaT,
                         kayip.max() if len(kayip) else pd.NaT))
    e = pd.DataFrame(satirlar, columns=["ticker", "beklenen_gun", "eksik_gun", "ilk_eksik", "son_eksik"])
    e["eksik_yuzde"] = (e.eksik_gun / e.beklenen_gun * 100).round(2)
    return e
