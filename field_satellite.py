"""Bounded, co-registered field windows from Earth Search Sentinel-2 COGs."""

import hashlib
import math
import os
from datetime import date, timedelta
from itertools import groupby
from urllib.parse import urlsplit

import numpy as np
import rasterio
from PIL import Image
from rasterio.features import geometry_mask
from rasterio.transform import from_bounds
from rasterio.vrt import WarpedVRT
from rasterio.enums import Resampling
from shapely.geometry import shape
from pystac_client import Client
from pystac_client.stac_api_io import StacApiIO

BANDS = ("red", "green", "blue", "nir", "nir08", "rededge1", "swir16", "scl")
HOSTS = {
    "e84-earth-search-sentinel-data.s3.us-west-2.amazonaws.com",
    "sentinel-cogs.s3.us-west-2.amazonaws.com",
}


def search(geometry):
    end = date.today()
    client = Client.open(
        os.getenv("STAC_API_URL", "https://earth-search.aws.element84.com/v1"),
        stac_io=StacApiIO(timeout=18, max_retries=1),
    )
    result = client.search(
        method="GET",
        collections=[os.getenv("SENTINEL_COLLECTION", "sentinel-2-c1-l2a")],
        intersects=geometry,
        datetime=f"{end - timedelta(days=120)}/{end}",
        query={"eo:cloud_cover": {"lt": 90}},
        limit=50,
    )
    items = sorted(
        result.items_as_dicts(), key=lambda i: i["properties"]["datetime"], reverse=True
    )
    for _, group in groupby(
        items,
        key=lambda i: (
            i["properties"]["datetime"][:10],
            i["properties"].get("sat:relative_orbit"),
        ),
    ):
        yield list(group)


def band_window(asset, grid, categorical):
    url = urlsplit(asset["href"])
    if (
        url.scheme != "https"
        or url.netloc not in HOSTS
        or not url.path.endswith(".tif")
    ):
        raise ValueError("Ruxsat etilmagan rastr manzili.")
    meta = asset["raster:bands"][0]
    with (
        rasterio.open(asset["href"]) as src,
        WarpedVRT(
            src,
            **grid,
            src_nodata=meta.get("nodata", 0),
            nodata=np.nan,
            dtype="float32",
            resampling=Resampling.nearest if categorical else Resampling.bilinear,
        ) as vrt,
    ):
        data = vrt.read(1)
    if not categorical:
        data = data * meta["scale"] + meta.get("offset", 0)
        data[(data < 0) | (data > 1.5)] = np.nan
    return data


def indices(b):
    r, g, blue, n, narrow, edge, sw = (b[k] for k in BANDS[:-1])
    with np.errstate(divide="ignore", invalid="ignore"):
        return dict(
            NDVI=(n - r) / (n + r),
            NDMI=(n - sw) / (n + sw),
            NDRE=(narrow - edge) / (narrow + edge),
            EVI=2.5 * (n - r) / (n + 6 * r - 7.5 * blue + 1),
            SAVI=1.5 * (n - r) / (n + r + 0.5),
            GNDVI=(n - g) / (n + g),
            MSI=sw / n,
        )


