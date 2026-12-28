"""VaR/ES engine: the backtests on known inputs and the forecasts' basic properties."""
import numpy as np
import pandas as pd
import pytest

from shared.var_es import METHODS, backtest, basel_zone, christoffersen, forecasts, kupiec


def test_kupiec_is_neutral_at_the_expected_rate():
    lr, p = kupiec(10, 1000, 0.01)
    assert lr == pytest.approx(0.0) and p == pytest.approx(1.0)
    assert kupiec(30, 1000, 0.01)[1] < 0.001


def test_christoffersen_flags_clustered_exceptions():
    spread = np.zeros(1000, bool); spread[::100] = True
    clustered = np.zeros(1000, bool); clustered[500:510] = True
    assert christoffersen(spread)[1] > christoffersen(clustered)[1]
    assert christoffersen(clustered)[1] < 0.001


def test_basel_zones():
    assert [basel_zone(x) for x in (0, 4, 5, 9, 10)] == ["green", "green", "yellow", "yellow", "red"]


def test_forecasts_on_normal_returns():
    rng = np.random.default_rng(0)
    port = pd.Series(rng.normal(0, 0.01, 3000), index=pd.bdate_range("2010-01-01", periods=3000))
    f = forecasts(port, window=500)
    for m in METHODS:
        assert (f[m]["ES"] >= f[m]["VaR_es"]).all()
        assert 0.018 < f[m]["VaR"].median() < 0.028  # 2.33 sigma of 1%
        real = port.loc[f[m].index]
        assert 0.005 < backtest(real, f[m])["rate"] < 0.02
