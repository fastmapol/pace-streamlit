import sys
import unittest
from io import BytesIO
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pandas as pd
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "apps" / "narwhal"))

from imagery.geometry import image_xy, scene_bbox, split_bbox
from imagery.gibs import annotate_rgb, fetch_rgb, png_bytes, wms_url
from imagery.review import active_uid, review_rows
from imagery.worldview import worldview_url


class Response(BytesIO):
    def __init__(self, data, content_type="image/png"):
        super().__init__(data)
        self.headers = {"Content-Type": content_type}


class ImageryTest(unittest.TestCase):
    def test_regional_extent_and_url(self):
        lon, lat = 120.25000, 10.50000
        t = pd.Timestamp("2026-01-01T12:34:56Z")
        bbox = scene_bbox(lon, lat)
        self.assertEqual(tuple(round(v, 5) for v in bbox),
                         (118.75000, 9.50000, 121.75000, 11.50000))
        params = parse_qs(urlsplit(worldview_url(lon, lat, t, "OCI_PACE_True_Color", bbox)).query)
        self.assertEqual(params["t"], ["2026-01-01-T12:34:56Z"])
        self.assertEqual(params["s"], ["120.25000,10.50000"])
        self.assertEqual(params["v"], ["118.75000,9.50000,121.75000,11.50000"])
        x, y = image_xy(lon, lat, bbox, 901, 601)
        self.assertAlmostEqual(x, 450)
        self.assertAlmostEqual(y, 300)

    def test_km_and_polar_bounds(self):
        equator = scene_bbox(0, 0, 100)
        high = scene_bbox(0, 60, 100)
        self.assertAlmostEqual((high[2]-high[0])/(equator[2]-equator[0]), 2)
        pole = scene_bbox(10, 90, 1000)
        self.assertEqual(pole[3], 90)
        self.assertEqual(pole[2]-pole[0], 360)
        with self.assertRaises(ValueError):
            scene_bbox(0, 91)
        with self.assertRaises(ValueError):
            scene_bbox(0, 0, -1)

    def test_dateline_split(self):
        for lon in (179.7, -179.7, 180, -180):
            bbox = scene_bbox(lon, 0)
            parts = split_bbox(bbox, 900)
            self.assertEqual(len(parts), 2)
            self.assertEqual(sum(width for _, width in parts), 900)
            self.assertTrue(all(-180 <= b[0] < b[2] <= 180 for b, _ in parts))
            self.assertAlmostEqual(sum(b[2]-b[0] for b, _ in parts), 3)
            self.assertAlmostEqual(image_xy(lon, 0, bbox, 901, 601)[0],450)

    def test_wms_request(self):
        params = parse_qs(urlsplit(wms_url("2026-08-13", "OCI_PACE_True_Color",
                                          (100,1,103,3),900,600)).query, keep_blank_values=True)
        self.assertEqual(params["TIME"], ["2026-08-13"])
        self.assertEqual(params["VERSION"], ["1.1.1"])
        self.assertEqual(params["SRS"], ["EPSG:4326"])
        self.assertEqual(params["BBOX"], ["100.0000000,1.0000000,103.0000000,3.0000000"])

    def test_mocked_rgb_and_overlays(self):
        calls = []
        def opener(request, timeout):
            self.assertEqual(timeout, 20)
            params = parse_qs(urlsplit(request.full_url).query)
            calls.append(params)
            w, h = int(params["WIDTH"][0]), int(params["HEIGHT"][0])
            return Response(png_bytes(Image.new("RGBA",(w,h),(20*len(calls),40,60,255))))
        bbox = scene_bbox(179.7,0)
        raw = fetch_rgb("2026-08-13","OCI_PACE_True_Color",bbox,900,600,opener)
        self.assertEqual(len(calls),2)
        with Image.open(BytesIO(raw)) as img:
            self.assertEqual(img.size,(900,600))
            self.assertEqual(img.getpixel((0,0)),(20,40,60,255))
            self.assertEqual(img.getpixel((899,0)),(40,40,60,255))
        rendered = annotate_rgb(raw,179.7,0,bbox,25)
        with Image.open(BytesIO(rendered)) as img:
            self.assertNotEqual(img.getpixel((449,299)), (20,40,60,255))
            self.assertEqual(img.size,(900,600))
        # No base imagery mutation; cached PNG remains free of overlays.
        with Image.open(BytesIO(raw)) as img:
            self.assertEqual(img.getpixel((449,299)),(20,40,60,255))

    def test_error_responses(self):
        b = scene_bbox(0,0)
        with self.assertRaisesRegex(ValueError,"non-image"):
            fetch_rgb("2026-08-13","OCI_PACE_True_Color",b,10,10,
                      lambda *a,**k: Response(b"<ServiceException/>","text/xml"))
        with self.assertRaisesRegex(ValueError,"No visible"):
            fetch_rgb("2026-08-13","OCI_PACE_True_Color",b,10,10,
                      lambda *a,**k: Response(png_bytes(Image.new("RGBA",(10,10)))))
        with self.assertRaisesRegex(ValueError,"dimensions"):
            fetch_rgb("2026-08-13","OCI_PACE_True_Color",b,10,10,
                      lambda *a,**k: Response(png_bytes(Image.new("RGB",(1,1)))))

    def test_review_queue(self):
        d = pd.DataFrame(dict(uid=["2","1","0"], station=["B","A","A"],
                              time=pd.to_datetime(["2026-08-03","2026-08-02","2026-08-01"],utc=True),
                              error=[-.7,.05,.2]))
        self.assertEqual(review_rows(d,"A",["2"],["2"]).uid.tolist(),["2"])
        self.assertEqual(review_rows(d,"A",["2"]).uid.tolist(),["0","1"])
        self.assertEqual(review_rows(d,"",["2"]).uid.tolist(),["2"])
        self.assertEqual(review_rows(d,scope="Best |error|",percent=5).uid.tolist(),["1"])
        self.assertEqual(review_rows(d,scope="Worst |error|",percent=5).uid.tolist(),["2"])
        self.assertEqual(review_rows(d,"A",["2"],scope="Highlighted").uid.tolist(),["2"])
        self.assertEqual(active_uid(review_rows(d,"A"),"1"),"1")
        self.assertEqual(active_uid(review_rows(d,"A"),"2"),"0")
        self.assertIsNone(active_uid(review_rows(d),"0"))


if __name__ == "__main__":
    unittest.main()
