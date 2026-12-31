"""VaR & ES Backtesting Lab: one-day 99% VaR and 97.5% Expected Shortfall of a multi-asset ETF portfolio from four
methods, each backtested since 2009 with the Kupiec, Christoffersen, Basel traffic-light and Acerbi-Szekely tests."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from shared.var_es import DEFAULT_WEIGHTS, ETFS, METHODS, backtest, clean_prices, forecasts, load_prices, portfolio_returns, stressed_var
from shared.ui import about, caption, takeaways

st.set_page_config(page_title="VaR & ES Backtesting Lab", layout="wide")
COLORS = dict(zip(METHODS, ["#2A78D6", "#EDA100", "#EB6834", "#1BAF7A"]))
ZONE_TEXT = {"green": "Green", "yellow": "Yellow", "red": "Red"}


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def prices(saved: bool):
    px, live, note = load_prices(saved)
    return clean_prices(px), live, note


@st.cache_data(show_spinner=False)
def run(weights: tuple, window: int, var_level: float, saved: bool):
    px, _, _ = prices(saved)
    port = portfolio_returns(px, dict(weights))
    f = forecasts(port, window, 1 - var_level, 0.025)
    real = port.loc[f[METHODS[0]].index]
    tests = {m: backtest(real, f[m], 1 - var_level, 0.025) for m in METHODS}
    return port, f, real, tests, stressed_var(port, 1 - var_level, 0.025)


st.title("VaR & ES Backtesting Lab")
st.caption("A USD multi-asset portfolio of eight ETFs, rebalanced daily. One-day VaR and 97.5% Expected Shortfall from four methods, "
           "forecast every day since 2009 and checked against the P&L that followed. Not investment advice.")

with st.sidebar:
    st.header("Portfolio")
    size = st.number_input("Size (USD million)", 1.0, 10_000.0, 100.0, 10.0, key="size")
    with st.expander("Weights (%)", expanded=False):
        raw_w = {t: st.number_input(f"{t} · {ETFS[t]}", 0.0, 100.0, 100 * DEFAULT_WEIGHTS[t], 5.0, key=f"w_{t}") for t in ETFS}
    total = sum(raw_w.values())
    if total == 0:
        st.error("Give at least one ETF a positive weight.")
        st.stop()
    weights = {t: v / total for t, v in raw_w.items()}
    if abs(total - 100) > 1e-9:
        st.caption(f"Weights add up to {total:.0f}%; they are rescaled to 100%.")
    st.header("Model")
    var_level = st.select_slider("VaR confidence", options=[0.95, 0.975, 0.99], value=0.99, format_func=lambda v: f"{v:.1%}", key="conf")
    window = st.select_slider("Estimation window (days)", options=[250, 500, 750], value=500, key="window")
    headline = st.selectbox("Headline method", METHODS, index=3, key="headline")
    saved = st.toggle("Use saved data", value=False, key="saved", help="Uses the daily prices stored with the app instead of Yahoo Finance.")

port, F, real, T, sv = run(tuple(sorted(weights.items())), window, var_level, saved)
_, live, note = prices(saved)
if note and not saved:
    st.warning(note)
today = {m: F[m].iloc[-1] for m in METHODS}
h = today[headline]
th = T[headline]

c1, c2, c3, c4 = st.columns(4)
c1.metric(f"1-day VaR {var_level:.1%} · {headline}", f"USD {size * h['VaR']:,.2f}m", help=f"{h['VaR']:.2%} of the portfolio")
c2.metric("1-day ES 97.5%", f"USD {size * h['ES']:,.2f}m", help=f"{h['ES']:.2%} of the portfolio")
c3.metric(f"Stressed VaR ({sv['start']:%b %Y} – {sv['end']:%b %Y})", f"USD {size * sv['VaR']:,.2f}m",
          help="Historical simulation on the 250-day window with the largest VaR in the sample.")
c4.metric("Basel traffic light", ZONE_TEXT[th["zone"]], f"{th['exceptions_250']:.0f} exceptions in the last 250 days",
          delta_color="off", delta_arrow="off")

passing = [m for m in METHODS if T[m]["kupiec_p"] > 0.05 and T[m]["christoffersen_p"] > 0.05]
lines = [f"Over {len(real):,} days since {real.index[0]:%b %Y}, the {headline} VaR was exceeded {th['exceptions']} times against "
         f"{th['expected']:.0f} expected ({th['rate']:.2%} vs {1 - var_level:.1%}).",
         (f"{', '.join(passing)} pass both the Kupiec count test and Christoffersen's independence test at 5%."
          if passing else "No method passes both the Kupiec count test and Christoffersen's independence test at 5%: exceptions either "
          "come too often or arrive in clusters."),
         f"Today the four methods range from USD {size * min(v['VaR'] for v in today.values()):,.2f}m to "
         f"USD {size * max(v['VaR'] for v in today.values()):,.2f}m of one-day VaR; stressed VaR is "
         f"{sv['VaR'] / h['VaR']:.1f} times the {headline} figure."]
worst = real.idxmin()
lines.append(f"The worst day in the sample was {worst:%d %b %Y}, a loss of USD {-size * real.min():,.2f}m ({real.min():.2%}).")
takeaways(lines)

# --- P&L against VaR ----------------------------------------------------------------------------------
st.subheader("Daily P&L against VaR")
span = st.radio("Period", ["1 year", "3 years", "Since 2009"], index=1, horizontal=True, key="span")
start = real.index[-1] - pd.DateOffset(years={"1 year": 1, "3 years": 3}.get(span, 30))
r = real[real.index >= start]
fig = go.Figure()
fig.add_bar(x=r.index, y=size * r, name="P&L", marker_color=np.where(r < 0, "#E34948", "#B8BEC8"), marker_line_width=0)
for m in METHODS:
    fig.add_scatter(x=r.index, y=-size * F[m].loc[r.index, "VaR"], name=f"VaR · {m}", line=dict(color=COLORS[m], width=2 if m == headline else 1))
hit = T[headline]["hits"].loc[r.index]
fig.add_scatter(x=r.index[hit.to_numpy()], y=size * r[hit.to_numpy()], mode="markers", name=f"Exceptions · {headline}",
                marker=dict(symbol="x", size=8, color="#111827"))
fig.update_layout(height=430, margin=dict(l=10, r=10, t=10, b=10), bargap=0, yaxis_title="USD million", legend=dict(orientation="h"))
st.plotly_chart(fig, width="stretch")
caption("1", f"Bars are daily P&L; each line is a method's VaR forecast made the evening before, drawn as a loss. A cross marks a day "
             f"when the loss went past the {headline} VaR. A good model has about {100 * (1 - var_level):.1f} crosses per 100 days, spread out.")

# --- Traffic light and scorecard ------------------------------------------------------------------
# --- Traffic light, full width
fig = go.Figure()
top = max(15, max(float(T[m]["rolling"].max()) for m in METHODS) + 1)
for y0, y1, colr in [(0, 4.5, "#1BAF7A"), (4.5, 9.5, "#EDA100"), (9.5, top, "#E34948")]:
    fig.add_hrect(y0=y0, y1=y1, fillcolor=colr, opacity=0.08, line_width=0)
for m in METHODS:
    fig.add_scatter(x=T[m]["rolling"].index, y=T[m]["rolling"], name=m, line=dict(color=COLORS[m], width=1.4))
fig.add_hline(y=250 * (1 - var_level), line_dash="dot", line_color="#6B7280")
fig.update_layout(height=380, margin=dict(l=10, r=10, t=30, b=10), title="Exceptions in the last 250 days", yaxis_range=[0, top],
                  legend=dict(orientation="h"))
st.plotly_chart(fig, width="stretch")
caption("2", "Basel traffic light: up to 4 exceptions in 250 days is green, 5–9 yellow (the capital multiplier rises), 10 or more red. "
             f"The dotted line is the expected count. Zones are defined for 99% VaR; at other levels read them as a guide.")
# --- Scorecard, full width under the chart
rows = [{"method": m, "exceptions / expected": f"{T[m]['exceptions']} / {T[m]['expected']:.0f}",
         "Kupiec p": T[m]["kupiec_p"], "Christoffersen p": T[m]["christoffersen_p"], "cond. coverage p": T[m]["cc_p"],
         "zone now": ZONE_TEXT[T[m]["zone"]], "days green": T[m]["pct_green"], "ES Z2": T[m]["z2"], "ES test": T[m]["z2_verdict"]}
        for m in METHODS]
st.subheader("Backtest scorecard")
st.dataframe(pd.DataFrame(rows).set_index("method"), width="stretch",
             column_config={"Kupiec p": st.column_config.NumberColumn(format="%.3f"),
                            "Christoffersen p": st.column_config.NumberColumn(format="%.3f"),
                            "cond. coverage p": st.column_config.NumberColumn(format="%.3f"),
                            "days green": st.column_config.NumberColumn(format="percent"),
                            "ES Z2": st.column_config.NumberColumn(format="%.2f")})
caption("3", "p-values below 0.05 reject the model: Kupiec for the number of exceptions, Christoffersen for clustering, conditional "
             "coverage for both at once. Z2 compares losses beyond VaR with the ES forecast: above −0.70 passes, below −1.8 rejects.")

st.subheader("Today's forecasts")
today_tbl = pd.DataFrame({m: {f"VaR {var_level:.1%} (USD m)": size * v["VaR"], "VaR 97.5% (USD m)": size * v["VaR_es"],
                              "ES 97.5% (USD m)": size * v["ES"]} for m, v in today.items()}).T
today_tbl.loc["Stressed (historical sim on the worst year)"] = [size * sv["VaR"], np.nan, size * sv["ES"]]
st.dataframe(today_tbl.round(3), width="stretch")
st.caption(f"Forecast for the session after {real.index[-1]:%d %b %Y} · {'live' if live else 'saved'} data")


# --- One-page PDF, built only when asked -------------------------------------------------------------
@st.cache_data(show_spinner=False)
def build_report(head: str, size_: float, var_lv: float, lines_: list, rows_: list, today_rows: list, r_: pd.Series, v_: pd.Series,
                 rolling: dict, weights_: dict) -> bytes:
    import matplotlib.pyplot as plt

    from shared.report import chart_style, pdf_report

    chart_style()
    x = np.arange(len(r_))
    f1, a1 = plt.subplots(figsize=(4.4, 2.5))
    a1.bar(x, size_ * r_.to_numpy(), width=1.0, color=np.where(r_.to_numpy() < 0, "#E34948", "#B8BEC8"))
    a1.plot(x, -size_ * v_.to_numpy(), color=COLORS[head], lw=1)
    pos = np.linspace(0, len(r_) - 1, 4).astype(int)
    a1.set_xticks(pos, [f"{r_.index[i]:%b %y}" for i in pos], fontsize=6); a1.set_ylabel("USD million")
    f2, a2 = plt.subplots(figsize=(4.4, 2.5))
    for m, s in rolling.items():
        a2.plot(np.arange(len(s)), s.to_numpy(), lw=1, label=m, color=COLORS[m])
    a2.axhspan(0, 4.5, color="#1BAF7A", alpha=0.08); a2.axhspan(4.5, 9.5, color="#EDA100", alpha=0.1)
    a2.axhspan(9.5, max(15, max(float(s.max()) for s in rolling.values()) + 1), color="#E34948", alpha=0.08)
    s0 = next(iter(rolling.values()))
    pos = np.linspace(0, len(s0) - 1, 4).astype(int)
    a2.set_xticks(pos, [f"{s0.index[i]:%Y}" for i in pos], fontsize=6); a2.legend(fontsize=5.5, ncols=2); a2.set_ylabel("exceptions")
    w_txt = ", ".join(f"{t} {w:.0%}" for t, w in weights_.items() if w > 0)
    return pdf_report("VaR and ES backtest report", f"USD {size_:,.0f}m portfolio ({w_txt}) · VaR {var_lv:.1%}, ES 97.5%",
                      [("Headline method", head), ("1-day VaR", f"USD {size_ * v_.iloc[-1]:,.2f}m"), ("Exceptions / expected", rows_[METHODS.index(head)][1]),
                       ("Basel zone now", rows_[METHODS.index(head)][5])],
                      [x_.replace("**", "") for x_ in lines_],
                      [(f1, f"Daily P&L over the last three years against the {head} VaR."), (f2, "Exceptions in the last 250 days with the Basel zones.")],
                      [("Backtest scorecard", [["Method", "Exc. / exp.", "Kupiec p", "Christoffersen p", "Cond. cov. p", "Zone", "ES Z2"]] + rows_,
                        [1.6, 1.1, 0.9, 1.2, 1.1, 0.8, 0.8]),
                       ("Today's forecasts (USD million)", [["Method", "VaR", "VaR 97.5%", "ES 97.5%"]] + today_rows)],
                      "Yahoo Finance (ETF total-return prices). Tests: Kupiec (1995), Christoffersen (1998), Basel Committee (1996), Acerbi and Szekely (2014)")


st.divider()
if st.button("Prepare a one-page PDF report", key="make_pdf"):
    rows_ = [[m, f"{T[m]['exceptions']} / {T[m]['expected']:.0f}", f"{T[m]['kupiec_p']:.3f}", f"{T[m]['christoffersen_p']:.3f}",
              f"{T[m]['cc_p']:.3f}", ZONE_TEXT[T[m]["zone"]], f"{T[m]['z2']:.2f}"] for m in METHODS]
    today_rows = [[m, f"{size * v['VaR']:,.2f}", f"{size * v['VaR_es']:,.2f}", f"{size * v['ES']:,.2f}"] for m, v in today.items()]
    last3 = real[real.index >= real.index[-1] - pd.DateOffset(years=3)]
    with st.spinner("Building the report..."):
        pdf = build_report(headline, size, var_level, lines, rows_, today_rows, last3, F[headline].loc[last3.index, "VaR"],
                           {m: T[m]["rolling"].dropna() for m in METHODS}, weights)
    st.download_button("Download the PDF", pdf, file_name="var_es_backtest.pdf", mime="application/pdf", key="get_pdf")

about(
    method=[
        "Portfolio return: daily simple returns of the eight ETFs at fixed weights (rebalanced daily). One-day bad prints that reverse the "
        "next day are interpolated, unless three or more assets move together.",
        f"Historical simulation: the empirical quantile of the last {window} returns, and the average loss beyond it for ES.",
        "EWMA (RiskMetrics, λ = 0.94): volatility from the exponentially weighted squared returns, with normal or unit-variance "
        "Student-t (5 degrees of freedom) shocks.",
        "Filtered historical simulation: past returns divided by their own EWMA volatility and rescaled by today's (Hull and White, 1998). "
        "The source notebook filters with a GJR-GARCH refitted every 20 days, which passes Christoffersen's test; the EWMA filter here "
        "runs in a fraction of a second but leaves some clustering.",
        "Backtests: Kupiec proportion of failures; Christoffersen independence and conditional coverage; Basel traffic light on the "
        "last 250 days; Acerbi and Szekely (2014) Z2 for ES with their approximate critical values (−0.70 and −1.8).",
        "Stressed VaR: historical simulation on the 250-day window with the largest VaR in the sample (Basel 2.5).",
    ],
    sources=[
        ("ETF prices (SPY, IWM, EFA, TLT, IEF, LQD, HYG, GLD) — Yahoo Finance", "https://finance.yahoo.com/"),
        ("Supervisory framework for backtesting (traffic light) — BCBS (1996)", "https://www.bis.org/publ/bcbs22.htm"),
        ("Minimum capital requirements for market risk — BCBS (2019)", "https://www.bis.org/bcbs/publ/d457.htm"),
    ],
    data_note=f"daily closes from {port.index[0]:%d %b %Y} to {port.index[-1]:%d %b %Y}.",
    limitations=[
        "ETFs stand in for the underlying positions; fees and tracking error are part of the returns.",
        "The traffic-light zones and the Z2 thresholds are calibrated for 99% VaR and 97.5% ES.",
    ],
)
