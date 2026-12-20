"""Saved data load without the network, and the features never produce infinities."""
import numpy as np

from shared.market_data import DAILY_TICKERS, hourly, saved_daily, saved_hourly
from shared.market_features import FEATURES, make_features


def test_saved_snapshot_is_used_when_asked(monkeypatch):
    monkeypatch.setenv("MONITOR_DEMO", "1")
    b = hourly("SPY")
    assert not b.live and len(b.frame) > 150


def test_saved_daily_has_every_regime_series():
    d = saved_daily()
    assert set(DAILY_TICKERS) <= set(d.columns) and len(d) > 400


def test_features_are_finite():
    f = make_features(saved_hourly("BTC-USD")).dropna(subset=FEATURES)
    assert np.isfinite(f[FEATURES].to_numpy()).all()
