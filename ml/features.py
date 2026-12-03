"""Past-only satellite and daily reanalysis features for field-level models."""

from datetime import date, timedelta
from statistics import mean

FEATURES = [
    "ndvi_median",
    "ndmi_median",
    "ndre_median",
    "tmean_7d",
    "precip_7d",
    "et0_7d",
]


def snapshot(as_of, observations, daily):
    day = date.fromisoformat(as_of)
    good = sorted(
        (
            o
            for o in observations
            if o["quality"] == "usable" and o["acquired"][:10] <= as_of
        ),
        key=lambda o: o["acquired"],
        reverse=True,
    )
    result = {}
    for name in ("NDVI", "NDMI", "NDRE", "EVI", "GNDVI", "SAVI", "MSI"):
        for stat in ("mean", "median", "std", "valid_pixels", "coverage"):
            result[f"{name.lower()}_{stat}"] = (
                good[0]["indices"].get(name, {}).get(stat) if good else None
            )
        delta = None
        if len(good) >= 2:
            pair = [o["indices"].get(name, {}).get("median") for o in good[:2]]
            if None not in pair:
                delta = pair[0] - pair[1]
        result[f"{name.lower()}_change"] = delta
    result["satellite_age_days"] = (
        (day - date.fromisoformat(good[0]["acquired"][:10])).days if good else None
    )
    rows = {d: i for i, d in enumerate(daily.get("time", []))}
    for n in (3, 7, 14, 30):
        # End before the decision date to exclude incomplete days and future weather.
        dates = [(day - timedelta(days=i)).isoformat() for i in range(1, n + 1)]

        def series(key):
            vals = daily.get(key, [])
            items = [
                vals[rows[d]] if d in rows and rows[d] < len(vals) else None
                for d in dates
            ]
            return items if None not in items else None

        rain = series("precipitation_sum")
        et = series("et0_fao_evapotranspiration")
        lo, hi = series("temperature_2m_min"), series("temperature_2m_max")
        result[f"tmean_{n}d"] = (mean(lo) + mean(hi)) / 2 if lo and hi else None
        result[f"precip_{n}d"] = sum(rain) if rain else None
        result[f"et0_{n}d"] = sum(et) if et else None
    result["missing"] = [k for k, v in result.items() if v is None]
    return result
