"""Live Market Monitor: next-six-hour volatility of ten instruments from LightGBM, an LSTM and HAR, an 80% price range
checked against the VIX, and the cross-asset regime gauges with the calendar of upcoming U.S. releases."""
import datetime as dt
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from shared.market_data import DAILY_TICKERS, daily, demo_forced, hourly
from shared.market_features import H
from shared.market_models import MonitorModels
from shared.market_regime import (CURVE, DRAWDOWN_ASSETS, curve_snapshots, describe, drawdowns, load_calendar,
                                  regime_readout, stock_bond_correlation, term_spread, upcoming, vix_zscore)
from shared.ui import about, caption, takeaways

ROOT = Path(__file__).resolve().parents[1]
st.set_page_config(page_title="Live Market Monitor", layout="wide")
IMPLIED = {"SPY": "^VIX", "QQQ": "^VXN"}  # instruments with a listed implied-volatility index
COLORS = {"LightGBM": "#2A78D6", "LSTM": "#8E5CD9", "HAR": "#EDA100", "Realised": "#1BAF7A"}


@st.cache_resource
def models():
    return MonitorModels()


@st.cache_data(ttl=60, show_spinner=False)
def bars(ticker: str, saved: bool):
    return hourly(ticker, use_saved=saved)


@st.cache_data(ttl=3600, show_spinner=False)
def daily_data(saved: bool):
    return daily(DAILY_TICKERS, use_saved=saved)


@st.cache_data
def calendar():
    return load_calendar(ROOT / "data" / "market_monitor" / "release_calendar.json")


M = models()
meta = M.meta
lg, ls, hr = M.score("LightGBM"), M.score("LSTM"), M.score("HAR (linear)")

st.title("Live Market Monitor")
st.caption(f"Hourly bars from Yahoo Finance for ten instruments. Models trained on {meta['n_rows']:,} bars "
           f"({meta['data_from']} to {meta['data_to']}) and scored on the hours after {meta['test_from']}: volatility R² "
           f"LightGBM {lg['r2_log_vol']:.2f}, LSTM {ls['r2_log_vol']:.2f}, HAR {hr['r2_log_vol']:.2f}. Yahoo data are delayed "
           "for most instruments. Not investment advice.")

with st.sidebar:
    ticker = st.selectbox("Instrument", meta["tickers"], index=0, key="ticker")
    saved = st.toggle("Use saved data", value=demo_forced(), key="saved",
                      help="Uses the snapshot stored with the app instead of asking Yahoo Finance. The app switches to it on its own if Yahoo does not answer.")
    every = st.select_slider("Refresh every", options=[30, 60, 120, 300], value=60, format_func=lambda s: f"{s} s", key="every")
    lookback = st.slider("Bars shown", 48, 400, 160, step=8, key="lookback")

tab_fc, tab_regime = st.tabs(["Forecasts", "Market regime"])


def implied_band(ticker_: str, px: float, d: pd.DataFrame):
    """80% range of the next six bars implied by the last close of the volatility index (VIX for SPY, VXN for QQQ)."""
    if ticker_ not in IMPLIED or IMPLIED[ticker_] not in d:
        return None
    iv = d[IMPLIED[ticker_]].dropna().iloc[-1] / 100
    half = 1.2816 * iv * np.sqrt(H / (252 * meta["bars_per_day"]))
    return iv, px * np.exp(-half), px * np.exp(half)


