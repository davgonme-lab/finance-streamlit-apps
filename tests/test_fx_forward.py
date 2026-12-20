"""The forward engine reproduces the notebooks' ladders and the calendars give the right value dates."""
import datetime as dt
import json
from pathlib import Path

import pandas as pd

from shared.fx_forward import CALENDARS, forward, grid_rate, rate_at, spot_date, value_date

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "fx_forwards"


def test_usdcop_ladder_matches_notebook():
    s = json.loads((DATA / "usdcop_state.json").read_text())
    ref = pd.read_csv(DATA / "usdcop_reference_ladder.csv", index_col=0)
    trade = dt.date.fromisoformat(s["valuation_date"])
    sp = spot_date(trade, CALENDARS["USD/COP"])
    for tenor, row in ref.iterrows():
        vd = value_date(trade, int(tenor[:-1]), CALENDARS["USD/COP"])
        assert str(vd) == row["value date"]
        d = (vd - sp).days
        f = forward(s["spot_usdcop"], d, rate_at(s["ibr"], s["ibr_days"], d), rate_at(s["usd"], s["usd_days"], d))
        assert abs(f - row["forward"]) < 1e-6


def test_eurcop_ladder_matches_notebook():
    s = json.loads((DATA / "eurcop_state.json").read_text())
    ref = pd.read_csv(DATA / "eurcop_reference_ladder.csv", index_col=0)
    trade = dt.date.fromisoformat(s["valuation_date"])
    sp = spot_date(trade, CALENDARS["EUR/COP"])
    x = s["spot_usdcop"] * s["spot_eurusd"]
    for tenor, row in ref.iterrows():
        vd = value_date(trade, int(tenor[:-1]), CALENDARS["EUR/COP"])
        assert str(vd) == row["value date"]
        d = (vd - sp).days
        f = forward(x, d, rate_at(s["ibr"], s["ibr_days"], d), grid_rate(s["eur_simple"], d))
        assert abs(f - row["EUR/COP fwd"]) < 1e-6


def test_thanksgiving_moves_the_spot_date():
    assert spot_date(dt.date(2026, 11, 24), CALENDARS["USD/COP"]) == dt.date(2026, 11, 27)
