"""Retrieve NASA GIBS browse imagery without using user-supplied URLs."""
from io import BytesIO
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from PIL import Image, ImageDraw

from .geometry import image_xy, scene_bbox, split_bbox

ENDPOINT = "https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi"
MAX_BYTES = 16 * 1024 * 1024


def wms_url(date, layer, bbox, width, height):
    params = dict(SERVICE="WMS", VERSION="1.1.1", REQUEST="GetMap",
                  LAYERS=layer, STYLES="", SRS="EPSG:4326",
                  BBOX=",".join(f"{v:.7f}" for v in bbox),
                  WIDTH=width, HEIGHT=height, TIME=date,
                  FORMAT="image/png", TRANSPARENT="TRUE")
    return ENDPOINT + "?" + urlencode(params, safe=",:/")


def fetch_tile(url, width, height, opener=urlopen):
    req = Request(url, headers={"User-Agent": "PACE-Validation-Explorer/1.0"})
    with opener(req, timeout=20) as response:
        if not response.headers.get("Content-Type", "").lower().startswith("image/"):
            raise ValueError("GIBS returned a non-image response (layer/date may be unavailable).")
        data = response.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("GIBS response exceeded the image size limit.")
    with Image.open(BytesIO(data)) as source:
        if source.size != (width, height):
            raise ValueError("Unexpected dimensions in GIBS response.")
        return source.convert("RGBA")


def png_bytes(image):
    output = BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def fetch_rgb(date, layer, bbox, width=900, height=600, opener=urlopen):
    """Fetch daily RGB pixels, stitching antimeridian tiles when needed."""
    if not (2 <= width <= 1600 and 2 <= height <= 1600):
        raise ValueError("Image size outside allowed bounds")
    image = Image.new("RGBA", (width, height))
    offset = 0
    for part, part_width in split_bbox(bbox, width):
        tile = fetch_tile(wms_url(date, layer, part, part_width, height),
                          part_width, height, opener)
        image.paste(tile, (offset, 0))
        offset += part_width
    if image.getchannel("A").getbbox() is None:
        raise ValueError("No visible imagery for the selected layer, date and region.")
    return png_bytes(image)


def annotate_rgb(raw, lon, lat, bbox, window_km=None):
    """Add a station marker and optional *approximate* geographic window."""
    with Image.open(BytesIO(raw)) as source:
        image = source.convert("RGBA")
    w, h = image.size
    draw = ImageDraw.Draw(image)
    if window_km is not None:
        a, b, c, d = scene_bbox(lon, lat, window_km)
        west, south, east, north = bbox
        # Same unwrapped longitude convention. Clip deliberately to scene.
        x0 = (max(a, west)-west)/(east-west)*(w-1)
        x1 = (min(c, east)-west)/(east-west)*(w-1)
        y0 = (north-min(d, north))/(north-south)*(h-1)
        y1 = (north-max(b, south))/(north-south)*(h-1)
        if x0 <= x1 and y0 <= y1:
            draw.rectangle((x0, y0, x1, y1), outline="white", width=5)
            draw.rectangle((x0, y0, x1, y1), outline="#ff982b", width=2)
    x, y = image_xy(lon, lat, bbox, w, h)
    draw.ellipse((x-8, y-8, x+8, y+8), fill="#df2539", outline="white", width=2)
    draw.line((x-13, y, x+13, y), fill="white", width=1)
    draw.line((x, y-13, x, y+13), fill="white", width=1)
    return png_bytes(image)
