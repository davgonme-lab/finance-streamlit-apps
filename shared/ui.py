"""Pieces shared by every page: the list of apps shown on the home page and the "About this app" section."""
from __future__ import annotations

from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]

# One entry per page. The home page only lists pages whose file exists, so the repository can grow one app at a time.
APPS = [
    {"page": "pages/1_Multi-Currency_Bond_Portfolio.py", "title": "Multi-Currency Bond Portfolio",
     "summary": "Twelve bonds in five currencies valued off official curves; shock each curve and exchange rate and see P&L, "
                "key-rate DV01 and historical VaR update."},
    {"page": "pages/2_FX_Forward_Calculator.py", "title": "FX Forward Calculator",
     "summary": "USD/COP and EUR/COP forwards with value dates on three holiday calendars, forward points, implied devaluation "
                "in three conventions, a two-way quote, NDF settlement and mark-to-market."},
]


def available_apps() -> list[dict]:
    return [a for a in APPS if (ROOT / a["page"]).exists()]


def about(method: list[str], sources: list[tuple[str, str]], data_note: str, limitations: list[str]) -> None:
    """A collapsible section at the bottom of a page: how the numbers are produced, where the data come from, and what to keep in mind."""
    st.divider()
    with st.expander("About this app", expanded=False):
        st.markdown("**Method**")
        st.markdown("\n".join(f"- {m}" for m in method))
        st.markdown("**Data sources**")
        st.markdown("\n".join(f"- [{name}]({url})" for name, url in sources))
        st.markdown(f"**Data as of:** {data_note}")
        st.markdown("**Limitations**")
        st.markdown("\n".join(f"- {x}" for x in limitations + ["Research and teaching tool, not investment advice."]))


def caption(number: str, text: str) -> None:
    """A numbered figure caption that tells the reader how to read the chart above it."""
    st.caption(f"**Fig {number}.** {text}")


def takeaways(lines: list[str]) -> None:
    """A short box of sentences written from the current results. Descriptive only, never advice."""
    with st.container(border=True):
        st.markdown("**What the numbers say**")
        st.markdown("\n".join(f"- {x}" for x in lines))