@st.fragment(run_every=None if saved else every)
def forecasts():
    b = bars(ticker, saved)
    if b.note and not saved:
        st.warning(b.note)
    df = b.frame
    if len(df) < 150:
        st.warning("Not enough recent bars for this instrument.")
        return
    P = M.predict(df, ticker)
    r = np.log(df["Close"]).diff()
    P["real_vol"] = np.sqrt(sum(r.shift(-k) ** 2 for k in range(1, H + 1))).reindex(P.index)
    P["real_ret"] = sum(r.shift(-k) for k in range(1, H + 1)).reindex(P.index)
    P.loc[P.index[-H:], ["real_vol", "real_ret"]] = np.nan
    last, px = P.iloc[-1], df["Close"].iloc[-1]
    avg = P["vol_lgbm"].iloc[-120:].mean()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric(f"{ticker} last close", f"{px:,.4g}", f"{r.iloc[-1]:+.2%} last bar")
    c2.metric(f"Predicted {H}-bar volatility", f"{last.vol_lgbm:.2%}", f"{last.vol_lgbm / avg - 1:+.0%} vs 120-bar average", delta_color="inverse")
    c3.metric("80% range, next 6 bars", f"{px * np.exp(last.q10):,.4g} – {px * np.exp(last.q90):,.4g}")
    c4.metric(f"P(up over next {H} bars)", f"{last.p_up:.0%}", help=f"Out-of-sample AUC {meta['direction'][0]['auc']:.2f}: barely better than a coin toss.")

    done = P.dropna(subset=["real_ret"])
    cover = float(((done.real_ret >= done.q10) & (done.real_ret <= done.q90)).mean())
    lines = [f"LightGBM expects {last.vol_lgbm:.2%} volatility over the next {H} bars, {abs(last.vol_lgbm / avg - 1):.0%} "
             f"{'above' if last.vol_lgbm > avg else 'below'} its recent average; the LSTM says {last.vol_lstm:.2%} and HAR {last.vol_har:.2%}.",
             f"Over the bars shown, the 80% range held the realised move {cover:.0%} of the time (target 80%).",
             f"The direction model gives {last.p_up:.0%} for a rise. Its out-of-sample AUC is {meta['direction'][0]['auc']:.2f}, "
             "so treat it as close to no information."]
    d, _, _ = daily_data(saved)
    band = implied_band(ticker, px, d)
    if band:
        lines.append(f"The {IMPLIED[ticker].strip('^')} at {100 * band[0]:.1f} implies an 80% range of {band[1]:,.4g} – {band[2]:,.4g}, "
                     f"{(np.log(band[2] / band[1])) / (last.q90 - last.q10):.1f} times as wide as the model's.")
    takeaways(lines)

    # Bars are plotted by position so nights and weekends leave no gaps; the axis is labelled with their times.
    view = df.iloc[-lookback:]
    x = np.arange(len(view))
    n0, n1 = x[-1], x[-1] + H
    ticks = np.linspace(0, len(view) - 1, 6).astype(int)
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.68, 0.32], vertical_spacing=0.04)
    fig.add_trace(go.Candlestick(x=x, open=view["Open"], high=view["High"], low=view["Low"], close=view["Close"], name=ticker,
                                 text=view.index.strftime("%d %b %H:%M"), hoverinfo="text+y"), 1, 1)
    fig.add_trace(go.Scatter(x=[n0, n1, n1, n0], y=[px, px * np.exp(last.q90), px * np.exp(last.q10), px], fill="toself", mode="lines",
                             line=dict(color="rgba(42,120,214,0.7)"), fillcolor="rgba(42,120,214,0.18)", name="Model 80% range"), 1, 1)
    if band:
        fig.add_trace(go.Scatter(x=[n0, n1, n1, n0], y=[px, band[2], band[1], px], mode="lines", name=f"{IMPLIED[ticker].strip('^')}-implied 80% range",
                                 line=dict(color="#EB6834", dash="dash")), 1, 1)
    pv = P.reindex(view.index)
    for name, col in [("LightGBM", "vol_lgbm"), ("LSTM", "vol_lstm"), ("HAR", "vol_har")]:
        fig.add_trace(go.Scatter(x=x, y=pv[col], name=f"{name} forecast", line=dict(color=COLORS[name], width=1.6)), 2, 1)
    fig.add_trace(go.Scatter(x=x, y=pv["real_vol"], name="Realised", line=dict(color=COLORS["Realised"], dash="dot")), 2, 1)
    fig.update_xaxes(tickvals=ticks, ticktext=[f"{view.index[i]:%d %b %H:%M}" for i in ticks], range=[-1, n1 + 1])
    fig.update_yaxes(tickformat=".1%", row=2, col=1)
    fig.update_layout(height=640, margin=dict(l=10, r=10, t=30, b=10), xaxis_rangeslider_visible=False, legend=dict(orientation="h"))
    st.plotly_chart(fig, width="stretch")
    caption("1", "Top: hourly candles with the model's 80% range for the next six bars (shaded)"
                 + (" and the range implied by the volatility index (dashed)" if band else "") + ". "
                 "Bottom: each model's forecast of six-bar volatility against what was realised (dotted), "
                 "plotted at the bar where the forecast was made.")

    rows = []
    for name, col in [("LightGBM", "vol_lgbm"), ("LSTM", "vol_lstm"), ("HAR", "vol_har")]:
        m = done[col].notna() & (done["real_vol"] > 0)
        rows.append({"model": name, "corr. with realised (shown bars)": np.corrcoef(np.log(done.loc[m, col]), np.log(done.loc[m, "real_vol"]))[0, 1],
                     "R² log vol (test period)": M.score("HAR (linear)" if name == "HAR" else name)["r2_log_vol"],
                     "QLIKE (test period, lower is better)": M.score("HAR (linear)" if name == "HAR" else name)["qlike"]})
    st.subheader("How the three volatility models compare")
    st.dataframe(pd.DataFrame(rows).set_index("model").round(3), width="stretch")
    caption("2", f"Test-period scores are from the {meta['test_from']} onwards hold-out used in training; the correlation column is "
                 "recomputed on the bars on screen. QLIKE penalises forecasts that are too low more than those that are too high.")
    st.caption(f"Last bar {df.index[-1]:%Y-%m-%d %H:%M} (exchange time) · {'live' if b.live else 'saved data'} · refreshed {pd.Timestamp.now():%H:%M:%S}")
    st.session_state["_fc"] = dict(ticker=ticker, px=float(px), last=last.to_dict(), lines=lines, view=view["Close"], cover=cover, band=band,
                                   vols=pv[["vol_lgbm", "vol_lstm", "vol_har", "real_vol"]].dropna(subset=["vol_lgbm"]))


