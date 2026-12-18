"""Cross-asset regime indicators for the market monitor, computed from daily closes.

Nothing here is a forecast: these are the gauges a risk desk looks at first each morning (implied volatility
against its own history, the shape of the Treasury curve, whether bonds are still hedging stocks, and how far
each asset sits below its peak), plus the calendar of the data releases that tend to move them.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import numpy as np
import pandas as pd

CURVE = {"3M": "^IRX", "5Y": "^FVX", "10Y": "^TNX", "30Y": "^TYX"}  # Treasury yields quoted by Cboe, in percent
DRAWDOWN_ASSETS = {"SPY": "S&P 500 (SPY)", "QQQ": "Nasdaq-100 (QQQ)", "TLT": "Long Treasuries (TLT)", "GLD": "Gold (GLD)"}


def vix_zscore(daily: pd.DataFrame, window: int = 252) -> pd.Series:
    """How many standard deviations the VIX sits from its own one-year average."""
    v = daily["^VIX"].dropna()
    return ((v - v.rolling(window, min_periods=120).mean()) / v.rolling(window, min_periods=120).std()).dropna()


def curve_snapshots(daily: pd.DataFrame) -> pd.DataFrame:
    """Treasury yields today, about one month ago and about one year ago (columns), by tenor (rows)."""
    y = daily[list(CURVE.values())].dropna()
    last = y.index[-1]
    rows = {}
    for label, ago in [("Today", 0), ("1 month ago", 30), ("1 year ago", 365)]:
        when = y.index[y.index <= last - pd.Timedelta(days=ago)][-1]
        rows[f"{label} ({when:%d %b %Y})"] = y.loc[when].to_numpy()
    return pd.DataFrame(rows, index=list(CURVE))


def term_spread(daily: pd.DataFrame) -> pd.Series:
    """10-year minus 3-month Treasury yield, in percentage points. Below zero the curve is inverted."""
    return (daily["^TNX"] - daily["^IRX"]).dropna()


def stock_bond_correlation(daily: pd.DataFrame, window: int = 63) -> pd.Series:
    """Rolling correlation of daily returns of SPY and TLT over about three months.
    Negative means Treasuries have been offsetting equity losses; positive means they fall together."""
    r = np.log(daily[["SPY", "TLT"]].dropna()).diff()
    return r["SPY"].rolling(window).corr(r["TLT"]).dropna()


def drawdowns(daily: pd.DataFrame) -> pd.DataFrame:
    """Distance of each asset below its running peak over the period shown, in percent."""
    px = daily[list(DRAWDOWN_ASSETS)].dropna()
    return 100 * (px / px.cummax() - 1)


def regime_readout(daily: pd.DataFrame) -> dict:
    """The latest value of each gauge, for the summary sentences and the PDF."""
    z, ts, corr, dd = vix_zscore(daily), term_spread(daily), stock_bond_correlation(daily), drawdowns(daily)
    return {"date": daily.index[-1], "vix": float(daily["^VIX"].dropna().iloc[-1]), "vix_z": float(z.iloc[-1]),
            "spread": float(ts.iloc[-1]), "spread_1y": float(ts.iloc[-min(252, len(ts))]), "corr": float(corr.iloc[-1]),
            "dd": {k: float(dd[k].iloc[-1]) for k in DRAWDOWN_ASSETS}}


def describe(r: dict) -> list[str]:
    """Plain sentences from the readout. They describe the gauges; they do not say what to trade."""
    if abs(r["vix_z"]) < 0.25:
        vix_text = f"The VIX is {r['vix']:.1f}, close to its one-year average."
    else:
        side = "above" if r["vix_z"] > 0 else "below"
        vix_text = f"The VIX is {r['vix']:.1f}, {abs(r['vix_z']):.1f} standard deviations {side} its one-year average."
    shape = "inverted" if r["spread"] < 0 else "upward sloping"
    hedge = ("Treasuries have been offsetting equity moves" if r["corr"] < -0.2 else
             "stocks and Treasuries have been moving together, so bonds have not been a hedge" if r["corr"] > 0.2 else
             "stocks and Treasuries have moved largely independently")
    worst = min(r["dd"], key=r["dd"].get)
    return [vix_text,
            f"The 10-year minus 3-month Treasury spread is {r['spread']:+.2f} pp, so the curve is {shape} "
            f"(it was {r['spread_1y']:+.2f} pp a year ago).",
            f"Over the last three months {hedge} (correlation {r['corr']:+.2f}).",
            f"{DRAWDOWN_ASSETS[worst]} is the furthest below its two-year peak, at {r['dd'][worst]:.1f}%."]


# --- Release calendar -------------------------------------------------------------------------
def load_calendar(path: Path) -> pd.DataFrame:
    """Scheduled U.S. releases from the agencies' own published schedules (see the JSON file for sources)."""
    raw = json.loads(Path(path).read_text())
    df = pd.DataFrame(raw["events"])
    df["date"] = pd.to_datetime(df["date"]).dt.date
    df = df.sort_values(["date", "time_et"]).reset_index(drop=True)
    df.attrs["retrieved"] = raw.get("retrieved", "")
    return df


def upcoming(cal: pd.DataFrame, today: dt.date, days: int = 14, minimum: int = 5) -> pd.DataFrame:
    """Releases in the next `days` days; if the window is quiet, the next `minimum` releases instead."""
    future = cal[cal["date"] >= today]
    window = future[future["date"] <= today + dt.timedelta(days=days)]
    return window if len(window) >= minimum else future.head(minimum)
