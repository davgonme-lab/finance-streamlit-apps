"""Market data for the monitor: live from Yahoo Finance when it answers, saved bars when it does not.

Yahoo is free but not guaranteed. Shared cloud servers in particular get rate-limited, so every loader here
falls back to the snapshot in data/market_monitor/ and says so, instead of failing the page.
Set MONITOR_DEMO=1 to force the saved data (the tests do this so they never depend on the network).
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "data" / "market_monitor"
COLUMNS = ["Open", "High", "Low", "Close", "Volume"]
HOURLY_TICKERS = ["SPY", "QQQ", "IWM", "AAPL", "NVDA", "TSLA", "GC=F", "CL=F", "EURUSD=X", "BTC-USD"]
# Daily series behind the regime tab: equity and bond ETFs, gold, the VIX and VXN, and Cboe Treasury yield indices.
DAILY_TICKERS = ["SPY", "QQQ", "TLT", "GLD", "^VIX", "^VXN", "^IRX", "^FVX", "^TNX", "^TYX"]


@dataclass
class Bars:
    frame: pd.DataFrame
    live: bool          # False when the saved snapshot was used
    note: str = ""      # why the snapshot was used, shown to the user


def demo_forced() -> bool:
    return os.environ.get("MONITOR_DEMO", "") == "1"


def saved_hourly(ticker: str) -> pd.DataFrame:
    d = pd.read_parquet(DEMO / "demo_hourly.parquet")
    d = d[d["ticker"] == ticker].set_index("time").sort_index()[COLUMNS]
    d.index = pd.DatetimeIndex(d.index)
    return d


def saved_daily() -> pd.DataFrame:
    d = pd.read_parquet(DEMO / "demo_daily.parquet")
    d.index = pd.DatetimeIndex(d.index)
    return d


def hourly(ticker: str, days: int = 60, use_saved: bool = False) -> Bars:
    """The last `days` days of hourly bars for one instrument."""
    if use_saved or demo_forced():
        return Bars(saved_hourly(ticker), False, "Showing saved data.")
    try:
        import yfinance as yf

        h = yf.Ticker(ticker).history(period=f"{days}d", interval="60m", auto_adjust=True)[COLUMNS].dropna(subset=["Close"])
        if len(h) < 150:
            raise ValueError(f"only {len(h)} bars returned")
        h.index = h.index.tz_localize(None)
        return Bars(h, True)
    except Exception as err:  # network down, rate limit, empty answer: all end in the same fallback
        return Bars(saved_hourly(ticker), False, f"Yahoo Finance did not answer ({type(err).__name__}); showing saved data.")


def daily(tickers: list[str], use_saved: bool = False) -> tuple[pd.DataFrame, bool, str]:
    """Two years of daily closes for the regime tab, or the saved snapshot."""
    if use_saved or demo_forced():
        return saved_daily(), False, "Showing saved data."
    try:
        import yfinance as yf

        raw = yf.download(tickers, period="2y", interval="1d", auto_adjust=True, progress=False)["Close"]
        raw.index = pd.DatetimeIndex(raw.index).tz_localize(None).normalize()
        if raw.dropna(how="all").shape[0] < 300:
            raise ValueError("short history returned")
        return raw[tickers], True, ""
    except Exception as err:
        return saved_daily(), False, f"Yahoo Finance did not answer ({type(err).__name__}); showing saved data."
