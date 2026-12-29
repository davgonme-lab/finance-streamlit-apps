"""On the saved prices, the engine reproduces the source notebook's daily VaR and its backtest scorecard."""
from pathlib import Path

import pandas as pd

from shared.var_es import DEFAULT_WEIGHTS, backtest, clean_prices, forecasts, portfolio_returns, stressed_var

DATA = Path(__file__).resolve().parents[1] / "data" / "var_es"


def notebook_sample():
    ref = pd.read_csv(DATA / "reference_var99.csv", index_col=0, parse_dates=True)
    px = pd.read_parquet(DATA / "etf_prices.parquet")
    port = portfolio_returns(clean_prices(px[px.index <= ref.index.max()]), DEFAULT_WEIGHTS)
    return ref, port


def test_daily_var_matches_notebook():
    ref, port = notebook_sample()
    f = forecasts(port)
    for m in ref.columns:
        assert (f[m]["VaR"].reindex(ref.index) - ref[m]).abs().max() < 1e-5  # Yahoo revises adjusted prices slightly


def test_scorecard_matches_notebook():
    ref, port = notebook_sample()
    sc = pd.read_csv(DATA / "reference_scorecard.csv", index_col=0)
    f = forecasts(port)
    real = port.loc[f["Historical sim"].index]
    for m in ["Historical sim", "EWMA normal", "EWMA t"]:
        b = backtest(real, f[m])
        assert b["exceptions"] == sc.loc[m, "exceptions"]
        assert abs(b["z2"] - sc.loc[m, "ES Z2"]) < 1e-3
    assert abs(stressed_var(port)["VaR"] - 0.045826) < 1e-5
