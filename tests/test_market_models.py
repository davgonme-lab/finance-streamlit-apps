"""The saved models load, the ONNX LSTM matches the PyTorch network it was exported from, and forecasts look sane."""
import numpy as np
import onnxruntime as ort

from shared.market_data import saved_hourly
from shared.market_models import MODELS, MonitorModels


def test_onnx_lstm_matches_pytorch_reference():
    ref = np.load(MODELS / "lstm_reference.npz")
    sess = ort.InferenceSession(str(MODELS / "lstm.onnx"), providers=["CPUExecutionProvider"])
    out = sess.run(None, {"seq": ref["seq"], "ctx": ref["ctx"]})[0]
    assert np.abs(out - ref["log_vol"]).max() < 1e-5


def test_forecasts_for_every_instrument():
    m = MonitorModels()
    for t in m.meta["tickers"]:
        p = m.predict(saved_hourly(t), t)
        last = p.iloc[-1]
        assert len(p) > 100
        assert 0 < last.vol_lgbm < 0.5 and 0 < last.vol_lstm < 0.5 and 0 < last.vol_har < 0.5
        assert 0 < last.p_up < 1 and last.q10 < 0 < last.q90


def test_reported_scores_beat_the_benchmark():
    m = MonitorModels()
    assert m.score("LightGBM")["r2_log_vol"] > m.score("HAR (linear)")["r2_log_vol"]
    assert 0.7 < m.meta["range_coverage"] < 0.9
