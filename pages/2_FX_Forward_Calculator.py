"""FX Forward Calculator: USD/COP and EUR/COP forwards priced like a trading desk, with value dates on three holiday
calendars, implied devaluation in three conventions, a two-way quote, NDF settlement and mark-to-market."""
import datetime as dt
import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from shared.ui import about, caption, takeaways
from shared.fx_forward import (CALENDARS, bucket_for, devaluations, forward, forward_from_devaluation, grid_rate,
                               mark_to_market, modified_following, ndf_settlement_usd, rate_at, spot_date, value_date)

DATA = Path(__file__).resolve().parents[1] / "data" / "fx_forwards"
st.set_page_config(page_title="FX Forward Calculator", layout="wide")


@st.cache_data
def load():
    return json.loads((DATA / "usdcop_state.json").read_text()), json.loads((DATA / "eurcop_state.json").read_text())


U, E = load()
st.title("FX Forward Calculator")
st.caption(f"USD/COP and EUR/COP forwards from covered interest parity, with value dates on the Colombian, U.S. and TARGET2 "
           f"calendars. Market inputs as of {U['valuation_date']} (TRM, IBR, Treasury bills and SOFR; EUR/USD and the euro "
           f"curve as of {E['valuation_date']}); every input can be overridden. Not investment advice.")

with st.sidebar:
    st.header("Trade")
    pair = st.radio("Currency pair", ["USD/COP", "EUR/COP"], horizontal=True, key="pair")
    cals = CALENDARS[pair]
    trade = st.date_input("Trade date", value=dt.date.fromisoformat(U["valuation_date"]), key="trade")
    mode = st.radio("Maturity", ["Standard tenor", "Broken date"], horizontal=True, key="mode")
    sp = spot_date(trade, cals, U["spot_lag"])
    if mode == "Standard tenor":
        months = st.select_slider("Tenor (months)", options=[1, 2, 3, 6, 9, 12], value=3, key="tenor")
        vd = value_date(trade, months, cals, U["spot_lag"])
    else:
        req = st.date_input("Delivery date", value=sp + dt.timedelta(days=75), key="broken")
        vd = modified_following(req, cals)
    notional = st.number_input(f"Notional ({pair[:3]})", min_value=1_000.0, value=1_000_000.0, step=100_000.0, key="notional")
    side = st.radio(f"Client {pair[:3]}", ["buys", "sells"], horizontal=True, key="side")
    st.header("Market inputs")
    if pair == "USD/COP":
        spot = st.number_input("Spot USD/COP (TRM)", value=float(U["spot_usdcop"]), step=1.0, format="%.2f", key="spot")
    else:
        s_usd = st.number_input("Spot USD/COP (TRM)", value=float(E["spot_usdcop"]), step=1.0, format="%.2f", key="spot_u")
        s_eur = st.number_input("Spot EUR/USD", value=float(E["spot_eurusd"]), step=0.0005, format="%.4f", key="spot_e")
        spot = s_usd * s_eur
    shift_cop = st.slider("Shift to the IBR curve (bp)", -200, 200, 0, 5, key="shift_cop")
    shift_for = st.slider(f"Shift to the {pair[:3]} curve (bp)", -200, 200, 0, 5, key="shift_for")
    st.header("Quote")
    use_basis = st.checkbox("Add the market basis (median of resident trades, last year)", value=True, key="basis")
    use_spread = st.checkbox("Show a two-way price (median resident bid–ask)", value=True, key="spread")
    if pair == "EUR/COP":
        st.caption("For EUR/COP the basis and spread are those of the peso leg (USD/COP residents); the EUR/USD leg adds its own.")

d = (vd - sp).days
if d <= 0:
    st.error("The delivery date must be after the spot date.")
    st.stop()


def rates(days):
    if pair == "USD/COP":
        ic = rate_at(U["ibr"], U["ibr_days"], days)
        ib = rate_at(U["usd"], U["usd_days"], days)
    else:
        ic = rate_at(E["ibr"], E["ibr_days"], days)
        ib = grid_rate(E["eur_simple"], days)
    return ic + shift_cop / 1e4, ib + shift_for / 1e4


ic, ib = rates(d)
f_mid = forward(spot, d, ic, ib)
dv = devaluations(f_mid, spot, d)
bk = bucket_for(d, U["bucket_days"])
basis_bp = U["basis_bp_by_bucket"].get(bk, 0.0) if use_basis else 0.0
half_bp = 0.5 * U["bid_ask_bp_by_bucket"].get(bk, 0.0) if use_spread else 0.0
dev_mkt = dv["effective"] + basis_bp / 1e4
f_quote = forward_from_devaluation(spot, dev_mkt, d, "effective")
f_bid = forward_from_devaluation(spot, dev_mkt - half_bp / 1e4, d, "effective")
f_ask = forward_from_devaluation(spot, dev_mkt + half_bp / 1e4, d, "effective")
client_rate = f_ask if side == "buys" else f_bid

