import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import kalite  # noqa: E402


def seri(ticker, kapanislar, baslangic="2020-01-01", **ekstra):
    """Her gün için open=high=low=close olan basit bir fiyat serisi."""
    t = pd.bdate_range(baslangic, periods=len(kapanislar))
    c = np.array(kapanislar, dtype=float)
    d = pd.DataFrame({"ticker": ticker, "tarih": t, "open": c, "high": c, "low": c, "close": c, "volume": 1000.0})
    for k, v in ekstra.items():
        d[k] = v
    return d


def birlestir(*parcalar):
    return pd.concat(parcalar, ignore_index=True).sort_values(["ticker", "tarih"]).reset_index(drop=True)


def test_negatif_fiyat_ve_high_low():
    d = seri("A", [10, 10, -1, 10, 10])
    d.loc[3, ["high", "low"]] = [9, 11]          # high < low
    assert kalite.negatif_fiyat(d).tolist() == [False, False, True, False, False]
    assert kalite.high_low_tutarsiz(d).tolist() == [False, False, False, True, False]


def test_ohlc_tutarsiz_ve_hacim_sifir():
    d = seri("A", [10, 10, 10])
    d.loc[1, "high"] = 9                          # close > high
    d.loc[2, "volume"] = 0
    assert kalite.ohlc_tutarsiz(d).tolist() == [False, True, False]
    assert kalite.hacim_sifir(d).tolist() == [False, False, True]


def test_kalici_olcek_kirilmasi_ve_olcek_farkli():
    # 2005 kupür benzeri: fiyat bir gecede ~1000 kat artıyor ve orada kalıyor
    d = birlestir(seri("A", [0.001] * 10 + [1.0] * 10))
    b = kalite.olcek_bayraklari(d)
    assert b.olcek_kirilmasi.sum() == 1 and b.olcek_kirilmasi[10]
    assert b.olcek_farkli[:10].all() and not b.olcek_farkli[10:].any()
    assert not b.aykiri_tik.any()


def test_tek_gunluk_sicrama_aykiri_tik_olur_kirilma_degil():
    d = birlestir(seri("A", [10] * 10 + [1000] + [10] * 10))
    b = kalite.olcek_bayraklari(d)
    assert b.aykiri_tik.sum() == 1 and b.aykiri_tik[10]
    assert not b.olcek_kirilmasi.any() and not b.olcek_farkli.any()


def test_normal_seri_bayraksiz_ve_hisseler_birbirini_etkilemez():
    d = birlestir(seri("A", [10, 11, 12, 11, 10, 11]), seri("B", [1000, 1001, 1002, 1001, 1000, 1001]))
    b = kalite.olcek_bayraklari(d)
    assert not b.any().any()


def test_olcek_negatif_ve_sifir_kapanisi_yok_sayar():
    d = birlestir(seri("A", [10, 10, -5, 0, 10, 10, 10]))
    b = kalite.olcek_bayraklari(d)
    assert not b.any().any()


def test_olcek_indeks_kontrolu():
    d = seri("A", [1, 2, 3]).iloc[::-1]
    with pytest.raises(ValueError):
        kalite.olcek_bayraklari(d)


def _tablo(satir):
    return pd.DataFrame(satir, columns=["ticker", "tarih"])


def test_eksik_gunler():
    # 5 gün, işlem günü eşiği 2 hisse. B 3. günü kaçırmış; C 3. günden itibaren var.
    gunler = pd.bdate_range("2020-01-06", periods=5)
    satir = [("A", g) for g in gunler]
    satir += [("B", g) for k, g in enumerate(gunler) if k != 2]
    satir += [("C", g) for g in gunler[2:]]
    e = kalite.eksik_gunler(_tablo(satir), min_hisse=2).set_index("ticker")
    assert e.loc["A", "eksik_gun"] == 0
    assert e.loc["B", "eksik_gun"] == 1 and e.loc["B", "ilk_eksik"] == gunler[2] and e.loc["B", "son_eksik"] == gunler[2]
    assert e.loc["B", "eksik_yuzde"] == 20.0
    assert e.loc["C", "beklenen_gun"] == 3 and e.loc["C", "eksik_gun"] == 0   # kendi ilk-son aralığına bakılır


def test_az_hissenin_oldugu_gun_islem_gunu_sayilmaz():
    # 3. günde yalnızca A kayıtlı (eşik 2): o gün işlem günü değil, B'nin eksiği sayılmaz
    gunler = pd.bdate_range("2020-01-06", periods=5)
    satir = [("A", g) for g in gunler]
    satir += [("B", g) for k, g in enumerate(gunler) if k != 2]
    e = kalite.eksik_gunler(_tablo(satir), min_hisse=2).set_index("ticker")
    assert e.loc["B", "eksik_gun"] == 0
    assert e.loc["B", "beklenen_gun"] == 4
