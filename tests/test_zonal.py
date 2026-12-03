import numpy as np
import pytest
import rasterio
from rasterio.transform import from_bounds
from field_satellite import analyze, BANDS

G = {
    "type": "Polygon",
    "coordinates": [
        [[67.34, 37.34], [67.342, 37.34], [67.342, 37.342], [67.34, 37.34]]
    ],
}


@pytest.mark.parametrize(
    "classification,quality", [(4, "usable"), (9, "insufficient"), (0, "insufficient")]
)
def test_coregistered_tiles(tmp_path, monkeypatch, classification, quality):
    opener = rasterio.open
    scenes = []
    paths = {}
    for i in range(2):
        assets = {}
        for k in BANDS:
            side = 12 if k in ("scl", "nir08", "swir16", "rededge1") else 24
            value = (
                classification
                if k == "scl"
                else 5000
                if k in ("nir", "nir08")
                else 3000
            )
            path = tmp_path / f"{i}-{k}.tif"
            x = 67.34 + 0.001 * i
            with opener(
                path,
                "w",
                driver="GTiff",
                count=1,
                width=side,
                height=side,
                crs="EPSG:4326",
                dtype="uint16",
                nodata=0,
                transform=from_bounds(x, 37.34, x + 0.001, 37.342, side, side),
            ) as dest:
                dest.write(np.full((side, side), value, "uint16"), 1)
            href = f"https://sentinel-cogs.s3.us-west-2.amazonaws.com/{i}/{k}.tif"
            paths[href] = path
            assets[k] = {
                "href": href,
                "raster:bands": [{"scale": 0.0001, "offset": -0.1, "nodata": 0}],
            }
        scenes.append(
            dict(
                id=f"Tile{i}",
                properties=dict(datetime="2026-11-01T04:00:00Z"),
                assets=assets,
            )
        )
    monkeypatch.setattr(
        rasterio,
        "open",
        lambda url, *args, **kwargs: opener(paths.get(url, url), *args, **kwargs),
    )
    result = analyze(G, scenes, tmp_path / "results")
    assert result["quality"] == quality
    if quality == "usable":
        assert result["indices"]["NDVI"]["mean"] == pytest.approx(1 / 3, abs=0.0001)
        assert result["indices"]["NDVI"]["coverage"] > 0.95
        assert set(result["layers"]) == {"NDVI", "NDRE", "NDMI", "RGB"}
        assert result["indices"]["NDVI"]["valid_pixels"] < 23 * 18
        assert result["checksums"]["indices.tif"]
    else:
        assert result["indices"] == {}
