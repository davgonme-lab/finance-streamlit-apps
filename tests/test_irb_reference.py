"""The app reproduces the source notebooks: the risk-weight table, the 60-corporate book and the consumer grades."""
from pathlib import Path

import numpy as np
import pandas as pd

from shared.irb import irb, portfolio_capital, summary, validate

DATA = Path(__file__).resolve().parents[1] / "data" / "irb"
NAMES = {"Corporate": ("Corporate", 50), "SME (sales EUR 10 m)": ("SME corporate", 10), "Residential mortgage": ("Residential mortgage", 50),
         "QRRE (revolving retail)": ("Qualifying revolving retail", 50), "Other retail": ("Other retail", 50)}


def test_risk_weight_table():
    ref = pd.read_csv(DATA / "reference_risk_weights_by_asset_class.csv", index_col=0)
    for col, (ac, sales) in NAMES.items():
        for label, rw in ref[col].items():
            pd_ = float(label.split()[1].rstrip("%")) / 100
            assert abs(float(irb(pd_, 0.45, ac, 2.5, sales)["RW"]) - rw) < 1e-12


def test_corporate_book_capital():
    ref = pd.read_csv(DATA / "reference_corporate_capital.csv")
    book, _ = validate(pd.read_csv(DATA / "corporate_book.csv"))
    cap = portfolio_capital(book)
    # PDs are stored to ten decimals, so agreement is to about 1e-7
    assert np.allclose(100 * cap["K"].to_numpy(), ref["IRB K %"].to_numpy(), atol=1e-6)
    assert abs(summary(cap)["capital_8pct"] - ref["IRB capital $mm"].sum()) < 1e-5


def test_consumer_grades():
    ref = pd.read_csv(DATA / "reference_consumer_grades.csv")
    e = irb(ref["grade PD"].to_numpy(), 0.65, "Other retail")
    assert np.allclose(e["K"], ref["K"], atol=1e-12) and np.allclose(e["RW"], ref["risk weight"], atol=1e-12)
