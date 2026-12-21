"""MAPOL Visualization Lab: lightweight launcher for independent apps."""
from pathlib import Path
import runpy
import sys
import streamlit as st

ROOT = Path(__file__).resolve().parent
TOOLS = [
    dict(title="Validation Explorer", path="apps/narwhal/app.py", slug="narwhal",
         description="AERONET · Satellite validation"),
    dict(title="Optics Lab", path="apps/prism/app.py", slug="prism",
         description="Scattering · Aerosol optics"),
]
KEY = "_mapol_selected_tool"

def choose(slug):
    st.session_state[KEY] = slug

def landing():
    st.title("MAPOL Visualization Lab")
    st.markdown("""<style>
.st-key-open_narwhal button, .st-key-open_prism button {
    min-height: 140px; border-radius: 14px; position: relative;
    flex-direction: column; justify-content: flex-start; padding: 14px 8px;
    gap: 12px; border: 1px solid rgba(128,128,128,.22);
}
.st-key-open_narwhal button::before, .st-key-open_prism button::before {
    content: ""; width: 32px; height: 32px; display: block;
    background: center / contain no-repeat;
}
.st-key-open_narwhal button::before { background-image: url("data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%20viewBox%3D%220%200%2032%2032%22%20fill%3D%22none%22%20stroke%3D%22%23666%22%20stroke-width%3D%222.5%22%3E%3Ccircle%20cx%3D%2216%22%20cy%3D%2216%22%20r%3D%2213%22%2F%3E%3Cellipse%20cx%3D%2216%22%20cy%3D%2216%22%20rx%3D%226%22%20ry%3D%2213%22%2F%3E%3Cpath%20d%3D%22M3%2016h26M16%203v26%22%2F%3E%3C%2Fsvg%3E"); }
.st-key-open_prism button::before { background-image: url("data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%20viewBox%3D%220%200%2032%2032%22%20fill%3D%22none%22%20stroke%3D%22%23666%22%20stroke-width%3D%222.5%22%3E%3Cellipse%20cx%3D%2216%22%20cy%3D%2216%22%20rx%3D%2215%22%20ry%3D%226%22%20transform%3D%22rotate(45%2016%2016)%22%2F%3E%3Cellipse%20cx%3D%2216%22%20cy%3D%2216%22%20rx%3D%2215%22%20ry%3D%226%22%20transform%3D%22rotate(-45%2016%2016)%22%2F%3E%3C%2Fsvg%3E"); }
.st-key-open_narwhal button p, .st-key-open_prism button p { font-size: 0; }
.st-key-open_narwhal button p::after, .st-key-open_prism button p::after {
    font-size: 20px; font-weight: 600;
}
.st-key-open_narwhal button p::after { content: "Validation Explorer"; }
.st-key-open_prism button p::after { content: "Optics Lab"; }
.st-key-open_narwhal button::after, .st-key-open_prism button::after {
    font-size: 14px; font-weight: 400; opacity: .75; margin-top: auto;
}
.st-key-open_narwhal button::after { content: "AERONET · Satellite validation"; }
.st-key-open_prism button::after { content: "Scattering · Aerosol optics"; }
</style>""", unsafe_allow_html=True)
    for col, tool in zip(st.columns(len(TOOLS)), TOOLS):
        with col:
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
