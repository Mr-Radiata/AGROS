import json
import math
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

from pyproj import Geod
from shapely.geometry import shape
from shapely.ops import orient, unary_union
from sqlalchemy import text

DATA = Path(__file__).parent / "data"
REGION = shape(
    next(
        f["geometry"]
        for f in json.loads((DATA / "uzb_adm1.geojson").read_text(encoding="utf8"))[
            "features"
        ]
        if f["properties"]["shapeName"] == "Surxondaryo Region"
    )
)
GEOD = Geod(ellps="WGS84")


def validate(raw):
    if (
        not isinstance(raw, dict)
        or raw.get("type") not in ("Polygon", "MultiPolygon")
        or "crs" in raw
    ):
        raise ValueError("WGS84 Polygon yoki MultiPolygon yuboring.")
    polygons = raw.get("coordinates")
    if raw["type"] == "Polygon":
        polygons = [polygons]
    count = 0
    try:
        for polygon in polygons:
            for ring in polygon:
                count += len(ring)
                if count > 4000 or len(ring) < 4 or ring[0] != ring[-1]:
                    raise ValueError(
                        "Kontur yopiq va 4000 nuqtadan kam bo‘lishi kerak."
                    )
                for x, y in ring:
                    if not (
                        math.isfinite(x)
                        and math.isfinite(y)
                        and -180 <= x <= 180
                        and -90 <= y <= 90
                    ):
                        raise ValueError("Koordinata noto‘g‘ri.")
                if len(set(map(tuple, ring[:-1]))) != len(ring) - 1:
                    raise ValueError("Takroriy nuqtani olib tashlang.")
        geom = shape(raw)
    except (KeyError, TypeError, IndexError) as exc:
        raise ValueError("GeoJSON koordinatalarini tekshiring.") from exc
    if geom.is_empty or not geom.is_valid or geom.area <= 0:
        raise ValueError("Kontur bo‘sh, kesishgan yoki maydonsiz.")
    if not REGION.covers(geom):
        raise ValueError("Pilot faqat Surxondaryo chegarasi ichida ishlaydi.")
    return geom


def measure(c, geom):
    if c.dialect.name == "postgresql":
        row = c.execute(
            text("""WITH f AS (SELECT ST_SetSRID(ST_GeomFromGeoJSON(:raw),4326) AS g)
          SELECT ST_Area(g::geography), ST_Perimeter(g::geography),
                 ST_X(ST_PointOnSurface(g)), ST_Y(ST_PointOnSurface(g))
          FROM f WHERE ST_IsValid(g) AND NOT ST_IsEmpty(g)"""),
            {"raw": json.dumps(geom.__geo_interface__)},
        ).one()
        area, perimeter, x, y = row
    else:
        area = abs(GEOD.geometry_area_perimeter(orient(geom))[0])
        perimeter = GEOD.geometry_length(geom.boundary)
        p = geom.representative_point()
        x, y = p.x, p.y
    return dict(
        area_m2=area, area_ha=area / 10000, perimeter_m=perimeter, center=[x, y]
    )


def price(area):
    ha = Decimal(str(area))
    if not ha.is_finite() or ha < 0:
        raise ValueError("Maydon musbat son bo‘lishi kerak.")
    annual, monthly = (
        (0, 0) if ha == 0 else (5, Decimal(".5")) if ha <= 1 else (ha * 10, ha)
    )
    money = lambda v: str(Decimal(v).quantize(Decimal(".01"), rounding=ROUND_HALF_UP))
    return dict(area_ha=float(ha), annual_usd=money(annual), monthly_usd=money(monthly))


def quote(c, rows):
    geoms = [shape(r["geometry"]) for r in rows]
    area = measure(c, unary_union(geoms))["area_ha"] if geoms else 0
    return dict(
        **price(area),
        overlap=any(
            g.intersection(h).area > 0 for i, g in enumerate(geoms) for h in geoms[:i]
        ),
    )
