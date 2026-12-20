"""MAPOL Visualization Lab: navigation only."""
from pathlib import Path
import streamlit as st
ROOT=Path(__file__).resolve().parent
st.set_page_config(page_title="MAPOL Visualization Lab",layout="wide")
TOOLS=[
    dict(title="Narwhal Validation Explorer",path="apps/narwhal/app.py",slug="narwhal",description="PACE / AERONET validation, matchup analysis and RGB imagery.",logo="apps/narwhal/assets/logo.png"),
    dict(title="Prism Optics Lab",path="apps/prism/app.py",slug="prism",description="Single scattering, aerosol microphysics, Mie efficiencies and Mueller matrices.",logo="apps/prism/assets/logo.svg"),
]
def landing():
    st.title("MAPOL Visualization Lab")
    st.caption("Interactive scientific exploration and visualization")
    for start in range(0,len(TOOLS),3):
        batch=TOOLS[start:start+3]
        for col,t,page in zip(st.columns(len(batch)),batch,pages[start:start+3]):
            with col:
                with st.container(border=True):
                    local=ROOT/t["logo"]
                    if local.exists(): st.image(str(local),width=240)
                    st.subheader(t["title"])
                    st.write(t["description"])
                    st.page_link(page,label="Open "+t["title"],use_container_width=True)
    st.caption("Research applications; results are preliminary.")
home=st.Page(landing,title="MAPOL Visualization Lab",default=True)
pages=[st.Page(t["path"],title=t["title"],url_path=t["slug"]) for t in TOOLS]
st.navigation([home,*pages]).run()
