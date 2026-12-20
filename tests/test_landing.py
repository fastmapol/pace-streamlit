from pathlib import Path
from streamlit.testing.v1 import AppTest

ROOT=Path(__file__).resolve().parents[1]

def test_landing():
    app=AppTest.from_file(str(ROOT/"app.py"),default_timeout=30).run()
    assert not app.exception
    assert app.title[0].value=="MAPOL Visualization Lab"
    assert {b.label for b in app.button} >= {"Open Validation Explorer","Open Optics Lab"}
