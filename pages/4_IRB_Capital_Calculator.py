"""IRB Capital Calculator: the Basel IRB formula from PD to risk-weighted assets, step by step for one loan and in full for a
portfolio (two built-in books or your own CSV), with PD and LGD shocks and the 72.5% output floor."""
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from shared.irb import (ASSET_CLASSES, OUTPUT_FLOOR, PD_FLOOR, SA_RISK_WEIGHT, WHOLESALE, irb, portfolio_capital, summary, validate,
                        worked_steps)
from shared.ui import about, caption, takeaways

DATA = Path(__file__).resolve().parents[1] / "data" / "irb"
st.set_page_config(page_title="IRB Capital Calculator", layout="wide")
COLORS = dict(zip(ASSET_CLASSES, ["#2A78D6", "#8E5CD9", "#1BAF7A", "#EDA100", "#EB6834"]))
BOOKS = {"60 U.S. corporates (Merton PDs)": "corporate_book.csv", "Consumer book, 12 rating grades": "consumer_book.csv"}


@st.cache_data
def book(file: str) -> pd.DataFrame:
    return pd.read_csv(DATA / file)


@st.cache_data
def template_csv() -> bytes:
    return (DATA / "portfolio_template.csv").read_bytes()


st.title("IRB Capital Calculator")
st.caption("Basel internal-ratings-based (IRB) risk weights for corporates, SMEs, mortgages, credit cards and other retail, "
           "at the 99.9% confidence level of the regulatory formula. RWA and capital in USD millions unless stated. Not regulatory advice.")
tab_one, tab_book = st.tabs(["One exposure", "Portfolio"])

