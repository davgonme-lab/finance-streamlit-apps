"""Pieces shared by every page: the app list for the home page, the "What the numbers say" box, figure captions and the
"About this app" section."""
from __future__ import annotations

import ast
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]

def available_apps() -> list[dict]:
    """Every page in pages/, in file order. Each page opens with a docstring "Title: what it does", so adding an
    app never means editing this file or the home page."""
    apps = []
    for f in sorted((ROOT / "pages").glob("*.py"), key=lambda p: int(p.name.split("_", 1)[0])):
        doc = " ".join((ast.get_docstring(ast.parse(f.read_text(encoding="utf-8"))) or f.stem).split())
        title, _, summary = doc.partition(": ")
        apps.append({"page": f"pages/{f.name}", "title": title, "summary": summary[:1].upper() + summary[1:]})
    return apps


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
