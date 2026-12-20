from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]

def test_landing():
    for entry in ("app.py", "explorer/app.py"):
        app = AppTest.from_file(str(ROOT / entry), default_timeout=30).run()
        assert not app.exception
        assert app.title[0].value == "MAPOL Visualization Lab"
        assert {b.label for b in app.button} >= {"Open Validation Explorer", "Open Optics Lab"}

def test_navigation_roundtrip():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    # Replace scientific scripts for this routing test only.
    with patch("runpy.run_path", return_value={}) as launch:
        app.button(key="open_narwhal").click().run()
        assert not app.exception
        assert launch.call_args.args[0].endswith("apps/narwhal/app.py")
    app.button(key="_mapol_home").click().run()
    assert app.title[0].value == "MAPOL Visualization Lab"
    with patch("runpy.run_path", return_value={}) as launch:
        app.button(key="open_prism").click().run()
        assert not app.exception
        assert launch.call_args.args[0].endswith("apps/prism/app.py")