# --- One exposure -----------------------------------------------------------------------------------------
with tab_one:
    c1, c2, c3, c4, c5 = st.columns(5)
    ac = c1.selectbox("Asset class", ASSET_CLASSES, key="ac")
    pd_pct = c2.number_input("PD (%)", min_value=0.03, max_value=99.0, value=1.0, step=0.1, format="%.2f", key="pd")
    lgd_pct = c3.number_input("LGD (%)", min_value=0.0, max_value=100.0, value=45.0, step=5.0, key="lgd")
    ead = c4.number_input("EAD (USD)", min_value=0.0, value=1_000_000.0, step=100_000.0, format="%.0f", key="ead")
    maturity = c5.number_input("Maturity (years)", min_value=1.0, max_value=5.0, value=2.5, step=0.5, key="m",
                               disabled=ac not in WHOLESALE, help="Only corporate exposures get a maturity adjustment.")
    sales = 50.0
    if ac == "SME corporate":
        sales = st.slider("Annual sales (EUR million)", 5, 50, 10, key="sales",
                          help="SMEs with sales below EUR 50 million get a lower correlation, down to 4 points less at EUR 5 million.")
    p, lgd = pd_pct / 100, lgd_pct / 100
    e = {k: float(v) for k, v in irb(p, lgd, ac, maturity, sales).items()}
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Risk weight", f"{e['RW']:.1%}")
    m2.metric("RWA", f"USD {e['RW'] * ead:,.0f}")
    m3.metric("Capital (8% of RWA)", f"USD {e['K'] * ead:,.0f}")
    m4.metric("Expected loss", f"USD {e['EL_rate'] * ead:,.0f}")
    takeaways([
        f"A PD of {pd_pct:.2f}% sets an asset correlation of {e['R']:.1%}; a 1-in-1,000-year downturn pushes it to a stressed PD of "
        f"**{e['stressed_PD']:.1%}**.",
        f"Capital covers the loss between that stressed PD and the expected {pd_pct:.2f}%: K = {lgd_pct:.0f}% × "
        f"({e['stressed_PD']:.2%} − {pd_pct:.2f}%)" + (f" × {e['MA']:.3f} maturity adjustment" if ac in WHOLESALE else "")
        + f" = **{e['K']:.2%}** of exposure, a risk weight of {e['RW']:.0%}.",
        f"Expected loss ({e['EL_rate']:.2%} of exposure) is not in K: banks cover it with provisions, and capital is for the unexpected part.",
    ])
    left, right = st.columns([1, 1])
    with left:
        st.subheader("The formula, step by step")
        st.dataframe(worked_steps(p, lgd, ead, ac, maturity, sales), hide_index=True, width="stretch")
    with right:
        st.subheader("Risk weight against PD by asset class")
        grid = np.geomspace(0.0003, 0.3, 120)
        fig = go.Figure()
        for a in ASSET_CLASSES:
            fig.add_scatter(x=100 * grid, y=100 * irb(grid, lgd, a, maturity, sales)["RW"], name=a, line=dict(color=COLORS[a], width=3 if a == ac else 1.5))
        fig.add_scatter(x=[pd_pct], y=[100 * e["RW"]], mode="markers", marker=dict(size=12, color=COLORS[ac], line=dict(color="white", width=2)),
                        name="This exposure")
        fig.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=10), xaxis=dict(type="log", title="PD (%)"), yaxis_title="risk weight (%)",
                          legend=dict(orientation="h"))
        st.plotly_chart(fig, width="stretch")
        caption("1", f"Risk weight at {lgd_pct:.0f}% LGD. The curves flatten as PD rises: correlation falls with PD and, at high PDs, more of "
                     "the loss is expected and left to provisions. Mortgages carry a fixed 15% correlation and climb the fastest.")

    st.subheader("What moves the RWA")
    base_rwa = e["RW"] * ead
    shocks = [("PD doubled", 2 * p, lgd, maturity), ("PD halved", p / 2, lgd, maturity),
              ("LGD +10 points", p, min(lgd + 0.10, 1), maturity), ("LGD −10 points", p, max(lgd - 0.10, 0), maturity)]
    if ac in WHOLESALE:
        shocks += [("Maturity 1 year", p, lgd, 1.0), ("Maturity 5 years", p, lgd, 5.0)]
    sens = pd.DataFrame([{"shock": s, "RWA change (%)": 100 * (float(irb(min(pp, 0.9999), ll, ac, mm, sales)["RW"]) * ead / base_rwa - 1) if base_rwa else 0.0}
                         for s, pp, ll, mm in shocks])
    fig = go.Figure(go.Bar(x=sens["RWA change (%)"], y=sens["shock"], orientation="h",
                           marker_color=["#E34948" if v > 0 else "#1BAF7A" for v in sens["RWA change (%)"]]))
    fig.update_layout(height=260, margin=dict(l=10, r=10, t=10, b=10), xaxis_title="change in RWA (%)", yaxis=dict(autorange="reversed"))
    st.plotly_chart(fig, width="stretch")
    caption("2", "Each bar changes one input and keeps the rest. RWA moves one for one with LGD, but less than one for one with PD "
                 "because the capital curve is concave: doubling the PD does not double the capital.")