with tab_fc:
    forecasts()

with tab_regime:
    d, live, note = daily_data(saved)
    if note and not saved:
        st.warning(note)
    rr = regime_readout(d)
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("VIX", f"{rr['vix']:.1f}", f"{rr['vix_z']:+.1f} sd vs 1-year average", delta_color="inverse")
    k2.metric("10Y – 3M Treasury spread", f"{rr['spread']:+.2f} pp", f"{rr['spread'] - rr['spread_1y']:+.2f} pp vs a year ago")
    k3.metric("SPY–TLT correlation (3 months)", f"{rr['corr']:+.2f}")
    worst = min(rr["dd"], key=rr["dd"].get)
    k4.metric(f"Deepest drawdown: {DRAWDOWN_ASSETS[worst]}", f"{rr['dd'][worst]:.1f}%")
    regime_lines = describe(rr)
    takeaways(regime_lines)

    a, b_ = st.columns(2)
    with a:
        z = vix_zscore(d)
        f = go.Figure(go.Scatter(x=z.index, y=z, line=dict(color="#2A78D6"), name="VIX z-score"))
        f.add_hrect(y0=1, y1=max(3, float(z.max())), fillcolor="#E34948", opacity=0.08, line_width=0)
        f.update_layout(height=300, margin=dict(l=10, r=10, t=30, b=10), title="VIX against its one-year history (z-score)")
        st.plotly_chart(f, width="stretch")
        caption("3", "Zero is the VIX's one-year average; the shaded band marks readings more than one standard deviation above it, "
                     "where option markets are pricing unusually large moves.")
    with b_:
        cs = curve_snapshots(d)
        f = go.Figure()
        for col, style in zip(cs.columns, ["solid", "dash", "dot"]):
            f.add_trace(go.Scatter(x=list(CURVE), y=cs[col], name=col, mode="lines+markers", line=dict(dash=style)))
        f.update_layout(height=300, margin=dict(l=10, r=10, t=30, b=10), title="Treasury yields by maturity (%)", legend=dict(orientation="h"))
        st.plotly_chart(f, width="stretch")
        caption("4", "Cboe Treasury yield indices at 3 months, 5, 10 and 30 years. A line that rises left to right is the normal shape; "
                     "comparing the three dates shows whether short or long rates moved more.")
    a, b_ = st.columns(2)
    with a:
        ts, corr = term_spread(d), stock_bond_correlation(d)
        f = make_subplots(specs=[[{"secondary_y": True}]])
        f.add_trace(go.Scatter(x=ts.index, y=ts, name="10Y – 3M spread (pp)", line=dict(color="#1BAF7A")), secondary_y=False)
        f.add_trace(go.Scatter(x=corr.index, y=corr, name="SPY–TLT correlation", line=dict(color="#8E5CD9")), secondary_y=True)
        f.add_hline(y=0, line_dash="dot", line_color="#9CA3AF")
        f.update_layout(height=300, margin=dict(l=10, r=10, t=30, b=10), title="Curve slope and the stock–bond hedge", legend=dict(orientation="h"))
        st.plotly_chart(f, width="stretch")
        caption("5", "Green: a spread below zero means an inverted curve, historically a recession warning. Purple: a negative correlation "
                     "means long Treasuries have been rising when stocks fall, so they hedge an equity book.")
    with b_:
        dd = drawdowns(d)
        f = go.Figure()
        for k, name in DRAWDOWN_ASSETS.items():
            f.add_trace(go.Scatter(x=dd.index, y=dd[k], name=name))
        f.update_layout(height=300, margin=dict(l=10, r=10, t=30, b=10), title="Drawdown from the running peak (%)", legend=dict(orientation="h"))
        st.plotly_chart(f, width="stretch")
        caption("6", "How far each asset sits below its highest close since the start of the chart. Zero means a new high.")

    st.subheader("Scheduled U.S. releases")
    cal = calendar()
    up = upcoming(cal, dt.date.today())
    if up.empty:
        st.info("The saved calendar has no future dates. Rerun the calendar update before using this table.")
    else:
        show = up.assign(date=pd.to_datetime(up["date"]).dt.strftime("%a %d %b %Y"))[["date", "time_et", "event", "period", "agency"]]
        st.dataframe(show.rename(columns={"time_et": "time (ET)"}), hide_index=True, width="stretch")
        caption("7", "From the BLS, BEA and Federal Reserve published schedules (see the About section). These releases are the usual "
                     "triggers of the volatility spikes the models try to anticipate; FOMC dates are tentative until confirmed.")
    st.caption(f"Daily data to {d.index[-1]:%Y-%m-%d} · {'live' if live else 'saved data'}")
    st.session_state["_rg"] = dict(rr=rr, lines=regime_lines, up=up)


