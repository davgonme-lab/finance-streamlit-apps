"""Value-at-Risk and Expected Shortfall for a multi-asset portfolio, and the backtests a validator would run on them.

Four forecasting methods, all one day ahead and estimated on a rolling window of past returns:
historical simulation, EWMA with normal and Student-t shocks (RiskMetrics, lambda 0.94), and filtered historical
simulation, which rescales past returns by their EWMA volatility (Hull and White, 1998).
Backtests: Kupiec's proportion of failures, Christoffersen's independence and conditional coverage, the Basel
traffic light on the last 250 days, and the Acerbi-Szekely Z2 test for Expected Shortfall.
"""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view
from scipy import stats

ETFS = {"SPY": "U.S. large caps", "IWM": "U.S. small caps", "EFA": "International equities", "TLT": "Long Treasuries",
        "IEF": "7-10y Treasuries", "LQD": "Investment-grade credit", "HYG": "High-yield credit", "GLD": "Gold"}
DEFAULT_WEIGHTS = {"SPY": 0.30, "IWM": 0.10, "EFA": 0.10, "TLT": 0.15, "IEF": 0.10, "LQD": 0.10, "HYG": 0.10, "GLD": 0.05}
METHODS = ["Historical sim", "EWMA normal", "EWMA t", "Filtered HS"]
LAMBDA, NU = 0.94, 5
# Basel plus factor added to the multiplier of 3, by number of exceptions in 250 days (yellow zone)
PLUS_FACTOR = {5: 0.40, 6: 0.50, 7: 0.65, 8: 0.75, 9: 0.85}


# --- Data ---------------------------------------------------------------------------------------
SNAPSHOT = Path(__file__).resolve().parents[1] / "data" / "var_es" / "etf_prices.parquet"


def load_prices(use_saved: bool = False) -> tuple[pd.DataFrame, bool, str]:
    """Daily adjusted closes since 2007 from Yahoo Finance, or the saved snapshot if Yahoo does not answer.
    VAR_DEMO=1 forces the snapshot (the tests use it)."""
    saved = pd.read_parquet(SNAPSHOT)
    if use_saved or os.environ.get("VAR_DEMO", "") == "1":
        return saved, False, "Showing saved data."
    try:
        import yfinance as yf

        px = yf.download(list(ETFS), start="2007-01-01", auto_adjust=True, progress=False)["Close"]
        px.index = pd.DatetimeIndex(px.index).tz_localize(None)
        px = px[list(ETFS)]
        px = px[px.index < pd.Timestamp.today().normalize()]  # completed sessions only
        if len(px) < len(saved) - 5:
            raise ValueError("shorter history than the saved snapshot")
        return px, True, ""
    except Exception as err:
        return saved, False, f"Yahoo Finance did not answer ({type(err).__name__}); showing saved data to {saved.index[-1]:%d %b %Y}."


def clean_prices(prices: pd.DataFrame) -> pd.DataFrame:
    """Replace one-day bad prints that reverse the next day. A move shared by three or more assets is treated as real
    (12-13 March 2020, for example), not as a bad print."""
    prices = prices.dropna(how="all").ffill(limit=3)
    r = np.log(prices).diff()
    scale = r.abs().rolling(120, min_periods=40).median().shift() / 0.6745
    spike = (r.abs() > 10 * scale) & ((r + r.shift(-1)).abs() < 0.25 * r.abs())
    market_wide = (r.abs() > 4 * scale).sum(axis=1) >= 3
    spike = spike & ~market_wide.to_numpy()[:, None]
    return prices.mask(spike).interpolate(limit_area="inside")


def portfolio_returns(prices: pd.DataFrame, weights: dict) -> pd.Series:
    """Daily return of a portfolio rebalanced to fixed weights (simple returns, decimal)."""
    log_r = np.log(prices).diff().dropna()
    w = pd.Series(weights, dtype=float).reindex(log_r.columns).fillna(0.0)
    return (np.expm1(log_r) @ w).rename("portfolio")


# --- Forecasts -------------------------------------------------------------------------------------
def _tail(windows: np.ndarray, q: float) -> tuple[np.ndarray, np.ndarray]:
    """Row-wise VaR (as a positive loss) and the average loss beyond it."""
    v = np.quantile(windows, q, axis=1)
    below = windows <= v[:, None]
    es = (windows * below).sum(axis=1) / below.sum(axis=1)
    return -v, -es


def ewma_sigma(r: np.ndarray, window: int, lam: float = LAMBDA) -> np.ndarray:
    """One-day-ahead EWMA volatility for every day; the first value is the sample variance of the first window."""
    s2 = np.empty(len(r))
    s2[0] = r[:window].var()
    for t in range(1, len(r)):
        s2[t] = lam * s2[t - 1] + (1 - lam) * r[t - 1] ** 2
    return np.sqrt(s2)