# --- Portfolio --------------------------------------------------------------------------------------------
with tab_book:
    src = st.radio("Portfolio", list(BOOKS) + ["Upload a CSV"], horizontal=True, key="src")
    problems: list[str] = []
    if src == "Upload a CSV":
        u1, u2 = st.columns([3, 1])
        up = u1.file_uploader("CSV with columns name, asset_class, pd, lgd, ead (USD m), maturity, sales_eur_m", type="csv", key="upload")
        u2.download_button("Download the template", template_csv(), file_name="irb_portfolio_template.csv", mime="text/csv")
        raw = pd.read_csv(up) if up is not None else pd.read_csv(DATA / "portfolio_template.csv")
        if up is None:
            st.info("Showing the template until a file is uploaded. PD and LGD go in as decimals (0.01 = 1%); "
                    f"asset_class must be one of: {', '.join(ASSET_CLASSES)}.")
    else:
        raw = book(BOOKS[src])
    df, problems = validate(raw)
    for msg in problems:
        st.warning(msg)
    if df.empty:
        st.stop()

    s1, s2, s3 = st.columns(3)
    pd_mult = s1.slider("PD multiplier", 0.5, 3.0, 1.0, 0.1, key="pd_mult", help="Scales every PD, as in a downturn or a recalibration.")
    lgd_shift = s2.slider("LGD shift (points)", -20, 20, 0, 1, key="lgd_shift")
    floor_on = s3.toggle("Apply PD floors", value=True, key="floors",
                         help="5 bp for corporates, mortgages and other retail; 10 bp for revolving retail (Basel III).")
    with st.expander("Standardised-approach risk weights (for the output floor)"):
        cols = st.columns(len(ASSET_CLASSES))
        sa_rw = {a: cols[i].number_input(a, 0.0, 2.5, SA_RISK_WEIGHT[a], 0.05, key=f"sa_{i}") for i, a in enumerate(ASSET_CLASSES)}
        st.caption("Simplified: unrated corporates 100%, SMEs 85%, regulatory retail 75%, and one mortgage weight that in the full rules "
                   "depends on the loan-to-value ratio. Set them to match your book.")

    cap = portfolio_capital(df, pd_mult, lgd_shift / 100, floor_on, sa_rw)
    base = summary(portfolio_capital(df, 1.0, 0.0, floor_on, sa_rw))
    sm = summary(cap)
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("EAD", f"{sm['ead']:,.1f}")
    k2.metric("IRB RWA", f"{sm['rwa']:,.1f}", f"{100 * (sm['rwa'] / base['rwa'] - 1):+.1f}% vs unshocked" if (pd_mult != 1 or lgd_shift) else None,
              delta_color="inverse")
    k3.metric("RWA density", f"{sm['density']:.1%}")
    k4.metric("Capital (8% of RWA)", f"{sm['capital_8pct']:,.2f}")
    k5.metric("Expected loss", f"{sm['el']:,.2f}")

    top = cap.sort_values("rwa", ascending=False)
    share5 = top["rwa"].head(5).sum() / sm["rwa"]
    lines = [f"The book has EAD of USD {sm['ead']:,.1f}m and IRB RWA of USD {sm['rwa']:,.1f}m, a density of **{sm['density']:.0%}** at an "
             f"exposure-weighted PD of {sm['avg_pd']:.2%}.",
             f"The five largest RWA consumers ({', '.join(top['name'].head(5))}) account for {share5:.0%} of the total.",
             (f"The output floor **binds**: 72.5% of the standardised RWA (USD {sm['floor']:,.1f}m) exceeds the IRB figure, so the bank would "
              f"hold capital on USD {sm['rwa_after_floor']:,.1f}m." if sm["floor_binds"] else
              f"The output floor does not bind: IRB RWA are {sm['rwa'] / sm['rwa_sa']:.0%} of the standardised figure, above the 72.5% floor.")]
    if pd_mult != 1 or lgd_shift:
        lines.append(f"With PDs × {pd_mult:.1f} and LGD {lgd_shift:+d} points, RWA move {100 * (sm['rwa'] / base['rwa'] - 1):+.1f}% "
                     f"and expected loss {100 * (sm['el'] / base['el'] - 1):+.1f}%.")
    takeaways(lines)

    left, right = st.columns([3, 2])
    with left:
        show = top.head(20)
        fig = go.Figure(go.Bar(x=show["rwa"], y=show["name"], orientation="h", marker_color=[COLORS[a] for a in show["asset_class"]],
                               customdata=np.c_[100 * show["pd_used"], 100 * show["RW"]],
                               hovertemplate="%{y}<br>RWA %{x:,.1f}<br>PD %{customdata[0]:.2f}%<br>RW %{customdata[1]:.0f}%<extra></extra>"))
        fig.update_layout(height=520, margin=dict(l=10, r=10, t=30, b=10), title="Largest RWA by exposure (USD m)", yaxis=dict(autorange="reversed"))
        st.plotly_chart(fig, width="stretch")
        caption("3", "The exposures that consume the most capital. Colour shows the asset class; hover for the PD and risk weight used.")
    with right:
        fig = go.Figure(go.Bar(x=["IRB", "Standardised", "Floor (72.5% of SA)"], y=[sm["rwa"], sm["rwa_sa"], sm["floor"]],
                               marker_color=["#2A78D6", "#9CA3AF", "#EDA100"], text=[f"{v:,.0f}" for v in [sm["rwa"], sm["rwa_sa"], sm["floor"]]],
                               textposition="outside"))
        fig.update_layout(height=520, margin=dict(l=10, r=10, t=30, b=10), title="RWA under each approach (USD m)")
        st.plotly_chart(fig, width="stretch")
        caption("4", "Since Basel III, a bank's IRB RWA cannot fall below 72.5% of what the standardised approach would give. "
                     "When the blue bar is below the yellow one, the floor sets the capital.")

    st.subheader("Exposures")
    table = cap[["name", "asset_class", "pd_used", "lgd_used", "ead", "maturity", "R", "RW", "rwa", "el"]].rename(columns={
        "pd_used": "PD", "lgd_used": "LGD", "ead": "EAD", "R": "correlation", "RW": "risk weight", "rwa": "RWA", "el": "EL"})
    st.dataframe(table, hide_index=True, width="stretch",
                 column_config={c: st.column_config.NumberColumn(format="percent") for c in ["PD", "LGD", "correlation", "risk weight"]})
    if src == "Consumer book, 12 rating grades":
        st.caption("All twelve grades are treated as other retail. The source notebook splits revolving loans out as QRRE, "
                   "which gives about 1% less RWA for the same grades.")
    st.session_state["_irb"] = dict(src=src, sm=sm, lines=lines, top=top[["name", "asset_class", "pd_used", "RW", "rwa"]].head(10),
                                    shocks=(pd_mult, lgd_shift, floor_on))


