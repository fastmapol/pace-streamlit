"""Construct NASA Worldview deep links from the selected matchup."""
from urllib.parse import urlencode


def worldview_url(lon, lat, timestamp, layer, bbox):
    # Match the Worldview URL form and retain exact UTC matchup time.
    t = timestamp.strftime("%Y-%m-%d-T%H:%M:%SZ")
    params = dict(p="geographic", l=f"{layer},Coastlines_15m,Reference_Labels_15m",
                  t=t, v=",".join(f"{v:.5f}" for v in bbox),
                  s=f"{lon:.5f},{lat:.5f}")
    return "https://worldview.earthdata.nasa.gov/?" + urlencode(params, safe=",")
