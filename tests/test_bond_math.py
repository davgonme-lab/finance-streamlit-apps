"""The pricing engine matches the notebook's reference valuation."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from shared.bond_math import portfolio_values, price

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "bond_portfolio"


def test_prices_match_reference():
    state = json.loads((DATA / "portfolio_state.json").read_text())
    ref = pd.read_csv(DATA / "reference_valuation.csv", index_col=0)
    grid = np.asarray(state["grid"])
    for b in state["bonds"]:
        p = price(b, grid, np.asarray(state["curves"][b["ccy"]]), state["mortgage_rate"] if b["kind"] == "mbs" else None)
        assert abs(p - ref.loc[b["id"], "price"]) < 1e-4
    v = portfolio_values(state, state["curves"], state["fx_usd_per_unit"], state["mortgage_rate"])
    assert abs(v.sum() - ref["value_usd_m"].sum()) < 1e-4
