"""Multi-Currency Bond Portfolio: twelve bonds in five currencies valued off official curves; apply a named stress scenario or
shock each curve and exchange rate, and see P&L, key-rate DV01 and historical VaR update with full revaluation."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from shared.bond_math import historical_pnl, key_rate_dv01, mbs_cashflows, portfolio_values, price, shocked_curve
from shared.scenarios import SCENARIOS, apply
from shared.ui import about, caption, takeaways

DATA = Path(__file__).resolve().parents[1] / "data" / "bond_portfolio"
st.set_page_config(page_title="Multi-Currency Bond Portfolio", layout="wide")


@st.cache_data
def load():
    state = json.loads((DATA / "portfolio_state.json").read_text())
    changes = pd.read_csv(DATA / "history_changes.csv.gz", index_col=0, parse_dates=True)
    changes.columns = [c if not c.split("|")[1].replace(".", "").isdigit() else f"{c.split('|')[0]}|{float(c.split('|')[1])}" for c in changes.columns]
    return state, changes


state, changes = load()
grid = np.asarray(state["grid"])
CCYS = list(state["curves"])
base_curves = {c: np.asarray(v) for c, v in state["curves"].items()}
base_fx = state["fx_usd_per_unit"]


@st.cache_data
def base_var(window: int, conf: float) -> float:
    """VaR of today's portfolio before any shock, to compare with the scenario."""
    pnl = historical_pnl(state, base_curves, base_fx, state["mortgage_rate"], changes, window)
    return float(-np.quantile(pnl, 1 - conf))


def set_scenario():
    """Move every slider to the values of the scenario picked in the sidebar."""
    st.session_state.update(apply(st.session_state["scenario"], CCYS))


st.title("Multi-Currency Bond Portfolio")
st.caption(f"Twelve bonds in USD, EUR, GBP, JPY and SEK, valued off official curves of {state['valuation_date']}. "
           "Pick a named stress scenario or shock each curve and exchange rate yourself; every bond is revalued in full. "
           "Sources: " + state["sources"] + ".")

# --- Scenario inputs: a named scenario fills the sliders, which can then be fine-tuned
for k, v in apply("Base (no shock)", CCYS).items():
    st.session_state.setdefault(k, v)
with st.sidebar:
    st.header("Scenario")
    st.selectbox("Named scenario", list(SCENARIOS), key="scenario", on_change=set_scenario,
                 help="Fills every curve and exchange-rate slider below; you can still adjust them one by one.")
    st.caption(SCENARIOS[st.session_state.get("scenario", "Base (no shock)")]["story"])
    shocks = {}
    for c in CCYS:
        with st.expander(f"{c} curve", expanded=(c == "USD")):
            par = st.slider(f"{c} parallel shift (bp)", -200, 200, step=5, key=f"p_{c}")
            tw = st.slider(f"{c} steepening (bp at 30y)", -100, 100, step=5, key=f"t_{c}")
            shocks[c] = (par, tw)
    st.subheader("Exchange rates vs USD")
    fx_shock = {c: st.slider(f"{c} (%)", -20, 20, step=1, key=f"fx_{c}") for c in CCYS if c != "USD"}
    st.subheader("Historical VaR")
    window = st.select_slider("Window (business days)", options=[250, 500, 750], value=500)
    conf = st.select_slider("Confidence", options=[0.95, 0.975, 0.99], value=0.99)

# --- Full revaluation under the scenario
curves = {c: shocked_curve(grid, base_curves[c], *shocks[c]) for c in CCYS}
fx = {c: base_fx[c] * (1 + fx_shock.get(c, 0) / 100) for c in CCYS}
mort = state["mortgage_rate"] + state["mortgage_beta"] * float(np.interp(10, grid, curves["USD"] - base_curves["USD"]))
v0 = portfolio_values(state, base_curves, base_fx, state["mortgage_rate"])
v1 = portfolio_values(state, curves, fx, mort)
_, _, cpr = mbs_cashflows(state["bonds"][-1], mort)
_, _, cpr0 = mbs_cashflows(state["bonds"][-1], state["mortgage_rate"])

c1, c2, c3, c4 = st.columns(4)
c1.metric("Portfolio value (USD m)", f"{v1.sum():,.2f}", f"{v1.sum() - v0.sum():+,.2f}")
c2.metric("Scenario P&L (USD k)", f"{1e3 * (v1.sum() - v0.sum()):+,.0f}")
c3.metric("Mortgage rate / MBS CPR", f"{mort:.2f}% / {cpr:.1%}")
c4.metric("Bonds", len(state["bonds"]))

rows = []
for b, a, z in zip(state["bonds"], v0, v1):
    p = price(b, grid, curves[b["ccy"]], mort if b["kind"] == "mbs" else None)
    rows.append({"bond": b["id"], "currency": b["ccy"], "price": round(p, 3), "value (USD m)": round(z, 3), "P&L (USD k)": round(1e3 * (z - a), 1)})
