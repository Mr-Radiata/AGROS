import time
from datetime import date
from statistics import median
from flask import abort, g, request, jsonify, send_from_directory
from sqlalchemy import select, update, insert
from sqlalchemy.exc import IntegrityError
import requests
from database import engine, orgs
from pilot_store import fields, versions, jobs, observations, weather, migrate
from pilot_gis import validate, measure, quote, price
from field_worker import ROOT, enqueue
from field_weather import fetch, advisory, irrigation
from field_alerts import sync
from pilot_store import alerts
from sqlalchemy import func

PREFIX = "/api/v1"
STATES = ("empty", "planted", "harvested", "unknown")


def details(data):
    result = {}
    for k in (
        "name",
        "district",
        "crop",
        "variety",
        "method",
        "stage",
        "soil",
        "planted",
        "last_irrigation",
        "state",
    ):
        v = data.get(k)
        if v in (None, ""):
            continue
        if not isinstance(v, str) or len(v) > 120:
            raise ValueError("Dala ma’lumotlarini tekshiring.")
        result[k] = v.strip()
    if not result.get("name") or result.get("state") not in STATES:
        raise ValueError("Dala nomi va holatini tanlang.")
    if result["state"] == "planted" and not result.get("crop"):
        raise ValueError("Ekilgan ekin nomini kiriting.")
    if result["state"] != "planted":
        for k in ("crop", "variety", "stage", "planted", "last_irrigation", "method"):
            result.pop(k, None)
    for k in ("planted", "last_irrigation"):
        if k in result and date.fromisoformat(result[k]) > date.today():
            raise ValueError("Sana kelajakda bo‘lishi mumkin emas.")
    for k, limit in (("kc", 2), ("efficiency", 1)):
        if result["state"] == "planted" and data.get(k) not in (None, ""):
            try:
                v = float(data[k])
            except (ValueError, TypeError):
                raise ValueError("Koeffitsiyent son bo‘lishi kerak.") from None
            if not 0 < v <= limit:
                raise ValueError("Koeffitsiyent diapazondan tashqarida.")
            result[k] = v
    return result


def owned(c, key=None):
    q = (
        select(
            fields.c.id,
            fields.c.version,
            fields.c.details,
            versions.c.geometry,
            versions.c.metrics,
            versions.c.id.label("revision"),
        )
        .join(
            versions,
            (fields.c.id == versions.c.field)
            & (fields.c.version == versions.c.version),
        )
        .where(fields.c.org == g.user["org"], fields.c.active)
        .order_by(fields.c.id)
    )
    if key is not None:
        q = q.where(fields.c.id == key)
    rows = [{**dict(r), **r.metrics} for r in c.execute(q).mappings()]
    if key is not None:
        if not rows:
            abort(404)
        return rows[0]
    return rows