def forecasts(port: pd.Series, window: int = 500, var_q: float = 0.01, es_q: float = 0.025,
              methods: list[str] | None = None) -> dict[str, pd.DataFrame]:
    """VaR at var_q, VaR at es_q and ES at es_q for each day after the first `window` days (positive numbers, decimal)."""
    methods = methods or METHODS
    r = port.to_numpy()
    idx = port.index[window:]
    out = {}
    past = sliding_window_view(r[:-1], window)  # row k holds the `window` returns before day window + k
    sig = ewma_sigma(r, window)
    if "Historical sim" in methods:
        v, _ = _tail(past, var_q)
        v2, es = _tail(past, es_q)
        out["Historical sim"] = pd.DataFrame({"VaR": v, "VaR_es": v2, "ES": es}, index=idx)
    s = sig[window:]
    if "EWMA normal" in methods:
        z, z2 = stats.norm.ppf(var_q), stats.norm.ppf(es_q)
        out["EWMA normal"] = pd.DataFrame({"VaR": -z * s, "VaR_es": -z2 * s, "ES": s * stats.norm.pdf(z2) / es_q}, index=idx)
    if "EWMA t" in methods:
        k = np.sqrt((NU - 2) / NU)  # unit-variance Student-t
        t1, t2 = stats.t.ppf(var_q, NU), stats.t.ppf(es_q, NU)
        es_mult = k * stats.t.pdf(t2, NU) / es_q * (NU + t2 ** 2) / (NU - 1)
        out["EWMA t"] = pd.DataFrame({"VaR": -t1 * k * s, "VaR_es": -t2 * k * s, "ES": es_mult * s}, index=idx)
    if "Filtered HS" in methods:
        zres = r / sig  # standardised returns
        zpast = sliding_window_view(zres[:-1], window)
        v, _ = _tail(zpast, var_q)
        v2, es = _tail(zpast, es_q)
        out["Filtered HS"] = pd.DataFrame({"VaR": v * s, "VaR_es": v2 * s, "ES": es * s}, index=idx)
    return out


def stressed_var(port: pd.Series, var_q: float = 0.01, es_q: float = 0.025, length: int = 250) -> dict:
    """Historical-simulation VaR and ES on the worst 250-day period in the sample (Basel 2.5 stressed VaR)."""
    r = port.to_numpy()
    windows = sliding_window_view(r, length)
    v, _ = _tail(windows, var_q)
    k = int(np.argmax(v))
    _, es = _tail(windows[k:k + 1], es_q)
    return {"VaR": float(v[k]), "ES": float(es[0]), "start": port.index[k], "end": port.index[k + length - 1]}


# --- Backtests -------------------------------------------------------------------------------------
def kupiec(x: int, n: int, p: float) -> tuple[float, float]:
    """Proportion-of-failures likelihood ratio: are there as many exceptions as the confidence level implies?"""
    if x == 0:
        lr = -2 * n * np.log(1 - p)
    else:
        ph = x / n
        lr = -2 * ((n - x) * np.log(1 - p) + x * np.log(p) - (n - x) * np.log(1 - ph) - x * np.log(ph))
    return float(lr), float(1 - stats.chi2.cdf(lr, 1))


def christoffersen(hits: np.ndarray) -> tuple[float, float]:
    """Independence likelihood ratio: does an exception today make one tomorrow more likely?"""
    h = hits.astype(int)
    n00 = np.sum((h[:-1] == 0) & (h[1:] == 0)); n01 = np.sum((h[:-1] == 0) & (h[1:] == 1))
    n10 = np.sum((h[:-1] == 1) & (h[1:] == 0)); n11 = np.sum((h[:-1] == 1) & (h[1:] == 1))
    p01, p11 = n01 / max(n00 + n01, 1), n11 / max(n10 + n11, 1)
    p = (n01 + n11) / max(n00 + n01 + n10 + n11, 1)

    def ll(q, a, b):
        return (a * np.log(1 - q) if a else 0) + (b * np.log(q) if b and q > 0 else 0)

    lr = -2 * (ll(p, n00 + n10, n01 + n11) - ll(p01, n00, n01) - ll(p11, n10, n11))
    return float(lr), float(1 - stats.chi2.cdf(lr, 1))


def basel_zone(exceptions_250: float) -> str:
    return "green" if exceptions_250 <= 4 else ("yellow" if exceptions_250 <= 9 else "red")


def backtest(realised: pd.Series, f: pd.DataFrame, var_q: float = 0.01, es_q: float = 0.025) -> dict:
    """Every test for one method. realised and f must share the same dates."""
    hits = (realised < -f["VaR"]).to_numpy()
    x, n = int(hits.sum()), len(hits)
    lr_pof, p_pof = kupiec(x, n, var_q)
    lr_ind, p_ind = christoffersen(hits)
    rolling = pd.Series(hits, index=f.index).rolling(250).sum()
    last = float(rolling.iloc[-1]) if rolling.notna().any() else np.nan
    zones = rolling.dropna().map(basel_zone).value_counts(normalize=True)
    hits_es = (realised < -f["VaR_es"]).to_numpy()
    z2 = float(np.sum(realised.to_numpy() * hits_es / (n * es_q * f["ES"].to_numpy())) + 1)
    return {"exceptions": x, "expected": n * var_q, "rate": x / n, "kupiec_p": p_pof, "christoffersen_p": p_ind,
            "cc_p": float(1 - stats.chi2.cdf(lr_pof + lr_ind, 2)), "exceptions_250": last, "zone": basel_zone(last),
            "plus_factor": 1.0 if last >= 10 else PLUS_FACTOR.get(int(last), 0.0), "pct_green": float(zones.get("green", 0)),
            "pct_red": float(zones.get("red", 0)), "z2": z2, "z2_verdict": "pass" if z2 > -0.70 else ("warning" if z2 > -1.8 else "reject"),
            "rolling": rolling, "hits": pd.Series(hits, index=f.index)}