def analyze(geometry, scenes, folder):
    west, south, east, north = shape(geometry).bounds
    width = max(
        1,
        math.ceil(
            (east - west) * 111320 * math.cos(math.radians((south + north) / 2)) / 10
        ),
    )
    height = max(1, math.ceil((north - south) * 111320 / 10))
    if width * height > 1500000:
        raise ValueError("Kontur rastr tahlili limitidan katta.")
    grid = dict(
        crs="EPSG:4326",
        transform=from_bounds(west, south, east, north, width, height),
        width=width,
        height=height,
    )
    inside = geometry_mask([geometry], (height, width), grid["transform"], invert=True)
    mosaics = {
        k: np.full((height, width), np.nan, "float32")
        for k in ("NDVI", "NDMI", "NDRE", "EVI", "SAVI", "GNDVI", "MSI")
    }
    cloud = np.zeros((height, width), bool)
    valid_tile = np.zeros((height, width), bool)
    rgb = np.zeros((height, width, 4), dtype="uint8")
    with rasterio.Env(
        GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
        GDAL_HTTP_TIMEOUT="60",
        GDAL_HTTP_CONNECTTIMEOUT="8",
        CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif",
        GDAL_HTTP_MAX_RETRY="1",
    ):
        for scene in scenes:
            bands = {
                k: band_window(scene["assets"][k], grid, k == "scl") for k in BANDS
            }
            clear = inside & np.isin(bands["scl"], [4, 5])
            valid_tile |= inside & np.isfinite(bands["scl"])
            cloud |= inside & np.isin(bands["scl"], [8, 9, 10])
            mask = (
                clear
                & (rgb[:, :, 3] == 0)
                & np.isfinite(bands["red"] + bands["green"] + bands["blue"])
            )
            for j, k in enumerate(("red", "green", "blue")):
                rgb[:, :, j][mask] = (255 * np.clip(bands[k][mask] / 0.3, 0, 1)).astype(
                    "uint8"
                )
            rgb[:, :, 3][mask] = 255
            for key, values in indices(bands).items():
                target = mosaics[key]
                good = clear & np.isfinite(values) & ~np.isfinite(target)
                target[good] = values[good]
    stats, layers = {}, []
    folder.mkdir(parents=True, exist_ok=True)
    for key, arr in mosaics.items():
        mask = np.isfinite(arr)
        v = arr[mask]
        coverage = v.size / max(1, int(inside.sum()))
        if v.size < int(os.getenv("MIN_PIXELS", 5)) or coverage < float(
            os.getenv("MIN_COVERAGE", 0.5)
        ):
            continue
        quant = np.percentile(v, [10, 25, 50, 75, 90])
        stats[key] = dict(
            mean=float(v.mean()),
            median=quant[2],
            min=float(v.min()),
            max=float(v.max()),
            std=float(v.std()),
            p10=quant[0],
            p25=quant[1],
            p75=quant[3],
            p90=quant[4],
            valid_pixels=int(v.size),
            coverage=coverage,
        )
        if key in ("NDVI", "NDMI", "NDRE"):
            t = np.clip((np.nan_to_num(arr) + 1) / 2, 0, 1)
            rgba = np.stack(
                [223 - 197 * t, 154 + 29 * t, 66 + 5 * t, mask * 210], axis=-1
            ).astype("uint8")
            Image.fromarray(rgba).save(folder / f"{key}.png")
            layers.append(key)
    files = {}
    if "NDVI" in stats:
        Image.fromarray(rgb).save(folder / "RGB.png")
        layers.append("RGB")
        with rasterio.open(
            folder / "indices.tif",
            "w",
            driver="GTiff",
            count=len(mosaics),
            dtype="float32",
            nodata=np.nan,
            compress="deflate",
            tiled=True,
            **grid,
        ) as dest:
            for idx, (name, arr) in enumerate(mosaics.items(), 1):
                dest.write(arr, idx)
                dest.set_band_description(idx, name)
        for name in ["indices.tif"] + [k + ".png" for k in layers]:
            files[name] = hashlib.sha256((folder / name).read_bytes()).hexdigest()
    return dict(
        indices=stats,
        layers=layers,
        checksums=files,
        analysis_version="zonal-1.1",
        cloud_fraction=float(cloud.sum() / valid_tile.sum())
        if valid_tile.any()
        else None,
        bounds=[[south, west], [north, east]],
        source="Earth Search · Sentinel-2 L2A",
        scenes=[s["id"] for s in scenes],
        acquired=scenes[0]["properties"]["datetime"],
        quality="usable" if "NDVI" in stats else "insufficient",
    )
