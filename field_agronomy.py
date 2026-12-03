"""FAO indicative ranges, independent of local variety and farmer-confirmed stage."""

from datetime import date, timedelta

SOURCE = "https://www.fao.org/4/s2022e/s2022e02.htm"
CATALOG = {
    "Piyoz": (150, 210, 350, 550),
    "Pomidor": (135, 180, 400, 800),
    "Kartoshka": (105, 145, 500, 700),
    "Bug‘doy": (120, 150, 450, 650),
    "Paxta": (180, 195, 700, 1300),
    "Loviya": (95, 110, 300, 500),
    "Makkajo‘xori": (125, 180, 500, 800),
    "Qovun": (120, 160, 400, 600),
    "Qalampir": (120, 210, 600, 900),
}


def candidates(days, water):
    rows = []
    for name, (lo, hi, wl, wh) in CATALOG.items():
        if days >= lo and water >= wl:
            rows.append(
                dict(
                    crop=name,
                    days=[lo, hi],
                    season_mm=[wl, wh],
                    full_range=days >= hi and water >= wh,
                )
            )
    return sorted(rows, key=lambda r: (not r["full_range"], r["season_mm"][1]))[:3]


def harvest(info):
    for name, (lo, hi, *_) in CATALOG.items():
        if (
            info.get("planted")
            and info.get("crop", "").casefold() == name.casefold()
            and info["state"] == "planted"
        ):
            start = date.fromisoformat(info["planted"])
            return dict(
                window=[str(start + timedelta(days=d)) for d in (lo, hi)],
                source=SOURCE,
                message="FAO umumiy mavsum davomiyligi bo‘yicha oraliq. Nav va pishish belgilarini dalada tasdiqlang.",
            )
    return dict(
        window=None, message="Prognoz uchun katalogdagi ekin va ekilgan sana kerak."
    )


def stage_kc(info):
    if info.get("kc") is not None:
        return info["kc"]
    if info.get("stage", "").casefold() in ("mavsum o‘rtasi", "mid"):
        return {"kartoshka": 1.15, "mosh": 1.05, "loviya": 1.15}.get(
            info.get("crop", "").casefold()
        )
