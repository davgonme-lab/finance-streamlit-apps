"""Finance and risk apps: landing page."""
import streamlit as st

from shared.ui import available_apps

st.set_page_config(page_title="Finance & Risk Apps", layout="wide")
st.title("Finance & Risk Apps")
st.write("Interactive tools that turn quantitative finance models into something a risk or treasury team can use every day. "
         "Each app reproduces the numbers of a research notebook and lets you change the inputs.")

apps = available_apps()
if not apps:
    st.info("The first app is on its way.")
for app in apps:
    with st.container(border=True):
        st.page_link(app["page"], label=f"**{app['title']}**")
        st.write(app["summary"])
st.caption("Built with public, free data. Not investment advice.")
