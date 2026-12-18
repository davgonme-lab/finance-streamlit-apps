"""Regime gauges and the release calendar behave as described."""
import datetime as dt
from pathlib import Path

import pandas as pd

from shared.market_data import saved_daily
from shared.market_regime import curve_snapshots, describe, drawdowns, load_calendar, regime_readout, upcoming

CAL = Path(__file__).resolve().parents[1] / "data" / "market_monitor" / "release_calendar.json"


def test_readout_and_sentences():
    r = regime_readout(saved_daily())
    assert 5 < r["vix"] < 90 and -1 <= r["corr"] <= 1
    assert len(describe(r)) == 4


def test_drawdowns_are_never_positive():
    assert (drawdowns(saved_daily()).to_numpy() <= 1e-9).all()


def test_curve_has_three_dates_and_four_tenors():
    assert curve_snapshots(saved_daily()).shape == (4, 3)


def test_calendar_window():
    cal = load_calendar(CAL)
    assert cal["date"].is_monotonic_increasing
    nxt = upcoming(cal, dt.date(2026, 12, 2))
    assert nxt["date"].min() >= dt.date(2026, 12, 2) and "Consumer Price Index" in set(nxt["event"])
    assert len(upcoming(cal, dt.date(2027, 12, 31))) == 0