def install_farmer(app, require):
    migrate()
    get = lambda path: app.get(PREFIX + path)
    post = lambda path: app.post(PREFIX + path)
    editors = require("owner", "operator")

    @get("/dashboard")
    @require()
    def dashboard():
        with engine.connect() as c:
            rows = owned(c)
            org = (
                c.execute(select(orgs).where(orgs.c.id == g.user["org"]))
                .mappings()
                .one()
            )
            revs = [r["revision"] for r in rows]
            latest_weather = c.scalar(
                select(func.max(weather.c.fetched)).where(
                    weather.c.revision.in_(revs), weather.c.kind == "forecast"
                )
            )
            active_risks = c.scalar(
                select(func.count(func.distinct(alerts.c.revision))).where(
                    alerts.c.revision.in_(revs),
                    (alerts.c.day >= date.today().isoformat()) if not org["demo"] else True,
                    alerts.c.status == "open",
                )
            )
            return jsonify(
                risk_fields=active_risks if latest_weather else None,
                updated=latest_weather,
                name=org["name"],
                email=g.user["email"],
                demo=bool(org["demo"]),
                kind=org["kind"],
                role=g.user["role"],
                fields=rows,
                quote=quote(c, rows),
            )

    @get("/fields")
    @require()
    def list_fields():
        with engine.connect() as c:
            return jsonify(owned(c))

    @post("/fields/validate-geometry")
    @editors
    def validate_geometry():
        with engine.connect() as c:
            return jsonify(measure(c, validate(request.json.get("geometry"))))

    @post("/fields")
    @editors
    def new_field():
        geo = request.json.get("geometry")
        info = details(request.json)
        with engine.begin() as c:
            metrics = measure(c, validate(geo))
            key = c.execute(
                insert(fields).values(
                    org=g.user["org"], version=1, active=True, details=info
                )
            ).inserted_primary_key[0]
            rev = c.execute(
                insert(versions).values(
                    field=key, version=1, geometry=geo, metrics=metrics
                )
            ).inserted_primary_key[0]
            return jsonify(**owned(c, key), job=enqueue(c, rev)), 201

    @get("/fields/<int:key>")
    @get("/fields/<int:key>/geometry")
    @require()
    def field(key):
        with engine.connect() as c:
            return jsonify(owned(c, key))

    @app.route(PREFIX + "/fields/<int:key>", methods=["PATCH", "DELETE"])
    @app.patch(PREFIX + "/fields/<int:key>/geometry")
    @editors
    def change(key):
        with engine.begin() as c:
            row = owned(c, key)
            condition = (
                (fields.c.id == key)
                & (fields.c.org == g.user["org"])
                & fields.c.active
                & (fields.c.version == row["version"])
            )
            if request.method == "DELETE":
                c.execute(update(fields).where(condition).values(active=False))
                return jsonify(ok=True)
            data = request.json
            if data.get("version") != row["version"]:
                return jsonify(error="Kontur yangilangan. Sahifani yangilang."), 409
            info = details({**row["details"], **data})
            ver = row["version"] + int(
                "geometry" in data and data["geometry"] != row["geometry"]
            )
            if not c.execute(
                update(fields).where(condition).values(version=ver, details=info)
            ).rowcount:
                return jsonify(error="Dala boshqa oynada yangilangan."), 409
            if ver != row["version"]:
                geo = data["geometry"]
                rev = c.execute(
                    insert(versions).values(
                        field=key,
                        version=ver,
                        geometry=geo,
                        metrics=measure(c, validate(geo)),
                    )
                ).inserted_primary_key[0]
                enqueue(c, rev)
            return jsonify(owned(c, key))

    @get("/pricing")
    @require()
    def pricing():
        return jsonify(price(float(request.args.get("area", 0))))

    @get("/subscriptions/current")
    @post("/subscriptions/quote")
    @require()
    def subscription():
        with engine.connect() as c:
            return jsonify(quote(c, owned(c)))

    @get("/jobs/<int:key>")
    @require()
    def job(key):
        with engine.connect() as c:
            row = (
                c.execute(
                    select(jobs)
                    .join(versions, jobs.c.revision == versions.c.id)
                    .join(fields, fields.c.id == versions.c.field)
                    .where(fields.c.org == g.user["org"], jobs.c.id == key)
                )
                .mappings()
                .first()
            )
            if not row:
                abort(404)
            return jsonify(dict(row))

    @post("/fields/<int:key>/satellite/refresh")
    @editors
    def refresh(key):
        with engine.begin() as c:
            return jsonify(job=enqueue(c, owned(c, key)["revision"])), 202

    @get("/fields/<int:key>/satellite/observations")
    @get("/fields/<int:key>/timeseries")
    @get("/fields/<int:key>/indices")
    @get("/fields/<int:key>/layers")
    @get("/fields/<int:key>/health")
    @require()
    def satellite(key):
        with engine.connect() as c:
            rev = owned(c, key)["revision"]
            rows = list(
                c.scalars(
                    select(observations.c.result)
                    .where(observations.c.revision == rev)
                    .order_by(observations.c.day.desc())
                )
            )
            task = (
                c.execute(
                    select(jobs)
                    .where(jobs.c.revision == rev)
                    .order_by(jobs.c.id.desc())
                )
                .mappings()
                .first()
            )
        good = [r for r in rows if r["quality"] == "usable"]
        values = [r["indices"]["NDVI"]["median"] for r in good[:9]]
        anomaly = None
        if len(values) >= 5:
            mid = median(values[1:])
            mad = median(abs(x - mid) for x in values[1:])
            if mad > 0:
                z = 0.67449 * (values[0] - mid) / mad
                anomaly = dict(score=z, flag=z < -3.5, count=len(values) - 1)
        return jsonify(
            observations=rows,
            latest=good[0] if good else None,
            anomaly=anomaly,
            job=dict(task) if task else None,
        )

    @get("/fields/<int:key>/raster/<digest>/<layer>")
    @require()
    def raster(key, digest, layer):
        with engine.connect() as c:
            rev = owned(c, key)["revision"]
            obs = c.scalar(
                select(observations.c.result).where(
                    observations.c.revision == rev, observations.c.scene == digest
                )
            )
            if not obs or layer not in obs["layers"]:
                abort(404)
            return send_from_directory(ROOT / str(rev) / digest, layer + ".png")

    @get("/fields/<int:key>/weather/<kind>")
    @get("/fields/<int:key>/<kind>")
    @require()
    def field_advice(key, kind):
        if kind not in (
            "history",
            "forecast",
            "current",
            "hourly",
            "recommendations",
            "risks",
            "irrigation",
        ):
            abort(404)
        source = "history" if kind == "history" else "forecast"
        with engine.connect() as c:
            f = owned(c, key)
            cond = (weather.c.revision == f["revision"]) & (weather.c.kind == source)
            cached = c.execute(select(weather).where(cond)).mappings().first()
            is_demo = bool(c.scalar(select(orgs.c.demo).where(orgs.c.id == g.user["org"])))
        now = int(time.time())
        stale = False
        if is_demo:
            if not cached:
                return jsonify(error="Demo arxivida ushbu ma’lumot mavjud emas."), 503
            data, now, stale = cached["data"], cached["fetched"], True
        elif cached and now - cached["fetched"] < 3600 * int(
            __import__("os").getenv("WEATHER_REFRESH_INTERVAL_HOURS", "3")
        ):
            data = cached["data"]
            now = cached["fetched"]
        else:
            try:
                data = fetch(f["center"], source)
            except (ValueError, requests.RequestException):
                if not cached:
                    return jsonify(
                        error="Open-Meteo javobi olinmadi. Keyinroq qayta urining."
                    ), 503
                data = cached["data"]
                now = cached["fetched"]
                stale = True
            if not stale:
                with engine.begin() as c:
                    if source == "forecast":
                        sync(c, f["revision"], advisory(data["daily"], f))
                    if not c.execute(
                        update(weather).where(cond).values(data=data, fetched=now)
                    ).rowcount:
                        try:
                            with c.begin_nested():
                                c.execute(
                                    insert(weather).values(
                                        revision=f["revision"],
                                        kind=source,
                                        data=data,
                                        fetched=now,
                                    )
                                )
                        except IntegrityError:
                            pass
        result = data.get(kind, data) if kind in ("current", "hourly") else data
        if kind in ("recommendations", "risks"):
            result = advisory(data["daily"], f)
        elif kind == "irrigation":
            result = irrigation(data["daily"], f)
        return jsonify(
            data=result, source="Open-Meteo", kind=source, fetched=now, stale=stale, demo=is_demo
        )