pos = pd.DataFrame(rows)

kr = key_rate_dv01(state, curves, fx, mort)
pnl = historical_pnl(state, curves, fx, mort, changes, window)
var = -np.quantile(pnl, 1 - conf)
es = -pnl[pnl <= np.quantile(pnl, 1 - conf)].mean()
var0 = base_var(window, conf)

# --- Sentences written from the results (descriptive, no advice)
by_ccy = pos.groupby("currency")["P&L (USD k)"].sum().sort_values()
worst, best = pos.loc[pos["P&L (USD k)"].idxmin()], pos.loc[pos["P&L (USD k)"].idxmax()]
kr_tot = {c: float(np.sum(kr[c])) for c in CCYS}
top_ccy = max(kr_tot, key=lambda c: abs(kr_tot[c]))
lines = [f"Scenario P&L is **USD {1e3 * (v1.sum() - v0.sum()):+,.0f}k** ({100 * (v1.sum() / v0.sum() - 1):+.2f}% of the portfolio)."]
if abs(v1.sum() - v0.sum()) > 1e-9:
    other = "largest gain" if best["P&L (USD k)"] > 0 else "smallest loss"
    lines.append(f"The largest loss comes from **{worst['bond']}** (USD {worst['P&L (USD k)']:+,.0f}k) and the {other} from "
                 f"**{best['bond']}** (USD {best['P&L (USD k)']:+,.0f}k); by currency, {by_ccy.index[0]} contributes the most loss.")
lines.append(f"{top_ccy} carries the largest rate sensitivity: USD {abs(kr_tot[top_ccy]):,.1f}k per basis point across its key rates.")
lines.append(f"1-day VaR at {conf:.1%} is **USD {1e3 * var:,.0f}k**, versus USD {1e3 * var0:,.0f}k before the shock.")
if abs(cpr - cpr0) > 0.005:
    lines.append(f"MBS prepayments move from {cpr0:.1%} to {cpr:.1%} a year as the mortgage rate goes to {mort:.2f}%, "
                 "which changes the bond's duration in the direction that hurts the holder (negative convexity).")
takeaways(lines)

st.subheader("Positions")
st.dataframe(pos, hide_index=True, width="stretch")

left, right = st.columns(2)
with left:
    st.subheader("Key-rate DV01 by currency (USD k per bp)")
    fig = go.Figure()
    for c in CCYS:
        fig.add_bar(x=[f"{k}y" for k in state["key_rates"]], y=kr[c], name=c)
    fig.update_layout(barmode="group", height=380, margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig, width="stretch")
    caption("1", "Loss in USD thousands if one key rate of one currency rises 1 bp. Tall bars show where a curve twist would hurt most.")
with right:
    st.subheader("Zero curves after the scenario (%)")
    fig = go.Figure()
    for c in CCYS:
        fig.add_scatter(x=grid, y=curves[c], name=c, mode="lines+markers")
    fig.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=10), xaxis_title="years")
    st.plotly_chart(fig, width="stretch")
    caption("2", "Continuously compounded zero rates after the shock. A steeper line means long rates moved more than short rates.")

st.subheader("Historical-simulation VaR of the scenario portfolio")
d1, d2 = st.columns(2)
d1.metric(f"1-day VaR {conf:.1%} (USD k)", f"{1e3 * var:,.0f}", f"{1e3 * (var - var0):+,.0f} vs no shock", delta_color="inverse")
d2.metric("1-day ES beyond VaR (USD k)", f"{1e3 * es:,.0f}")
fig = go.Figure(go.Histogram(x=1e3 * pnl, nbinsx=60, name="P&L"))
fig.add_vline(x=-1e3 * var, line_dash="dash")
fig.update_layout(height=320, margin=dict(l=10, r=10, t=10, b=10), xaxis_title="daily P&L (USD k)")
st.plotly_chart(fig, width="stretch")
caption("3", f"Each bar counts past days whose curve and FX moves, applied to today's scenario portfolio, produced that P&L. "
             f"The dashed line is the {conf:.1%} VaR: losses beyond it happened on {100 * (1 - conf):.1f}% of days.")


