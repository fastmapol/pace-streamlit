"""MAPOL Visualization Lab: lightweight launcher for independent apps."""
from pathlib import Path
import runpy
import sys
import streamlit as st

ROOT = Path(__file__).resolve().parent
TOOLS = [
    dict(title="Validation Explorer", path="apps/narwhal/app.py", slug="narwhal",
         description="PACE / AERONET validation, matchup analysis and RGB imagery.",
         logo="apps/narwhal/assets/logo.png"),
    dict(title="Optics Lab", path="apps/prism/app.py", slug="prism",
         description="Single scattering, aerosol microphysics and polarization.",
         logo="apps/prism/assets/logo.png"),
]
KEY = "_mapol_selected_tool"

def choose(slug):
    st.session_state[KEY] = slug

def landing():
    st.title("MAPOL Visualization Lab")
    for start in range(0, len(TOOLS), 3):
        batch = TOOLS[start:start+3]
        for col, tool in zip(st.columns(len(batch)), batch):
            with col:
                try:
                    from PIL import Image
                    with Image.open(ROOT / tool["logo"]) as im:
                        st.image(im.convert("RGB"), width=144)
                except Exception:
                    # A missing or unsupported illustration must not block navigation.
                    pass
                st.subheader(tool["title"])
                st.write(tool["description"])
                st.button("Open " + tool["title"], key="open_" + tool["slug"],
                          on_click=choose, args=(tool["slug"],), use_container_width=True)

def main():
    st.set_page_config(page_title="MAPOL Visualization Lab", layout="wide")
    st.session_state["_mapol_hub_active"] = True
    selected = next((t for t in TOOLS if t["slug"] == st.session_state.get(KEY)), None)
    if selected is None:
        landing()
        return
    st.sidebar.button("← Back to MAPOL Visualization Lab", key="_mapol_home",
                      on_click=choose, args=(None,))
    target = ROOT / selected["path"]
    original_path = sys.path[:]
    try:
        sys.path.insert(0, str(target.parent))
        runpy.run_path(str(target), run_name="__main__")
    except Exception as exc:
        st.error(f'{selected["title"]} could not load: {type(exc).__name__}: {exc}')
        st.caption("Use the sidebar to return to the landing page.")
    finally:
        sys.path[:] = original_path

if __name__ == "__main__":
    main()