c1, c2, c3, c4 = st.columns(4)
c1.metric("Delivery date", f"{vd:%d %b %Y}", f"{d} days from spot ({sp:%d %b})")
c2.metric("Forward (parity, mid)", f"{f_mid:,.2f}", f"{f_mid - spot:+,.2f} points")
c3.metric(f"Client {side} {pair[:3]} at", f"{client_rate:,.2f}", f"basis {basis_bp:+.1f} bp, half-spread {half_bp:.1f} bp")
c4.metric(f"Pesos for {notional:,.0f} {pair[:3]}", f"{notional * client_rate:,.0f}")

pts_bp = 1e4 * (client_rate - f_mid) / f_mid
takeaways([
    f"For delivery on **{vd:%d %b %Y}** ({d} days from spot), parity puts {pair} at **{f_mid:,.2f}**, "
    f"{f_mid - spot:+,.2f} pesos over spot: the rate gap between the IBR ({100 * ic:.2f}%) and the {pair[:3]} rate ({100 * ib:.2f}%).",
    f"That is an implied peso devaluation of **{100 * dv['effective']:.2f}% effective annual** "
    f"({100 * dv['nominal']:.2f}% nominal, {100 * dv['continuous']:.2f}% continuous).",
    f"A client who {side} {pair[:3]} is quoted **{client_rate:,.2f}**, {pts_bp:+.1f} bp from the parity mid once the resident-market "
    f"basis ({basis_bp:+.1f} bp a year) and half the bid–ask ({half_bp:.1f} bp a year) are added to the devaluation.",
])

st.subheader("Implied devaluation of the peso")
st.dataframe(pd.DataFrame({
    "convention": ["nominal (simple, 360)", "effective annual", "continuous"],
    "parity (%)": [100 * dv["nominal"], 100 * dv["effective"], 100 * dv["continuous"]],
    "with basis (%)": [100 * devaluations(f_quote, spot, d)[k] for k in ["nominal", "effective", "continuous"]]}).round(4)
         .set_index("convention"), width="stretch")
st.caption(f"Rates used: IBR {100 * ic:.3f}%, {pair[:3]} {100 * ib:.3f}% (simple, actual/360, interpolated to {d} days). "
           "Banco de la República publishes resident devaluations in the effective-annual convention.")

st.subheader("Forward ladder")
rows = []
for m in [1, 2, 3, 6, 9, 12]:
    v = value_date(trade, m, cals, U["spot_lag"])
    dd = (v - sp).days
    a, b = rates(dd)
    f = forward(spot, dd, a, b)
    dv_ = devaluations(f, spot, dd)
    rows.append({"tenor": f"{m}M", "value date": v, "days": dd, "forward": f, "points": f - spot,
                 "nominal (%)": 100 * dv_["nominal"], "effective (%)": 100 * dv_["effective"], "continuous (%)": 100 * dv_["continuous"]})
lad = pd.DataFrame(rows).set_index("tenor")
fig = go.Figure()
fig.add_bar(x=lad.index, y=lad.points, name="forward points (COP)")
fig.add_scatter(x=lad.index, y=lad["effective (%)"], name="devaluation, effective (%)", yaxis="y2", mode="lines+markers")
fig.update_layout(height=360, xaxis=dict(type="category", tickmode="linear"), yaxis=dict(title="points (COP)"),
                  yaxis2=dict(title="devaluation (%)", overlaying="y", side="right"), legend=dict(orientation="h"))
left, right = st.columns([3, 2])
left.plotly_chart(fig, width="stretch")
right.dataframe(lad.round(3), width="stretch")
caption("1", "Bars: forward points (forward minus spot, in pesos) for each standard tenor. Line: the effective-annual devaluation "
             "they imply. Points grow with maturity; the devaluation rate follows the shape of the interest-rate gap.")

st.subheader("Settlement and mark-to-market of an existing forward")
k1, k2, k3 = st.columns(3)
strike = k1.number_input("Agreed rate K", value=float(round(f_quote, 2)), step=1.0, format="%.2f", key="strike")
fixing = k2.number_input("Fixing at maturity (TRM or cross)", value=float(round(spot, 2)), step=1.0, format="%.2f", key="fixing")
k3.metric("NDF settlement to the buyer", f"{ndf_settlement_usd(notional, strike, fixing):+,.2f} {'USD' if pair == 'USD/COP' else 'EUR'}",
          f"{notional * (fixing - strike):+,.0f} COP")
mtm = mark_to_market(notional, strike, f_mid, ic, d)
st.write(f"Today the same forward is worth **{mtm:+,.0f} COP** to the buyer of {pair[:3]} (today's mid forward for the same date "
         f"minus K, discounted at the IBR).")