# --- One-page PDF of the current scenario
@st.cache_data(show_spinner=False)
def build_report(scenario_label: str, pos_table: list, pnl_total: float, value_total: float, kr_rows: dict, pnl_k: list, var_k: float, es_k: float, var0_k: float,
                 lines_: list, inputs: list) -> bytes:
    import matplotlib.pyplot as plt  # imported only when a report is requested

    from shared.report import chart_style, pdf_report

    chart_style()
    f1, a1 = plt.subplots(figsize=(4.4, 2.4))
    xs = np.arange(len(state["key_rates"]))
    for i, (c, v) in enumerate(kr_rows.items()):
        a1.bar(xs + (i - len(kr_rows) / 2) * 0.15, v, width=0.15, label=c)
    a1.set_xticks(xs, [f"{k}y" for k in state["key_rates"]]); a1.set_ylabel("USD k per bp"); a1.legend(ncols=5, fontsize=6, loc="lower center", bbox_to_anchor=(0.5, 1.0))
    f2, a2 = plt.subplots(figsize=(4.4, 2.4))
    a2.hist(pnl_k, bins=50, color="#2A78D6", alpha=0.8); a2.axvline(-var_k, color="#E34948", ls="--", lw=1)
    a2.set_xlabel("daily P&L (USD k)")
    clean = [x.replace("**", "") for x in lines_]
    return pdf_report(
        "Multi-Currency Bond Portfolio — scenario report", f"Scenario: {scenario_label} · curves of {state['valuation_date']}",
        [("Portfolio value", f"USD {value_total:,.2f}m"), ("Scenario P&L", f"USD {1e3 * pnl_total:+,.0f}k"),
         (f"1-day VaR {conf:.1%}", f"USD {var_k:,.0f}k"), ("ES beyond VaR", f"USD {es_k:,.0f}k")],
        clean, [(f1, "Key-rate DV01 by currency after the scenario (USD k per 1 bp rise)."),
                (f2, f"Historical-simulation P&L of the scenario portfolio; dashed line at the VaR (no-shock VaR USD {var0_k:,.0f}k).")],
        [("Positions", [["Bond", "Ccy", "Price", "Value (USD m)", "P&L (USD k)"]] + pos_table), ("Scenario inputs", inputs)],
        state["sources"])


label = st.session_state.get("scenario", "Base (no shock)")
custom = any(st.session_state.get(k) != v for k, v in apply(label, CCYS).items())
label = f"{label} (adjusted)" if custom else label
inputs = [["Currency", "Parallel (bp)", "Steepening (bp at 30y)", "FX vs USD (%)"]] + \
         [[c, shocks[c][0], shocks[c][1], "—" if c == "USD" else fx_shock[c]] for c in CCYS]
pos_table = [[r["bond"], r["currency"], f"{r['price']:.3f}", f"{r['value (USD m)']:.3f}", f"{r['P&L (USD k)']:+.1f}"] for r in rows]
st.divider()
if st.button("Prepare a one-page PDF of this scenario", key="make_pdf"):
    with st.spinner("Building the report..."):
        pdf = build_report(label, pos_table, float(v1.sum() - v0.sum()), float(v1.sum()), {c: list(map(float, kr[c])) for c in CCYS},
                           list(map(float, 1e3 * pnl)), float(1e3 * var), float(1e3 * es), float(1e3 * var0), lines, inputs)
    st.download_button("Download the PDF", pdf, file_name="bond_portfolio_scenario.pdf", mime="application/pdf", key="get_pdf")

about(
    method=[
        "Each fixed-rate bond is discounted off the zero curve of its currency plus a constant spread calibrated to its market price.",
        "Floaters (SOFR and €STR) are worth par plus the coupon already fixed until the next reset, so their rate duration is about one quarter.",
        "The agency MBS passes through prepayments that rise when the mortgage rate falls below the pool rate (mortgage rate moved with "
        "the 10-year Treasury through an estimated beta), which shortens its cash flows and makes its convexity negative.",
        "Scenarios shift each curve in parallel and steepen it linearly to 30 years; exchange rates are shocked against the dollar.",
        "Historical VaR applies each past day's changes in every curve tenor and exchange rate to today's scenario portfolio and reprices every bond.",
    ],
    sources=[
        ("U.S. Treasury curve, SOFR, mortgage rate and FX — FRED", "https://fred.stlouisfed.org/"),
        ("Euro area AAA yield curve — ECB Data Portal", "https://data.ecb.europa.eu/"),
        ("UK gilt curve — Bank of England", "https://www.bankofengland.co.uk/statistics/yield-curves"),
        ("JGB yields — Ministry of Finance Japan", "https://www.mof.go.jp/english/policy/jgbs/reference/interest_rate/"),
        ("Swedish government bond yields — Sveriges Riksbank", "https://www.riksbank.se/en-gb/statistics/"),
        ("Pfandbrief and Bund yields — Deutsche Bundesbank", "https://www.bundesbank.de/en/statistics"),
    ],
    data_note=f"curves of {state['valuation_date']}; history of the last 750 business days.",
    limitations=[
        "Curves are official end-of-day data and can lag by a few days (the Bank of England publishes with a delay).",
        "Bond terms other than the two Bunds are generic; the MBS uses a simple refinancing-incentive prepayment model.",
    ],
)
