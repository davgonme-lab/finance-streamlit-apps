"""Train the market monitor's models and write everything the app needs.

Run from the repository root (training needs the extra packages in requirements-train.txt):

    pip install -r requirements-train.txt
    python train/market_monitor/train.py

What it does:
1. Downloads two years of hourly bars for ten instruments from Yahoo Finance, plus daily series used by the
   market-regime tab (cached in train/market_monitor/.cache for a day).
2. Splits by time: the first 70% of hours for training, the rest for testing, with a two-day gap so that no
   six-bar target straddles the cut.
3. Fits the volatility models (HAR, LightGBM, an LSTM in PyTorch), a direction classifier and two quantile
   models for the 80% price range, and scores them on the test period.
4. Compares the model's 80% range with the range implied by the VIX (SPY) and VXN (QQQ).
5. Refits on all the data and saves: LightGBM boosters as text, HAR coefficients as JSON, the LSTM as ONNX
   (normalisation included) with a small reference file for the parity test, and meta.json with the scores.
6. Saves the last 60 days of bars and two years of daily data as the app's offline demo data.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
import time
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
import torch
import yfinance as yf
from numpy.lib.stride_tricks import sliding_window_view
from sklearn.linear_model import LinearRegression
from sklearn.metrics import brier_score_loss, r2_score, roc_auc_score
from torch import nn

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from shared.market_features import FEATURES, H, HAR, SEQ, SEQ_COLS, context_block, make_features, make_targets, sequence_block  # noqa: E402
from shared.market_data import DAILY_TICKERS, HOURLY_TICKERS  # noqa: E402

TICKERS = HOURLY_TICKERS
TEST_SHARE, SEED = 0.30, 42
MODELS = ROOT / "models" / "market_monitor"
DEMO = ROOT / "data" / "market_monitor"
CACHE = Path(__file__).resolve().parent / ".cache"
BARS_PER_DAY = 7  # regular-session hourly bars of a U.S. stock or ETF on Yahoo (9:30 to 15:30)
rng = np.random.default_rng(SEED)
torch.manual_seed(SEED)


# --- 1. Data ------------------------------------------------------------------------------------
def cached(name: str, fetch, max_age_hours: float = 24) -> pd.DataFrame:
    CACHE.mkdir(exist_ok=True)
    path = CACHE / f"{name}.parquet"
    if path.exists() and (time.time() - path.stat().st_mtime) / 3600 < max_age_hours:
        return pd.read_parquet(path)
    frame = fetch()
    frame.to_parquet(path)
    return frame


def hourly_bars() -> pd.DataFrame:
    out = []
    for t in TICKERS:
        h = yf.Ticker(t).history(period="730d", interval="60m", auto_adjust=True)[["Open", "High", "Low", "Close", "Volume"]]
        h = h.dropna(subset=["Close"])
        h.index = h.index.tz_localize(None)
        out.append(h.rename_axis("time").reset_index().assign(ticker=t))
    return pd.concat(out, ignore_index=True)


def daily_series() -> pd.DataFrame:
    frames = {}
    for t in DAILY_TICKERS:
        d = yf.Ticker(t).history(period="5y", interval="1d", auto_adjust=True)["Close"]
        d.index = d.index.tz_localize(None).normalize()
        frames[t] = d
    return pd.DataFrame(frames).sort_index()


BARS = cached("hourly_bars", hourly_bars)
DAILY = cached("daily_series", daily_series)
print(f"{len(BARS):,} hourly bars, {BARS['time'].min():%Y-%m-%d} to {BARS['time'].max():%Y-%m-%d}; daily series to {DAILY.index.max():%Y-%m-%d}")

codes = {t: i for i, t in enumerate(sorted(TICKERS))}
frames = []
for t, g in BARS.groupby("ticker"):
    g = g.set_index("time").sort_index()
    frames.append(pd.concat([make_features(g), make_targets(g)], axis=1).assign(ticker=t, tid=codes[t]))
DF = pd.concat(frames).dropna(subset=FEATURES + ["log_rv_fwd", "fwd_ret_z"])

# --- 2. Time split with a purge gap -------------------------------------------------------------
cut = DF.index.sort_values()[int(len(DF) * (1 - TEST_SHARE))]
TR, TE = DF[DF.index < cut - pd.Timedelta(days=2)], DF[DF.index >= cut].copy()
XF = FEATURES + ["tid"]
print(f"train {len(TR):,} rows to {TR.index.max():%Y-%m-%d}, test {len(TE):,} rows from {cut:%Y-%m-%d}")


# --- 3a. HAR and LightGBM -----------------------------------------------------------------------
def qlike(log_pred, log_real):
    """QLIKE loss on variances; lower is better and it punishes under-prediction of volatility more."""
    v, s = np.exp(2 * np.asarray(log_pred)), np.exp(2 * np.asarray(log_real))
    return float(np.mean(s / v - np.log(s / v) - 1))


VOL_PARAMS = dict(n_estimators=600, learning_rate=0.03, num_leaves=63, min_child_samples=200, subsample=0.8, subsample_freq=1,
                  colsample_bytree=0.8, verbose=-1, random_state=SEED)
DIR_PARAMS = dict(n_estimators=300, learning_rate=0.02, num_leaves=15, min_child_samples=500, subsample=0.8, subsample_freq=1,
                  colsample_bytree=0.8, verbose=-1, random_state=SEED)
Q_PARAMS = dict(objective="quantile", n_estimators=400, learning_rate=0.03, num_leaves=31, min_child_samples=300, verbose=-1,
                random_state=SEED)

har = LinearRegression().fit(TR[HAR], TR["log_rv_fwd"])
vol_m = lgb.LGBMRegressor(**VOL_PARAMS).fit(TR[XF], TR["log_rv_fwd"])
dir_m = lgb.LGBMClassifier(**DIR_PARAMS).fit(TR[XF], TR["up"])
q_m = {q: lgb.LGBMRegressor(alpha=q, **Q_PARAMS).fit(TR[XF], TR["fwd_ret_z"]) for q in (0.1, 0.9)}


# --- 3b. LSTM ---------------------------------------------------------------------------------
def sequences(D: pd.DataFrame):
    """Sliding windows of SEQ bars per instrument; each window is labelled with its last bar."""
    S, Cx, y, keys = [], [], [], []
    for t, g in D.groupby("ticker"):
        g = g.sort_index()
        if len(g) <= SEQ:
            continue
        S.append(sliding_window_view(sequence_block(g), (SEQ, SEQ_COLS))[:, 0])
        Cx.append(context_block(g, codes[t], len(codes))[SEQ - 1:])
        y.append(g["log_rv_fwd"].to_numpy("float32")[SEQ - 1:])
        keys.append(g.index[SEQ - 1:].astype(str) + "|" + t)
    return np.concatenate(S), np.concatenate(Cx), np.concatenate(y), np.concatenate(keys)


class VolLSTM(nn.Module):
    """One LSTM layer over the last SEQ bars, joined with hour-of-day and instrument context."""

    def __init__(self, n_ctx: int, hidden: int = 32):
        super().__init__()
        self.lstm = nn.LSTM(SEQ_COLS, hidden, batch_first=True)
        self.head = nn.Sequential(nn.Linear(hidden + n_ctx, 32), nn.ReLU(), nn.Linear(32, 1))

    def forward(self, seq, ctx):
        _, (h, _) = self.lstm(seq)
        return self.head(torch.cat([h[-1], ctx], dim=1)).squeeze(1)


class Standardised(nn.Module):
    """Wraps the network with its input and output scaling, so the exported ONNX file takes raw inputs
    and returns the log of next-six-bar volatility directly."""

    def __init__(self, net, mu, sd, ym, ys):
        super().__init__()
        self.net = net
        self.register_buffer("mu", torch.tensor(mu))
        self.register_buffer("sd", torch.tensor(sd))
        self.ym, self.ys = float(ym), float(ys)

    def forward(self, seq, ctx):
        return self.net((seq - self.mu) / self.sd, ctx) * self.ys + self.ym


def fit_lstm(S, Cx, y, epochs=None, max_epochs=12, patience=2):
    """Trains on standardised data. With epochs=None it holds out the last 10% of the sample to pick the
    number of epochs; otherwise it trains for exactly that many epochs on everything."""
    mu, sd = S.reshape(-1, SEQ_COLS).mean(0), S.reshape(-1, SEQ_COLS).std(0)
    ym, ys = float(y.mean()), float(y.std())
    Sn, yn = (S - mu) / sd, (y - ym) / ys
    n_fit = int(len(y) * 0.9) if epochs is None else len(y)
    net = VolLSTM(Cx.shape[1])
    opt = torch.optim.Adam(net.parameters(), lr=1e-3)
    tS, tC, ty = map(torch.from_numpy, (Sn.astype("float32"), Cx, yn.astype("float32")))
    best, best_ep, best_state, bad = np.inf, 0, None, 0
    for ep in range(1, (epochs or max_epochs) + 1):
        net.train()
        order = torch.from_numpy(rng.permutation(n_fit))
        for i in range(0, n_fit, 512):
            b = order[i:i + 512]
            opt.zero_grad()
            loss = nn.functional.mse_loss(net(tS[b], tC[b]), ty[b])
            loss.backward()
            opt.step()
        if epochs is None:
            net.eval()
            with torch.no_grad():
                val = nn.functional.mse_loss(net(tS[n_fit:], tC[n_fit:]), ty[n_fit:]).item()
            if val < best - 1e-4:
                best, best_ep, best_state, bad = val, ep, {k: v.clone() for k, v in net.state_dict().items()}, 0
            else:
                bad += 1
                if bad >= patience:
                    break
    if best_state is not None:
        net.load_state_dict(best_state)
    return Standardised(net, mu.astype("float32"), sd.astype("float32"), ym, ys).eval(), best_ep or epochs


t0 = time.time()
S_tr, C_tr, y_tr, _ = sequences(TR)
S_te, C_te, y_te, k_te = sequences(TE)
lstm, best_epochs = fit_lstm(S_tr, C_tr, y_tr)
with torch.no_grad():
    p_lstm = lstm(torch.from_numpy(S_te), torch.from_numpy(C_te)).numpy()
print(f"LSTM: {len(y_tr):,} training sequences, best epoch {best_epochs}, {time.time() - t0:.0f}s")

# --- 3c. Out-of-sample scores ------------------------------------------------------------------
key_te = TE.index.astype(str) + "|" + TE["ticker"]
TE["p_har"] = har.predict(TE[HAR])
TE["p_lgbm"] = vol_m.predict(TE[XF])
TE["p_lstm"] = pd.Series(p_lstm, index=k_te).reindex(key_te).to_numpy()
TE["pu"] = dir_m.predict_proba(TE[XF])[:, 1]
TE["q10"] = q_m[0.1].predict(TE[XF]) * TE["scale"]
TE["q90"] = q_m[0.9].predict(TE[XF]) * TE["scale"]
inside = (TE["fwd_ret"] >= TE["q10"]) & (TE["fwd_ret"] <= TE["q90"])

vol_rows = []
for name, col in [("HAR (linear)", "p_har"), ("LightGBM", "p_lgbm"), ("LSTM", "p_lstm"), ("Persistence (last 6 bars)", "log_rv6")]:
    m = TE[col].notna()
    vol_rows.append({"model": name, "r2_log_vol": r2_score(TE.loc[m, "log_rv_fwd"], TE.loc[m, col]),
                     "qlike": qlike(TE.loc[m, col], TE.loc[m, "log_rv_fwd"]), "n": int(m.sum())})
VOL = pd.DataFrame(vol_rows).set_index("model")
base = float(TR["up"].mean())
DIR = pd.DataFrame([{"model": "LightGBM", "auc": roc_auc_score(TE["up"], TE["pu"]), "brier": brier_score_loss(TE["up"], TE["pu"])},
                    {"model": "Base rate", "auc": 0.5, "brier": brier_score_loss(TE["up"], np.full(len(TE), base))}]).set_index("model")
BY = TE.groupby("ticker").apply(lambda g: pd.Series({
    "r2_lgbm": r2_score(g["log_rv_fwd"], g["p_lgbm"]), "r2_har": r2_score(g["log_rv_fwd"], g["p_har"]),
    "r2_lstm": r2_score(g.loc[g["p_lstm"].notna(), "log_rv_fwd"], g.loc[g["p_lstm"].notna(), "p_lstm"]),
    "auc": roc_auc_score(g["up"], g["pu"]) if g["up"].nunique() == 2 else np.nan,
    "range_coverage": ((g["fwd_ret"] >= g["q10"]) & (g["fwd_ret"] <= g["q90"])).mean()}), include_groups=False)


# --- 4. VIX-implied range versus the model's range ---------------------------------------------
def vix_cone(tk: str, vol_index: str) -> dict:
    """80% range of the next six bars implied by yesterday's close of the volatility index, against the model.
    The index quotes annualised 30-day implied volatility; six regular-session bars are 6 / (252 x 7) of a year."""
    g = TE[TE["ticker"] == tk].copy()
    iv = DAILY[vol_index].shift(1).reindex(g.index.normalize(), method="ffill").to_numpy() / 100
    half = 1.2816 * iv * np.sqrt(H / (252 * BARS_PER_DAY))
    vix_in = g["fwd_ret"].abs().to_numpy() <= half
    model_in = (g["fwd_ret"] >= g["q10"]) & (g["fwd_ret"] <= g["q90"])
    return {"instrument": tk, "implied_vol_index": vol_index, "n": int(len(g)),
            "coverage_model": float(model_in.mean()), "coverage_implied": float(vix_in.mean()),
            "width_model_pct": float(100 * (g["q90"] - g["q10"]).median()), "width_implied_pct": float(100 * np.nanmedian(2 * half))}


CONE = pd.DataFrame([vix_cone("SPY", "^VIX"), vix_cone("QQQ", "^VXN")]).set_index("instrument")
print(VOL.round(3), DIR.round(3), CONE.round(3), sep="\n\n")

# --- 5. Refit on everything and save ---------------------------------------------------------
MODELS.mkdir(parents=True, exist_ok=True)
final = {"vol": lgb.LGBMRegressor(**VOL_PARAMS).fit(DF[XF], DF["log_rv_fwd"]),
         "direction": lgb.LGBMClassifier(**DIR_PARAMS).fit(DF[XF], DF["up"]),
         "q10": lgb.LGBMRegressor(alpha=0.1, **Q_PARAMS).fit(DF[XF], DF["fwd_ret_z"]),
         "q90": lgb.LGBMRegressor(alpha=0.9, **Q_PARAMS).fit(DF[XF], DF["fwd_ret_z"])}
for name, m in final.items():
    m.booster_.save_model(str(MODELS / f"{name}.txt"))
har_all = LinearRegression().fit(DF[HAR], DF["log_rv_fwd"])
(MODELS / "har.json").write_text(json.dumps({"features": HAR, "coef": har_all.coef_.tolist(), "intercept": float(har_all.intercept_)}, indent=2))

S_all, C_all, y_all, _ = sequences(DF)
lstm_all, _ = fit_lstm(S_all, C_all, y_all, epochs=best_epochs)
seq_ex, ctx_ex = torch.from_numpy(S_te[:64]), torch.from_numpy(C_te[:64])
torch.onnx.export(lstm_all, (seq_ex, ctx_ex), str(MODELS / "lstm.onnx"), input_names=["seq", "ctx"], output_names=["log_vol"],
                  dynamic_axes={"seq": {0: "batch"}, "ctx": {0: "batch"}, "log_vol": {0: "batch"}}, opset_version=17, dynamo=False)
with torch.no_grad():
    ref = lstm_all(seq_ex, ctx_ex).numpy()
np.savez_compressed(MODELS / "lstm_reference.npz", seq=S_te[:64], ctx=C_te[:64], log_vol=ref)

meta = {"tickers": TICKERS, "ticker_codes": codes, "features": XF, "horizon": H, "seq_len": SEQ, "bars_per_day": BARS_PER_DAY,
        "trained": f"{dt.date.today():%Y-%m-%d}", "data_from": f"{BARS['time'].min():%Y-%m-%d}", "data_to": f"{BARS['time'].max():%Y-%m-%d}",
        "test_from": f"{cut:%Y-%m-%d}", "n_rows": int(len(DF)), "lstm_epochs": int(best_epochs),
        "volatility": VOL.reset_index().to_dict("records"), "direction": DIR.reset_index().to_dict("records"),
        "range_coverage": float(inside.mean()), "by_instrument": BY.reset_index().to_dict("records"),
        "implied_vs_model": CONE.reset_index().to_dict("records")}
(MODELS / "meta.json").write_text(json.dumps(meta, indent=2, default=float))

# --- 6. Offline demo data for the app --------------------------------------------------------
DEMO.mkdir(parents=True, exist_ok=True)
recent = BARS[BARS["time"] >= BARS["time"].max() - pd.Timedelta(days=60)]
recent.to_parquet(DEMO / "demo_hourly.parquet", index=False)
DAILY[DAILY.index >= DAILY.index.max() - pd.Timedelta(days=760)].to_parquet(DEMO / "demo_daily.parquet")
print("Saved:", ", ".join(sorted(p.name for p in MODELS.iterdir())))
