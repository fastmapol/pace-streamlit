"""Geographic scene bounds and overlay coordinates (lon, lat; EPSG:4326)."""
import math

KM_PER_DEG = 111.195


def scene_bbox(lon, lat, size_km=None):
    """Return an unwrapped west/south/east/north box centered on a site.

    The regional preset exactly reproduces the standard regional Worldview view
    away from the poles. Kilometer extents are approximate local distances.
    """
    lon, lat = float(lon), float(lat)
    if not (math.isfinite(lon) and math.isfinite(lat) and -180 <= lon <= 180 and -90 <= lat <= 90):
        raise ValueError("Invalid geographic coordinates")
    if size_km is None:
        dx, dy = 1.5, 1.
    else:
        size_km = float(size_km)
        if not math.isfinite(size_km) or size_km <= 0:
            raise ValueError("Invalid geographic extent")
        dy = min(90., size_km / (2 * KM_PER_DEG))
        dx = min(180., dy / max(math.cos(math.radians(lat)), 1e-8))
    return lon - dx, max(-90., lat - dy), lon + dx, min(90., lat + dy)


def split_bbox(bbox, width):
    """Split an unwrapped box at ±180°, retaining proportional pixel widths."""
    west, south, east, north = bbox
    if not (-90 <= south < north <= 90 and 0 < east - west <= 360 and width >= 2):
        raise ValueError("Invalid WMS extent")
    west_norm = (west + 180) % 360 - 180
    span = east - west
    east_norm = west_norm + span
    if east_norm <= 180:
        return [((west_norm, south, east_norm, north), width)]
    first = max(1, min(width - 1, round(width * (180 - west_norm) / span)))
    return [((west_norm, south, 180., north), first),
            ((-180., south, east_norm - 360, north), width - first)]


def image_xy(lon, lat, bbox, width, height):
    """Image-space location relative to the same unwrapped WMS extent."""
    west, south, east, north = bbox
    center = (west + east) / 2
    lon = center + ((lon - center + 180) % 360 - 180)
    return ((lon - west) / (east - west) * (width - 1),
            (north - lat) / (north - south) * (height - 1))
