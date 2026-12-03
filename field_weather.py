import os
from datetime import date, timedelta
import requests
from field_agronomy import stage_kc

DAILY = "temperature_2m_min,temperature_2m_max,precipitation_sum,et0_fao_evapotranspiration,wind_gusts_10m_max"


def fetch(center, kind):
    lon, lat = center
    params = dict(
        latitude=lat,
        longitude=lon,
        timezone="Asia/Tashkent",
        daily=DAILY,
        wind_speed_unit="ms",
    )
    if kind == "history":
        end = date.today() - timedelta(days=6)
        params.update(
            start_date=(end - timedelta(days=29)).isoformat(), end_date=end.isoformat()
        )
        url = os.getenv(
            "WEATHER_HISTORY_API_URL", "https://archive-api.open-meteo.com/v1/archive"
        )
    else:
        params.update(
            forecast_days=7,
            current="temperature_2m,relative_humidity_2m",
            hourly="temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,wind_gusts_10m,vapour_pressure_deficit,shortwave_radiation",
        )
        url = os.getenv("WEATHER_API_URL", "https://api.open-meteo.com/v1/forecast")
    if os.getenv("WEATHER_API_KEY"):
        params["apikey"] = os.environ["WEATHER_API_KEY"]
    res = requests.get(url, params=params, timeout=(5, 18))
    res.raise_for_status()
    data = res.json()
    if (
        not data.get("daily", {}).get("time")
        or data.get("daily_units", {}).get("et0_fao_evapotranspiration") != "mm"
    ):
        raise ValueError("Ob-havo ma’lumotlari yoki birliklar to‘liq emas.")
    return data


def advisory(daily, field):
    output = []
    for i, day in enumerate(daily.get("time", [])):
        for key, limit, above, action in [
            (
                "temperature_2m_min",
                0,
                False,
                "Sovuq kutilmoqda. Yosh nihollarning himoyasini tekshiring.",
            ),
            (
                "temperature_2m_max",
                35,
                True,
                "Issiq kutilmoqda. Ekin va sug‘orish holatini tekshiring.",
            ),
            (
                "wind_gusts_10m_max",
                15,
                True,
                "Shamol kuchayishi mumkin. Dala ishlarini qayta rejalashtiring.",
            ),
        ]:
            value = daily[key][i]
            if value is not None and (value >= limit if above else value <= limit):
                output.append(
                    dict(
                        day=day,
                        message=action,
                        indicator=key,
                        value=value,
                        source="Open-Meteo prognozi",
                    )
                )
    return output


def irrigation(daily, field):
    details = field["details"]
    kc = stage_kc(details)
    if not daily.get("time") or kc is None or details.get("efficiency") is None:
        return dict(
            message="Hisob uchun prognoz, ekin bosqichiga mos Kc va sug‘orish samaradorligini kiriting."
        )
    et, rain = daily["et0_fao_evapotranspiration"][0], daily["precipitation_sum"][0]
    if et is None or rain is None:
        return dict(message="ET₀ yoki yog‘in qiymati mavjud emas.")
    etc = et * kc
    low = max(0, etc - rain) / details["efficiency"]
    mm = etc / details["efficiency"]
    return dict(
        day=daily["time"][0],
        mm=mm,
        m3=mm * field["area_ha"] * 10,
        min_m3=low * field["area_ha"] * 10,
        min_mm=low,
        et0=et,
        rain=rain,
        message="Bir kunlik hisob. Oraliq yog‘inning 0–100% samarali bo‘lish ssenariylarini qamraydi. Tuproq namligini joyida tekshiring.",
    )