# --- One-page PDF snapshot, built only when asked -------------------------------------------------
@st.cache_data(show_spinner=False)
def build_snapshot(tk: str, px: float, last: dict, lines: list, closes: pd.Series, vols: pd.DataFrame, band, rlines: list,
                   upcoming_rows: list, scores: list) -> bytes:
    import matplotlib.pyplot as plt

    from shared.report import chart_style, pdf_report

    chart_style()

    def date_ticks(ax, index, n=4):
        """Bars are plotted by position (no gaps for nights and weekends) and labelled with their dates."""
        pos = np.linspace(0, len(index) - 1, n).astype(int)
        ax.set_xticks(pos, [f"{index[i]:%d %b}" for i in pos], fontsize=6)

    f1, a1 = plt.subplots(figsize=(4.4, 2.4))
    n = len(closes)
    a1.plot(np.arange(n), closes.values, lw=1.2)
    a1.fill_between([n - 1, n - 1 + H], [px, px * np.exp(last["q10"])], [px, px * np.exp(last["q90"])], alpha=0.25, label="Model 80% range")
    if band:
        a1.plot([n - 1, n - 1 + H, n - 1 + H, n - 1], [px, band[2], band[1], px], ls="--", lw=1, color="#EB6834", label="Implied 80% range")
    a1.legend(fontsize=6, loc="upper left")
    date_ticks(a1, closes.index)
    f2, a2 = plt.subplots(figsize=(4.4, 2.4))
    x2 = np.arange(len(vols))
    for col, lab in [("vol_lgbm", "LightGBM"), ("vol_lstm", "LSTM"), ("vol_har", "HAR")]:
        a2.plot(x2, 100 * vols[col], lw=1, label=lab)
    a2.plot(x2, 100 * vols["real_vol"], lw=1, ls=":", color="#1BAF7A", label="Realised")
    a2.set_ylabel("6-bar volatility (%)")
    a2.legend(fontsize=6, ncols=4, loc="upper left")
    date_ticks(a2, vols.index)
    clean = [x.replace("**", "") for x in lines + rlines]
    return pdf_report(f"Market monitor — {tk}", f"Snapshot of {closes.index[-1]:%d %b %Y %H:%M} (exchange time)",
                      [("Last close", f"{px:,.4g}"), ("6-bar vol (LightGBM)", f"{last['vol_lgbm']:.2%}"),
                       ("80% range", f"{px * np.exp(last['q10']):,.4g} – {px * np.exp(last['q90']):,.4g}"), ("P(up)", f"{last['p_up']:.0%}")],
                      clean, [(f1, "Hourly closes and the 80% range of the next six bars."),
                              (f2, "Six-bar volatility forecasts of the three models against realised volatility.")],
                      [("Volatility models, test period", [["Model", "R-squared (log vol)", "QLIKE", "Bars"]] + scores),
                       ("Scheduled U.S. releases", [["Date", "Time (ET)", "Release", "Period"]] + upcoming_rows, [0.8, 0.8, 3.2, 1.4])],
                      "Yahoo Finance (prices, VIX, VXN, Cboe Treasury yield indices); BLS, BEA and Federal Reserve release schedules")


