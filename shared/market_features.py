"""Features and targets for the market monitor, shared by the training script and the app.

Every feature is built from one instrument's hourly bars and only uses information up to the bar it is
attached to. Returns are scaled by their own 120-bar volatility so that Bitcoin and EUR/USD live on the
same scale and one model can serve all ten instruments.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

H = 6  # forecast horizon in hourly bars
FEATURES = [f"ret_lag{k}" for k in range(1, 7)] + ["ret_6", "ret_24", "log_rv6", "log_rv24", "log_rv120", "range_pct",
                                                  "rsi_14", "dist_ma24", "volume_z", "hour", "dow", "gap"]
HAR = ["log_rv6", "log_rv24", "log_rv120"]  # the three volatility horizons of the HAR benchmark


def rsi(close: pd.Series, n: int = 14) -> pd.Series:
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn)


def make_features(df: pd.DataFrame) -> pd.DataFrame:
    """df: hourly bars of one instrument (Open, High, Low, Close, Volume) on a tz-naive DatetimeIndex."""
    c = df["Close"]
    lc = np.log(c)
    r = lc.diff()
    vol120 = r.rolling(120, min_periods=60).std()
    d = pd.DataFrame(index=df.index)
    for k in range(1, 7):
        d[f"ret_lag{k}"] = r.shift(k - 1) / vol120
    d["ret_6"] = lc.diff(6) / vol120 / np.sqrt(6)
    d["ret_24"] = lc.diff(24) / vol120 / np.sqrt(24)
    d["log_rv6"] = np.log(np.sqrt(r.pow(2).rolling(6).sum()) + 1e-6)
    d["log_rv24"] = np.log(np.sqrt(r.pow(2).rolling(24).sum() / 4) + 1e-6)
    d["log_rv120"] = np.log(vol120 * np.sqrt(H) + 1e-6)
    d["range_pct"] = np.log((df["High"] - df["Low"]) / c + 1e-6)
    d["rsi_14"] = rsi(c)
    d["dist_ma24"] = (c / c.rolling(24).mean() - 1) / vol120
    lv = np.log(df["Volume"].replace(0, np.nan))
    d["volume_z"] = ((lv - lv.rolling(120, min_periods=30).mean()) / lv.rolling(120, min_periods=30).std()).fillna(0)
    d["hour"] = df.index.hour
    d["dow"] = df.index.dayofweek
    d["gap"] = (df.index.to_series().diff() > pd.Timedelta(hours=2)).astype(int).values
    d["scale"] = vol120 * np.sqrt(H)  # turns a scaled return forecast back into a log return
    return d.replace([np.inf, -np.inf], np.nan)


def make_targets(df: pd.DataFrame) -> pd.DataFrame:
    """What happens over the next H bars: return, direction, realised volatility (log) and the scaled return."""
    r = np.log(df["Close"]).diff()
    fut = sum(r.shift(-k) for k in range(1, H + 1))
    rv = np.sqrt(sum(r.shift(-k) ** 2 for k in range(1, H + 1)))
    vol120 = r.rolling(120, min_periods=60).std()
    return pd.DataFrame({"fwd_ret": fut, "up": (fut > 0).astype(float).where(fut.notna()), "log_rv_fwd": np.log(rv + 1e-6),
                         "fwd_ret_z": fut / (vol120 * np.sqrt(H))}, index=df.index)


# --- LSTM inputs --------------------------------------------------------------------------------
SEQ = 48  # two trading days of hourly bars for most instruments
SEQ_COLS = 4


def sequence_block(f: pd.DataFrame) -> np.ndarray:
    """The four per-bar inputs of the LSTM, in this order: clipped scaled return, its log size, bar range, 6-bar vol."""
    return np.column_stack([f["ret_lag1"].clip(-8, 8), np.log(f["ret_lag1"].abs() + 1e-3), f["range_pct"], f["log_rv6"]]).astype("float32")


def context_block(f: pd.DataFrame, ticker_code: int, n_tickers: int) -> np.ndarray:
    """Hour of day on the unit circle plus a one-hot instrument code, aligned with each sequence's last bar."""
    one_hot = np.zeros((len(f), n_tickers), dtype="float32")
    one_hot[:, ticker_code] = 1
    hour = f["hour"].to_numpy()
    return np.column_stack([np.sin(2 * np.pi * hour / 24), np.cos(2 * np.pi * hour / 24), one_hot]).astype("float32")
