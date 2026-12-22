"""The IRB engine: the worked example to the dollar, the floors, and how uploaded portfolios are cleaned."""
import pandas as pd
import pytest

from shared.irb import OUTPUT_FLOOR, irb, portfolio_capital, summary, validate, worked_steps


def test_worked_example():
    e = irb(0.01, 0.45, "Corporate", 2.5)
    assert float(e["R"]) == pytest.approx(0.192784, abs=1e-6)
    assert float(e["stressed_PD"]) == pytest.approx(0.140273, abs=1e-6)
    assert float(e["RW"]) * 1e6 == pytest.approx(923_168, abs=1)
    assert worked_steps(0.01, 0.45, 1e6).iloc[-3]["value"] == "923,168"


def test_retail_has_no_maturity_effect():
    assert float(irb(0.02, 0.5, "Other retail", 1.0)["K"]) == float(irb(0.02, 0.5, "Other retail", 5.0)["K"])


def test_pd_floor_and_output_floor():
    df = pd.DataFrame({"name": ["a"], "asset_class": ["Qualifying revolving retail"], "pd": [0.0001], "lgd": [0.8], "ead": [10.0],
                       "maturity": [1.0], "sales_eur_m": [50.0]})
    cap = portfolio_capital(df)
    assert cap["pd_used"].iloc[0] == 0.0010
    s = summary(cap)
    assert s["floor"] == pytest.approx(OUTPUT_FLOOR * 0.75 * 10)
    assert s["rwa_after_floor"] == max(s["rwa"], s["floor"])


def test_validate_reads_percentages_and_drops_bad_rows():
    raw = pd.DataFrame({"Asset_Class": ["Corporate", "Retail", "Other retail"], "PD": [2.0, 0.01, 0.03], "LGD": [45, 0.4, 0.5],
                        "EAD": [1.0, 1.0, -1.0]})
    clean, problems = validate(raw)
    assert len(clean) == 1 and clean["pd"].iloc[0] == 0.02 and clean["lgd"].iloc[0] == 0.45
    assert len(problems) == 3


def test_validate_reports_missing_columns():
    clean, problems = validate(pd.DataFrame({"pd": [0.01]}))
    assert clean.empty and "Missing column" in problems[0]