st.divider()
if st.button("Prepare a one-page PDF snapshot", key="make_pdf") and "_fc" in st.session_state and "_rg" in st.session_state:
    fc, rg = st.session_state["_fc"], st.session_state["_rg"]
    scores = [[r["model"], f"{r['r2_log_vol']:.3f}", f"{r['qlike']:.3f}", f"{r['n']:,}"] for r in meta["volatility"]]
    up_rows = [[f"{x.date:%d %b}", x.time_et, x.event, x.period] for x in rg["up"].itertuples()][:6]
    with st.spinner("Building the snapshot..."):
        pdf = build_snapshot(fc["ticker"], fc["px"], fc["last"], fc["lines"], fc["view"], fc["vols"], fc["band"], rg["lines"], up_rows, scores)
    st.download_button("Download the PDF", pdf, file_name=f"market_monitor_{fc['ticker'].replace('=', '').replace('^', '').lower()}.pdf",
                       mime="application/pdf", key="get_pdf")

cone = {r["instrument"]: r for r in meta["implied_vs_model"]}
about(
    method=[
        f"Features use only information up to each bar: lagged returns scaled by 120-bar volatility, realised volatility over 6, 24 and "
        f"120 bars, bar range, RSI, distance to the 24-bar average, volume surprise, hour, weekday and gaps. One model serves all ten "
        f"instruments through an instrument code.",
        f"Volatility of the next {H} bars: LightGBM on all features, an LSTM over the last {meta['seq_len']} bars (run through ONNX), and the "
        "HAR benchmark (a regression on 6, 24 and 120-bar realised volatility).",
        "80% price range: LightGBM quantile regressions at 10% and 90% of the scaled six-bar return. Direction: a LightGBM classifier.",
        f"Training split by time ({meta['data_from']} to {meta['data_to']}): the first 70% of hours to fit, the rest to score, with a two-day "
        "gap; the saved models are then refitted on all the data.",
        f"Implied range: last close of the VIX (SPY) or VXN (QQQ) scaled to six regular-session bars. In the test period it covered "
        f"{cone['SPY']['coverage_implied']:.0%} of SPY's moves against {cone['SPY']['coverage_model']:.0%} for the model, with a range "
        f"{cone['SPY']['width_implied_pct'] / cone['SPY']['width_model_pct']:.1f} times as wide: implied volatility includes overnight risk "
        "and a premium, so it overstates hour-ahead moves.",
        "Regime gauges are computed from daily closes: VIX z-score over one year, Cboe Treasury yields, 63-day SPY–TLT correlation and drawdowns.",
    ],
    sources=[
        ("Prices, VIX, VXN and Treasury yield indices — Yahoo Finance", "https://finance.yahoo.com/"),
        ("Release schedule — U.S. Bureau of Labor Statistics", "https://www.bls.gov/schedule/"),
        ("Release schedule — U.S. Bureau of Economic Analysis", "https://www.bea.gov/news/schedule"),
        ("FOMC meeting calendar — Federal Reserve", "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm"),
    ],
    data_note=f"models trained {meta['trained']}; saved bars to {meta['data_to']}; release calendar retrieved {calendar().attrs['retrieved']}.",
    limitations=[
        "Yahoo Finance data are delayed for most instruments and its free service can rate-limit; the app then shows saved data and says so.",
        f"The direction model is close to a coin toss (AUC {meta['direction'][0]['auc']:.2f}); it is shown to make that point, not to be used.",
        "Per-instrument accuracy varies widely; single stocks such as AAPL and TSLA are the hardest to forecast.",
    ],
)