# --- One-page indicative quote as a PDF, built only when asked
@st.cache_data(show_spinner=False)
def build_quote(pair_: str, rows_: list, metrics_: list, lines_: list, ladder_: list, ladder_pts: list, ladder_dev: list) -> bytes:
    import matplotlib.pyplot as plt  # imported only when a quote is requested

    from shared.report import chart_style, pdf_report

    chart_style()
    f1, a1 = plt.subplots(figsize=(4.4, 2.4))
    a1.bar([r[0] for r in ladder_], ladder_pts, color="#2A78D6")
    a1.set_ylabel("forward points (COP)")
    a1b = a1.twinx(); a1b.plot([r[0] for r in ladder_], ladder_dev, color="#EB6834", marker="o"); a1b.set_ylabel("devaluation (%)")
    a1b.grid(False)
    return pdf_report(f"{pair_} forward — indicative quote", f"Market inputs as of {U['valuation_date']} (EUR/USD and euro curve {E['valuation_date']})",
                      metrics_, lines_, [(f1, "Forward points and effective-annual devaluation by standard tenor.")],
                      [("Trade", rows_), ("Forward ladder", [["Tenor", "Value date", "Days", "Forward", "Points", "Effective dev. (%)"]] + ladder_)],
                      "datos.gov.co (TRM), Banco de la República (IBR, resident forwards), FRED, New York Fed, ECB. Indicative only")


st.divider()
if st.button("Prepare a one-page PDF quote", key="make_pdf"):
    trade_rows = [["Field", "Value"], ["Pair", pair], ["Trade date", f"{trade:%d %b %Y}"], ["Spot date", f"{sp:%d %b %Y}"],
                  ["Delivery date", f"{vd:%d %b %Y}"], ["Notional", f"{notional:,.0f} {pair[:3]}"], ["Client", f"{side} {pair[:3]}"],
                  ["Spot", f"{spot:,.2f}"], ["IBR / foreign rate", f"{100 * ic:.3f}% / {100 * ib:.3f}%"],
                  ["Basis / half-spread", f"{basis_bp:+.1f} bp / {half_bp:.1f} bp"]]
    lad_rows = [[t, f"{r['value date']}", int(r["days"]), f"{r['forward']:,.2f}", f"{r['points']:,.2f}", f"{r['effective (%)']:.3f}"]
                for t, r in lad.iterrows()]
    with st.spinner("Building the quote..."):
        pdf = build_quote(pair, trade_rows, [("Parity mid", f"{f_mid:,.2f}"), (f"Client {side} at", f"{client_rate:,.2f}"),
                                              ("Effective devaluation", f"{100 * dv['effective']:.2f}%"), ("Pesos", f"{notional * client_rate:,.0f}")],
                          [x.replace("**", "") for x in [
                              f"Parity forward {f_mid:,.2f} for {vd:%d %b %Y}, {f_mid - spot:+,.2f} points over spot.",
                              f"Implied devaluation {100 * dv['effective']:.2f}% effective annual ({100 * dv['nominal']:.2f}% nominal, {100 * dv['continuous']:.2f}% continuous).",
                              f"Client {side} {pair[:3]} at {client_rate:,.2f} including the resident basis and half the bid–ask."]],
                          lad_rows, list(map(float, lad["points"])), list(map(float, lad["effective (%)"])))
    st.download_button("Download the PDF", pdf, file_name=f"{pair.replace('/', '').lower()}_forward_quote.pdf", mime="application/pdf", key="get_pdf")

about(
    method=[
        "Spot date is T+2 business days on the joint calendars; delivery dates follow modified following. Colombian, U.S. (Federal "
        "Reserve) and TARGET2 holidays are built from their rules, including Ley Emiliani Mondays and Easter-based days.",
        "Forward from covered interest parity with simple actual/360 rates: F = S × (1 + i_COP·d/360) / (1 + i_foreign·d/360), "
        "rates interpolated linearly between pillars.",
        "Implied devaluation shown as nominal (simple, 360), effective annual (the Banco de la República convention) and continuous.",
        "The two-way quote adds the median basis and half the median bid–ask of resident USD/COP forwards for the nearest maturity bucket.",
        "NDF settlement pays notional × (fixing − K) / fixing in the base currency; mark-to-market discounts today's forward minus K at the IBR.",
    ],
    sources=[
        ("TRM — datos.gov.co", "https://www.datos.gov.co/"),
        ("IBR and resident forwards — Banco de la República", "https://www.banrep.gov.co/"),
        ("Treasury bills — FRED", "https://fred.stlouisfed.org/"),
        ("SOFR — Federal Reserve Bank of New York", "https://www.newyorkfed.org/markets/reference-rates/sofr"),
        ("EUR/USD and euro area yield curve — ECB Data Portal", "https://data.ecb.europa.eu/"),
    ],
    data_note=f"USD/COP inputs {U['valuation_date']}; EUR/COP inputs {E['valuation_date']}. Refreshed by rerunning the pricing notebooks.",
    limitations=[
        "The dollar rate is a Treasury-bill proxy and the euro rate is the ECB AAA government curve, not interbank OIS.",
        "For EUR/COP the basis and bid–ask cover only the peso leg.",
    ],
)
