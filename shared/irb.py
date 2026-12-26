"""Basel IRB capital for single exposures and portfolios (Basel Framework CRE31, with the CRE32 PD floors).

The chain for one exposure: the PD sets an asset correlation R, the correlation and a 99.9% systematic shock turn the
PD into a stressed (conditional) PD, the gap between stressed and expected loss times LGD is the capital rate K,
corporates also get a maturity adjustment, and RWA = 12.5 x K x EAD. Retail classes have no maturity adjustment.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import norm

CONF = 0.999
ASSET_CLASSES = ["Corporate", "SME corporate", "Residential mortgage", "Qualifying revolving retail", "Other retail"]
WHOLESALE = {"Corporate", "SME corporate"}
PD_FLOOR = {"Corporate": 0.0005, "SME corporate": 0.0005, "Residential mortgage": 0.0005,
            "Qualifying revolving retail": 0.0010, "Other retail": 0.0005}  # CRE32: 5 bp, 10 bp for QRRE revolvers
# Standardised-approach risk weights used for the output floor. Simplified: unrated corporates, regulatory retail,
# and a mortgage weight that in the full rules depends on the loan-to-value ratio. They are inputs in the app.
SA_RISK_WEIGHT = {"Corporate": 1.00, "SME corporate": 0.85, "Residential mortgage": 0.35,
                  "Qualifying revolving retail": 0.75, "Other retail": 0.75}
OUTPUT_FLOOR = 0.725


def correlation(asset_class: str, pd_, sales_eur_m=50.0):
    """Asset correlation R by asset class. SMEs get up to 4 points less for annual sales between EUR 5 and 50 million."""
    pd_ = np.asarray(pd_, dtype=float)
    if asset_class in WHOLESALE:
        w = (1 - np.exp(-50 * pd_)) / (1 - np.exp(-50))
        r = 0.12 * w + 0.24 * (1 - w)
        if asset_class == "SME corporate":
            r = r - 0.04 * (1 - (np.clip(sales_eur_m, 5, 50) - 5) / 45)
        return r
    if asset_class == "Residential mortgage":
        return np.full_like(pd_, 0.15)
    if asset_class == "Qualifying revolving retail":
        return np.full_like(pd_, 0.04)
    if asset_class == "Other retail":
        w = (1 - np.exp(-35 * pd_)) / (1 - np.exp(-35))
        return 0.03 * w + 0.16 * (1 - w)
    raise ValueError(f"Unknown asset class: {asset_class}")


def irb(pd_, lgd, asset_class: str = "Corporate", maturity=2.5, sales_eur_m=50.0, conf: float = CONF) -> dict:
    """Every intermediate quantity of the IRB formula per unit of exposure. Works on scalars or arrays."""
    pd_ = np.asarray(pd_, dtype=float)
    lgd = np.asarray(lgd, dtype=float)
    r = correlation(asset_class, pd_, sales_eur_m)
    stressed = norm.cdf((norm.ppf(pd_) + np.sqrt(r) * norm.ppf(conf)) / np.sqrt(1 - r))
    if asset_class in WHOLESALE:
        b = (0.11852 - 0.05478 * np.log(pd_)) ** 2
        ma = (1 + (np.asarray(maturity, dtype=float) - 2.5) * b) / (1 - 1.5 * b)
    else:
        b, ma = np.zeros_like(pd_), np.ones_like(pd_)
    k = lgd * (stressed - pd_) * ma
    return {"R": r, "b": b, "MA": ma, "stressed_PD": stressed, "K": k, "RW": 12.5 * k, "EL_rate": pd_ * lgd}


def worked_steps(pd_: float, lgd: float, ead: float, asset_class: str = "Corporate", maturity: float = 2.5,
                 sales_eur_m: float = 50.0, plain: bool = False) -> pd.DataFrame:
    """The chain for one exposure, one row per step, as shown in the app and the PDF (plain=True avoids symbols that
    standard PDF fonts cannot draw)."""
    e = {k: float(v) for k, v in irb(pd_, lgd, asset_class, maturity, sales_eur_m).items()}
    rows = [("1", "Asset correlation R", f"{e['R']:.4f}", f"{e['R']:.1%}")]
    if asset_class in WHOLESALE:
        rows += [("2", "Maturity slope b", f"{e['b']:.4f}", ""), ("2", f"Maturity adjustment (M = {maturity:g})", f"{e['MA']:.4f}", "")]
    rows += [("3", "Φ⁻¹(PD)", f"{norm.ppf(pd_):.4f}", ""), ("3", "Φ⁻¹(0.999)", f"{norm.ppf(CONF):.4f}", ""),
             ("3", "Stressed PD at 99.9%", f"{e['stressed_PD']:.4f}", f"{e['stressed_PD']:.1%}"),
             ("4", "Unexpected loss rate LGD · (PD₉₉.₉ − PD)", f"{lgd * (e['stressed_PD'] - pd_):.4f}", ""),
             ("4", "Capital requirement K", f"{e['K']:.4f}", f"{e['K']:.2%}"),
             ("5", "Risk weight K × 12.5", f"{e['RW']:.4f}", f"{e['RW']:.1%}"),
             ("5", "RWA", f"{e['RW'] * ead:,.0f}", ""),
             ("5", "Capital at 8% of RWA", f"{e['K'] * ead:,.0f}", ""),
             ("6", "Expected loss", f"{e['EL_rate'] * ead:,.0f}", "")]
    if plain:
        swap = {"Φ⁻¹(PD)": "Inverse normal of PD", "Φ⁻¹(0.999)": "Inverse normal of 0.999",
                "Unexpected loss rate LGD · (PD₉₉.₉ − PD)": "Unexpected loss rate LGD x (stressed PD - PD)"}
        rows = [(a, swap.get(b, b), c, d) for a, b, c, d in rows]
    return pd.DataFrame(rows, columns=["step", "quantity", "value", "as %"])


# --- Portfolios --------------------------------------------------------------------------------------
COLUMNS = {"name": str, "asset_class": str, "pd": float, "lgd": float, "ead": float, "maturity": float, "sales_eur_m": float}


def validate(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Clean an uploaded portfolio. Returns the rows that can be used and a list of plain-language problems."""
    problems = []
    df = df.rename(columns=lambda c: str(c).strip().lower())
    missing = [c for c in ["asset_class", "pd", "lgd", "ead"] if c not in df]
    if missing:
        return pd.DataFrame(columns=list(COLUMNS)), [f"Missing column(s): {', '.join(missing)}. Download the template to see the layout."]
    df = df.copy()
    df["name"] = df["name"].astype(str) if "name" in df else [f"Exposure {i + 1}" for i in range(len(df))]
    for col, default in [("maturity", 2.5), ("sales_eur_m", 50.0)]:  # optional columns: fill gaps with the regulatory defaults
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(default) if col in df else default
    df["maturity"] = df["maturity"].clip(1, 5)
    for c in ["pd", "lgd", "ead"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    if (df["pd"] > 1).any() or (df["lgd"] > 1).any():
        problems.append("PD and LGD above 1 were read as percentages and divided by 100.")
        df.loc[df["pd"] > 1, "pd"] /= 100
        df.loc[df["lgd"] > 1, "lgd"] /= 100
    bad_class = ~df["asset_class"].isin(ASSET_CLASSES)
    bad_num = df[["pd", "lgd", "ead"]].isna().any(axis=1) | (df["pd"] <= 0) | (df["pd"] >= 1) | (df["lgd"] < 0) | (df["ead"] < 0)
    if bad_class.any():
        problems.append(f"{int(bad_class.sum())} row(s) dropped: asset_class must be one of {', '.join(ASSET_CLASSES)}.")
    if (bad_num & ~bad_class).any():
        problems.append(f"{int((bad_num & ~bad_class).sum())} row(s) dropped: PD must be between 0 and 1, LGD and EAD non-negative.")
    return df.loc[~bad_class & ~bad_num, list(COLUMNS)].reset_index(drop=True), problems


def portfolio_capital(df: pd.DataFrame, pd_mult: float = 1.0, lgd_shift: float = 0.0, apply_floor: bool = True,
                      sa_rw: dict | None = None) -> pd.DataFrame:
    """Exposure-level IRB and standardised RWA after an optional PD multiplier and LGD shift (in LGD points)."""
    sa_rw = sa_rw or SA_RISK_WEIGHT
    out = df.copy()
    out["pd_used"] = (out["pd"] * pd_mult).clip(upper=0.9999)
    if apply_floor:
        out["pd_used"] = np.maximum(out["pd_used"], out["asset_class"].map(PD_FLOOR))
    out["lgd_used"] = (out["lgd"] + lgd_shift).clip(0, 1)
    for col in ["R", "K", "RW", "EL_rate"]:
        out[col] = np.nan
    for ac, g in out.groupby("asset_class"):
        e = irb(g["pd_used"].to_numpy(), g["lgd_used"].to_numpy(), ac, g["maturity"].to_numpy(), g["sales_eur_m"].to_numpy())
        for col in ["R", "K", "RW", "EL_rate"]:
            out.loc[g.index, col] = e[col]
    out["rwa"] = out["RW"] * out["ead"]
    out["el"] = out["EL_rate"] * out["ead"]
    out["rwa_sa"] = out["asset_class"].map(sa_rw) * out["ead"]
    return out


def summary(cap: pd.DataFrame) -> dict:
    """Portfolio totals, including whether the 72.5% output floor binds."""
    rwa, sa, ead = cap["rwa"].sum(), cap["rwa_sa"].sum(), cap["ead"].sum()
    floored = max(rwa, OUTPUT_FLOOR * sa)
    return {"ead": ead, "rwa": rwa, "density": rwa / ead, "el": cap["el"].sum(), "capital_8pct": 0.08 * rwa, "rwa_sa": sa,
            "floor": OUTPUT_FLOOR * sa, "rwa_after_floor": floored, "floor_binds": OUTPUT_FLOOR * sa > rwa,
            "avg_pd": float(np.average(cap["pd_used"], weights=cap["ead"])) if ead > 0 else np.nan}