# --- One-page PDF, built only when asked -----------------------------------------------------------------
@st.cache_data(show_spinner=False)
def build_report(ex: dict, ex_steps: list, port: dict | None) -> bytes:
    import matplotlib.pyplot as plt

    from shared.report import chart_style, pdf_report

    chart_style()
    f1, a1 = plt.subplots(figsize=(4.4, 2.5))
    grid = np.geomspace(0.0003, 0.3, 120)
    for a in ASSET_CLASSES:
        a1.plot(100 * grid, 100 * irb(grid, ex["lgd"], a, ex["m"], ex["sales"])["RW"], lw=2.2 if a == ex["ac"] else 1, label=a, color=COLORS[a])
    a1.scatter([100 * ex["pd"]], [100 * ex["rw"]], s=30, color=COLORS[ex["ac"]], zorder=5)
    a1.set_xscale("log")
    a1.set_xticks([0.03, 0.1, 0.3, 1, 3, 10, 30], ["0.03", "0.1", "0.3", "1", "3", "10", "30"])
    a1.set_xlabel("PD (%)"); a1.set_ylabel("risk weight (%)"); a1.legend(fontsize=5.5)
    figs = [(f1, f"Risk weight against PD at {ex['lgd']:.0%} LGD; the dot is the exposure on the left.")]
    tables = [("One exposure, step by step", [["Step", "Quantity", "Value", "As %"]] + ex_steps, [0.5, 3.2, 1.2, 0.8])]
    lines = [x.replace("**", "") for x in ex["lines"]]
    metrics = [("Risk weight", f"{ex['rw']:.1%}"), ("RWA", f"USD {ex['rw'] * ex['ead']:,.0f}"),
               ("Capital (8%)", f"USD {ex['k'] * ex['ead']:,.0f}"), ("Expected loss", f"USD {ex['el'] * ex['ead']:,.0f}")]
    if port:
        f2, a2 = plt.subplots(figsize=(4.4, 2.5))
        t = port["top"]
        a2.barh(t["name"][::-1], t["rwa"][::-1], color=[COLORS[a] for a in t["asset_class"][::-1]])
        a2.set_xlabel("RWA (USD m)"); a2.tick_params(axis="y", labelsize=6)
        figs.append((f2, f"Largest RWA in the portfolio ({port['src']})."))
        sm = port["sm"]
        tables.append(("Portfolio", [["Measure", "USD m"], ["EAD", f"{sm['ead']:,.1f}"], ["IRB RWA", f"{sm['rwa']:,.1f}"],
                                     ["Standardised RWA", f"{sm['rwa_sa']:,.1f}"], ["Output floor (72.5% of SA)", f"{sm['floor']:,.1f}"],
                                     ["RWA after the floor", f"{sm['rwa_after_floor']:,.1f}"], ["Expected loss", f"{sm['el']:,.2f}"]], [3, 1]))
        lines += [x.replace("**", "") for x in port["lines"]]
    return pdf_report("IRB capital report", f"{ex['ac']}, PD {ex['pd']:.2%}, LGD {ex['lgd']:.0%}" + (f"; portfolio: {port['src']}" if port else ""),
                      metrics, lines, figs, tables, "Basel Framework CRE31 and CRE32 (Bank for International Settlements); example books from the "
                      "notebook portfolio")


