"""Load the monitor's saved models and turn one instrument's bars into forecasts.

LightGBM boosters are read from their text files, the HAR benchmark from three coefficients, and the LSTM
runs through onnxruntime, so the app needs neither PyTorch nor scikit-learn.
"""
from __future__ import annotations

import json
from pathlib import Path

import lightgbm as lgb
import numpy as np
import onnxruntime as ort
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

from shared.market_features import HAR, SEQ, SEQ_COLS, context_block, make_features, sequence_block

MODELS = Path(__file__).resolve().parents[1] / "models" / "market_monitor"


class MonitorModels:
    def __init__(self, folder: Path = MODELS):
        self.meta = json.loads((folder / "meta.json").read_text())
        self.boosters = {k: lgb.Booster(model_file=str(folder / f"{k}.txt")) for k in ("vol", "direction", "q10", "q90")}
        self.har = json.loads((folder / "har.json").read_text())
        self.lstm = ort.InferenceSession(str(folder / "lstm.onnx"), providers=["CPUExecutionProvider"])

    def predict(self, bars: pd.DataFrame, ticker: str) -> pd.DataFrame:
        """One row per bar with enough history: forecasts of the next six bars' volatility (three models),
        the probability of a rise, and the 10% and 90% quantiles of the six-bar log return."""
        f = make_features(bars)
        f["tid"] = self.meta["ticker_codes"][ticker]
        f = f.dropna(subset=self.meta["features"] + ["scale"])
        X = f[self.meta["features"]]
        out = pd.DataFrame(index=f.index)
        out["vol_lgbm"] = np.exp(self.boosters["vol"].predict(X))
        out["vol_har"] = np.exp(self.har["intercept"] + f[HAR].to_numpy() @ np.asarray(self.har["coef"]))
        out["p_up"] = self.boosters["direction"].predict(X)
        out["q10"] = self.boosters["q10"].predict(X) * f["scale"]
        out["q90"] = self.boosters["q90"].predict(X) * f["scale"]
        out["vol_lstm"] = np.nan
        if len(f) >= SEQ:
            seq = np.ascontiguousarray(sliding_window_view(sequence_block(f), (SEQ, SEQ_COLS))[:, 0])
            ctx = context_block(f, self.meta["ticker_codes"][ticker], len(self.meta["ticker_codes"]))[SEQ - 1:]
            log_vol = self.lstm.run(None, {"seq": seq, "ctx": ctx})[0]
            out.iloc[SEQ - 1:, out.columns.get_loc("vol_lstm")] = np.exp(log_vol)
        return out

    def score(self, name: str) -> dict:
        """Out-of-sample scores of one volatility model from meta.json."""
        return next(r for r in self.meta["volatility"] if r["model"] == name)
