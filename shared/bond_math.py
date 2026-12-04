"""Bond pricing used by the Multi-Currency Bond Portfolio page.

The functions mirror the valuation notebook of the portfolio, so prices match its reference table for the same inputs.
Rates are in percent, continuously compounded zero rates on a fixed tenor grid.
"""
from __future__ import annotations

import numpy as np


def zinterp(grid: np.ndarray, curve: np.ndarray, t: np.ndarray) -> np.ndarray:
    return np.interp(t, grid, curve) / 100


def fixed_cashflows(bond: dict) -> tuple[np.ndarray, np.ndarray]:
    t = np.arange(bond["maturity"], 0, -1 / bond["freq"])[::-1]
    cf = np.full(len(t), bond["coupon"] / bond["freq"])
    cf[-1] += 100
    return t, cf


def mbs_cashflows(bond: dict, mortgage_rate: float) -> tuple[np.ndarray, np.ndarray, float]:
    """Level-pay pool with a refinancing S-curve: CPR = 6% + 40% / (1 + exp(-2 (note rate - mortgage rate - 0.75)))."""
    n = int(round(bond["wam"] * 12))
    r = bond["note_rate"] / 1200
    incentive = bond["note_rate"] - mortgage_rate
    cpr = 0.06 + 0.40 / (1 + np.exp(-2.0 * (incentive - 0.75)))
    smm = 1 - (1 - cpr) ** (1 / 12)
    bal, t, cf = 100.0, [], []
    for k in range(1, n + 1):
        pay = bal * r / (1 - (1 + r) ** -(n - k + 1))
        interest = bal * bond["coupon"] / 1200
        sched = pay - bal * r
        prepay = (bal - sched) * smm
        cf.append(interest + sched + prepay)
        t.append(k / 12)
        bal -= sched + prepay
        if bal < 1e-6:
            break
    return np.array(t), np.array(cf), float(cpr)


def price(bond: dict, grid: np.ndarray, curve: np.ndarray, mortgage_rate: float | None = None) -> float:
    """Dirty price per 100 of face value."""
    s = bond.get("spread_bp", 0.0) / 1e4
    if bond["kind"] == "frn":
        tau = 1 / bond["freq"]
        return float((100 + (bond["fixed_rate"] + bond["margin"]) * tau) * np.exp(-(zinterp(grid, curve, tau) + s) * tau))
    if bond["kind"] == "mbs":
        t, cf, _ = mbs_cashflows(bond, mortgage_rate)
    else:
        t, cf = fixed_cashflows(bond)
    return float(np.sum(cf * np.exp(-(zinterp(grid, curve, t) + s) * t)))


def portfolio_values(state: dict, curves: dict, fx: dict, mortgage_rate: float) -> np.ndarray:
    """Market value of every bond in USD millions."""
    grid = np.asarray(state["grid"])
    out = []
    for b in state["bonds"]:
        p = price(b, grid, np.asarray(curves[b["ccy"]]), mortgage_rate if b["kind"] == "mbs" else None)
        out.append(p / 100 * b["notional"] * fx[b["ccy"]])
    return np.array(out)


def shocked_curve(grid: np.ndarray, curve: np.ndarray, parallel_bp: float, twist_bp: float) -> np.ndarray:
    """Parallel shift plus a twist that pivots around 5 years: −twist at 0, +twist at 30 years, linear in between."""
    w = np.clip((np.asarray(grid) - 5) / 25, -0.2, 1.0)
    return np.asarray(curve) + (parallel_bp + twist_bp * w) / 100


def key_bump(grid: np.ndarray, keys: list[int], k: int) -> np.ndarray:
    i = keys.index(k)
    left = keys[i - 1] if i > 0 else 0
    right = keys[i + 1] if i < len(keys) - 1 else None
    w = np.zeros(len(grid))
    for j, t in enumerate(grid):
        if t <= k:
            w[j] = 1.0 if i == 0 else max(0.0, (t - left) / (k - left))
        else:
            w[j] = 1.0 if right is None else max(0.0, (right - t) / (right - k))
    return w


def key_rate_dv01(state: dict, curves: dict, fx: dict, mortgage_rate: float) -> dict:
    """USD thousands lost per 1 bp rise at each key rate, by currency."""
    grid, keys = np.asarray(state["grid"]), state["key_rates"]
    beta = state["mortgage_beta"]
    out = {}
    for b in state["bonds"]:
        c = np.asarray(curves[b["ccy"]])
        row = out.setdefault(b["ccy"], np.zeros(len(keys)))
        for i, k in enumerate(keys):
            w = key_bump(grid, keys, k)
            ms = beta * 0.01 * w[list(grid).index(10)] if b["kind"] == "mbs" else 0.0
            m = mortgage_rate if b["kind"] == "mbs" else None
            pu = price(b, grid, c + 0.01 * w, (m + ms) if m is not None else None)
            pd_ = price(b, grid, c - 0.01 * w, (m - ms) if m is not None else None)
            row[i] += -(pu - pd_) / 2 / 100 * b["notional"] * fx[b["ccy"]] * 1e3
    return out


def historical_pnl(state: dict, curves: dict, fx: dict, mortgage_rate: float, changes, window: int) -> np.ndarray:
    """Full-revaluation P&L (USD millions) of the portfolio under the last `window` daily curve and FX changes."""
    grid = state["grid"]
    v0 = portfolio_values(state, curves, fx, mortgage_rate)
    ccys = list(curves)
    hist = changes.iloc[-window:]
    pnl = np.zeros(len(hist))
    for i, (_, row) in enumerate(hist.iterrows()):
        cv = {c: np.asarray(curves[c]) + np.array([row[f"{c}|{t}"] for t in grid]) for c in ccys}
        fxs = {c: fx[c] * (np.exp(row[f"FX|{c}"]) if c != "USD" else 1.0) for c in ccys}
        m = mortgage_rate + state["mortgage_beta"] * row[f"USD|{10.0}"]
        pnl[i] = (portfolio_values(state, cv, fxs, m) - v0).sum()
    return pnl
