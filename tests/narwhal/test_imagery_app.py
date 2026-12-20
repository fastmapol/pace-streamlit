"""Streamlit state/widget smoke test with local synthetic RGB, no network."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd
from PIL import Image
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "apps" / "narwhal"))
from imagery.gibs import png_bytes


class ImageryAppTest(unittest.TestCase):
    def test_review_workflow(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "test.csv"
            pd.DataFrame(dict(station=["A","A","B"],latitude=[2,2,5],longitude=[101,101,0],
                              time=["2026-08-01T01:00:00Z","2026-08-02T02:00:00Z","2026-08-03T03:00:00Z"],
                              reference=[.1,.2,.3],satellite=[.2,.22,.8],surface=["land"]*3)).to_csv(path,index=False)
            def fake_rgb(date, layer, bbox, width, height):
                return png_bytes(Image.new("RGB",(width,height),"#5e798a"))
            with patch.dict(os.environ, {"MAPOL_DATA_DIR":temp}), patch("imagery.viewer.fetch_rgb",side_effect=fake_rgb) as fetch:
                app=AppTest.from_file(str(ROOT/"apps/narwhal/app.py"),default_timeout=20).run()
                self.assertFalse(app.exception)
                self.assertEqual(fetch.call_count,0)
                # Sidebar station search opens review queue; two same-station matchups.
                app.selectbox(key="station_search").set_value("A").run()
                self.assertFalse(app.exception)
                self.assertEqual(app.session_state["rgb_uid"],"0")
                self.assertEqual(fetch.call_count,1)
                app.button(key="rgb_next").click().run()
                self.assertFalse(app.exception)
                self.assertEqual(app.session_state["rgb_uid"],"1")
                self.assertEqual(fetch.call_count,2)
                app.selectbox(key="rgb_scope").set_value("Worst |error|").run()
                self.assertFalse(app.exception)
                self.assertEqual(app.session_state["rgb_uid"],"2")
                app.selectbox(key="rgb_scope").set_value("Best |error|").run()
                self.assertFalse(app.exception)
                self.assertEqual(app.session_state["rgb_uid"],"1")
                # Simulate exact Plotly selection callback output; UI must follow row, not station mean.
                app.session_state["rgb_review_ids"]=["0"]
                app.session_state["rgb_uid"]="0"
                app.session_state["rgb_reset_scope"]=True
                app.run()
                self.assertFalse(app.exception)
                self.assertEqual(app.session_state["rgb_uid"],"0")
                # Changing image extent is cached independently of matchup and changes source bbox.
                app.selectbox(key="rgb_extent").set_value("25 × 25 km").run()
                self.assertFalse(app.exception)
                self.assertEqual(fetch.call_args.args[-2:],(900,900))
                self.assertEqual(app.session_state["rgb_uid"],"0")
                app.toggle(key="rgb_enabled").set_value(False).run()
                self.assertFalse(app.exception)
                before=fetch.call_count
                app.selectbox(key="rgb_layer").set_value("HARP2_PACE_True_Color").run()
                self.assertFalse(app.exception)
                self.assertEqual(fetch.call_count,before)


if __name__ == "__main__":
    unittest.main()