st.divider()
if st.button("Prepare a one-page PDF report", key="make_pdf"):
    ex = dict(ac=ac, pd=p, lgd=lgd, ead=ead, m=maturity, sales=sales, rw=e["RW"], k=e["K"], el=e["EL_rate"],
              lines=[f"A PD of {pd_pct:.2f}% gives a {e['R']:.1%} correlation, a {e['stressed_PD']:.1%} stressed PD and K = {e['K']:.2%}.",
                     f"Risk weight {e['RW']:.0%}: RWA USD {e['RW'] * ead:,.0f} on an exposure of USD {ead:,.0f}."])
    steps = worked_steps(p, lgd, ead, ac, maturity, sales, plain=True).astype(str).values.tolist()
    port = st.session_state.get("_irb")
    with st.spinner("Building the report..."):
        pdf = build_report(ex, steps, port)
    st.download_button("Download the PDF", pdf, file_name="irb_capital_report.pdf", mime="application/pdf", key="get_pdf")

about(
    method=[
        "Asset correlation: corporates 12%–24% falling with PD; SMEs up to 4 points lower for sales between EUR 5 and 50 million; "
        "residential mortgages 15%; qualifying revolving retail 4%; other retail 3%–16% falling with PD.",
        "Stressed PD from the Vasicek one-factor model at 99.9%: Φ((Φ⁻¹(PD) + √R · Φ⁻¹(0.999)) / √(1 − R)).",
        "K = LGD × (stressed PD − PD) × maturity adjustment; the adjustment (1 + (M − 2.5) b) / (1 − 1.5 b), with "
        "b = (0.11852 − 0.05478 ln PD)², applies to corporates only. Risk weight = 12.5 × K and RWA = risk weight × EAD.",
        "PD floors of 5 bp (10 bp for revolving retail) and the 72.5% output floor follow the Basel III final reforms; the 1.06 scaling "
        "factor of Basel II is not applied.",
        "The corporate book takes PDs from a Merton model on each company's equity (LGD 40%, maturity 3 years); the consumer book is "
        "the twelve-grade master scale of a gradient-boosting PD model on 92,254 test loans (LGD 65%).",
    ],
    sources=[
        ("IRB risk-weight functions — Basel Framework CRE31", "https://www.bis.org/basel_framework/chapter/CRE/31.htm"),
        ("PD floors and IRB parameters — Basel Framework CRE32", "https://www.bis.org/basel_framework/chapter/CRE/32.htm"),
        ("An explanatory note on the IRB risk weight functions — BCBS (2005)", "https://www.bis.org/bcbs/irbriskweight.htm"),
        ("Basel III: Finalising post-crisis reforms — BCBS (2017)", "https://www.bis.org/bcbs/publ/d424.htm"),
    ],
    data_note="formulas are static; the two example books were computed in the source notebooks.",
    limitations=[
        "Standardised risk weights are simplified (one weight per asset class) and should be set to match the book.",
        "LGD floors, double-default treatment, specialised lending slotting and purchased receivables are not modelled.",
    ],
)
