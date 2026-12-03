"""Daily planning model. ET0, Kc and effective rainfall are supplied inputs."""
from math import isfinite

def number(value, label, low, high):
    try:
        value = float(value)
    except (ValueError, TypeError):
        raise ValueError(f"{label} uchun son kiriting.") from None
    if not isfinite(value) or not low <= value <= high:
        raise ValueError(f"{label} {low} va {high} oralig‘ida bo‘lishi kerak.")
    return value

def demand(field):
    etc = field["et0"] * field["kc"]
    net = max(0, etc - field["rain"])
    return round(net * field["ha"] * 10 / field["eff"], 2)

def field_data(d):
    def val(key, lo, hi): return number(d.get(key), key, lo, hi)
    name = str(d.get("name","")).strip()
    crop = str(d.get("crop","")).strip()
    if not name or not crop or max(len(name),len(crop)) > 100:
        raise ValueError("Dala nomi va ekin turini kiriting (100 belgigacha).")
    return dict(name=name,crop=crop,ha=val("ha",.01,100000),lat=val("lat",-85,85),
                lon=val("lon",-180,180),et0=val("et0",0,25),kc=val("kc",0,2),
                rain=val("rain",0,500),eff=val("eff",.01,1),ec=val("ec",0,100))
