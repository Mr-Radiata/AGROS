from datetime import date
from flask import jsonify, request, g, abort
from sqlalchemy import select, insert, update, func
from database import engine, users, orgs
from pilot_store import fields, jobs, observations, weather, notes
from field_agronomy import harvest, candidates, SOURCE
from field_weather import irrigation, advisory


def install_tools(app, require, owned):
    @app.get("/api/v1/fields/<int:key>/features")
    @require()
    def features(key):
        from ml.features import snapshot

        with engine.connect() as c:
            f = owned(c, key)
            history = (
                c.scalar(
                    select(weather.c.data).where(
                        weather.c.revision == f["revision"], weather.c.kind == "history"
                    )
                )
                or {}
            )
            observed = list(
                c.scalars(
                    select(observations.c.result).where(
                        observations.c.revision == f["revision"]
                    )
                )
            )
        day = request.args.get("day", date.today().isoformat())
        if date.fromisoformat(day) > date.today():
            raise ValueError("Kelajak sanasini kiritmang.")
        return jsonify(
            field=key,
            version=f["version"],
            day=day,
            features=snapshot(day, observed, history.get("daily", {})),
        )

    @app.post("/api/v1/fields/<int:key>/crop-suitability")
    @require()
    def suitability(key):
        with engine.connect() as c:
            f = owned(c, key)
        try:
            days = int(request.json["days"])
            water = float(request.json["water_mm"])
        except (TypeError, ValueError, KeyError):
            raise ValueError("Mavsum davomiyligi va mavjud suvni kiriting.") from None
        if not 1 <= days <= 366 or not 0 < water <= 4000:
            raise ValueError("Kun yoki suv miqdorini tekshiring.")
        return jsonify(
            field=f["details"]["name"],
            candidates=candidates(days, water),
            source=SOURCE,
            message="Suv va mavsum davomiyligi bo‘yicha saralandi. Tuproq tahlili, mahalliy ekish sanasi va sovuq xavfini tekshiring.",
        )

    @app.get("/api/v1/fields/<int:key>/harvest")
    @require()
    def maturity(key):
        with engine.connect() as c:
            return jsonify(harvest(owned(c, key)["details"]))

    @app.get("/api/v1/fields/<int:key>/fertilization")
    @require()
    def nutrients(key):
        with engine.connect() as c:
            f = owned(c, key)
            logs = c.scalars(
                select(notes.c.payload).where(
                    notes.c.field == key,
                    notes.c.org == g.user["org"],
                    notes.c.kind == "fertilizer",
                )
            ).all()
        return jsonify(
            history=logs,
            crop=f["details"].get("crop"),
            message="Laboratoriya tahlili va agronom xulosasini kiriting. NPK dozasi uchun tasdiqlangan tuproq tahlili talab qilinadi.",
        )

    @app.post("/api/v1/fields/<int:key>/observations")
    @require("owner", "operator")
    def record(key):
        d = request.json
        kind = d.get("kind")
        if kind not in (
            "field",
            "task",
            "irrigation",
            "fertilizer",
            "harvest",
            "feedback",
        ):
            raise ValueError("Kuzatuv turini tanlang.")
        msg = d.get("message")
        if not isinstance(msg, str) or not 1 <= len(msg.strip()) <= 1500:
            raise ValueError("Izoh 1–1500 belgi bo‘lishi kerak.")
        day = date.fromisoformat(d.get("day") or date.today().isoformat())
        with engine.begin() as c:
            f = owned(c, key)
            payload = dict(
                message=msg.strip(),
                day=day.isoformat(),
                user=g.user["id"],
                consent=d.get("training_consent") is True,
                verified=False,
                geometry_version=f["version"],
            )
            id_ = c.execute(
                insert(notes).values(
                    org=g.user["org"],
                    field=key,
                    kind=kind,
                    status="open",
                    payload=payload,
                )
            ).inserted_primary_key[0]
            return jsonify(id=id_), 201

    @app.get("/api/v1/tasks")
    @app.get("/api/v1/reports")
    @require()
    def journal():
        with engine.connect() as c:
            q = select(notes).where(notes.c.org == g.user["org"])
            if request.path.endswith("tasks"):
                q = q.where(notes.c.kind == "task")
            key = request.args.get("field", type=int)
            if key:
                q = q.where(notes.c.field == key)
            page = max(request.args.get("page", 1, type=int), 1)
            return jsonify(
                [
                    dict(r)
                    for r in c.execute(
                        q.order_by(notes.c.id.desc()).limit(50).offset((page - 1) * 50)
                    ).mappings()
                ]
            )

    @app.patch("/api/v1/tasks/<int:key>")
    @require("owner", "operator")
    def progress(key):
        state = request.json.get("status")
        if state not in ("open", "done", "deferred"):
            raise ValueError("Vazifa holatini tanlang.")
        with engine.begin() as c:
            if not c.execute(
                update(notes)
                .where(
                    notes.c.org == g.user["org"],
                    notes.c.id == key,
                    notes.c.kind == "task",
                )
                .values(status=state)
            ).rowcount:
                abort(404)
        return jsonify(status=state)

    @app.post("/api/v1/assistant/chat")
    @require()
    def assistant():
        try:
            key = int(request.json["field"])
        except (KeyError, ValueError, TypeError):
            raise ValueError("Dalani tanlang.") from None
        q = request.json.get("question")
        if not isinstance(q, str) or not 1 <= len(q) <= 500:
            raise ValueError("Savolni kiriting.")
        q = q.casefold()
        with engine.connect() as c:
            f = owned(c, key)
            wx = (
                c.execute(
                    select(weather).where(
                        weather.c.revision == f["revision"],
                        weather.c.kind == "forecast",
                    )
                )
                .mappings()
                .first()
            )
            obs = c.scalars(
                select(observations.c.result)
                .where(observations.c.revision == f["revision"])
                .order_by(observations.c.day.desc())
            ).all()
        source = "Dala kartasi"
        if "yig‘" in q or "pish" in q:
            h = harvest(f["details"])
            answer = h["message"] + " " + " – ".join(h.get("window") or [])
            source = SOURCE
        elif (
            "sug‘" in q
            and wx
            and wx["data"]["daily"]["time"][0] == date.today().isoformat()
        ):
            i = irrigation(wx["data"]["daily"], f)
            answer = i["message"] + (
                f" {i['min_m3']:.1f}–{i['m3']:.1f} m³." if "m3" in i else ""
            )
            source = "Open-Meteo · " + wx["data"]["daily"]["time"][0]
        elif "ndvi" in q:
            r = next((x for x in obs if x["quality"] == "usable"), None)
            answer = (
                f"Median NDVI {r['indices']['NDVI']['median']:.3f}. Pasayish sababini dala tekshiruvi aniqlaydi."
                if r
                else "Yetarli tiniq kuzatuv mavjud emas."
            )
            source = "Sentinel-2" + (" · " + r["acquired"] if r else "")
        elif ("shamol" in q or "xavf" in q) and wx:
            alerts = advisory(wx["data"]["daily"], f)
            answer = (
                " ".join(x["day"] + " " + x["message"] for x in alerts[:3])
                or "Prognozda belgilangan ob-havo chegaralaridan oshish kuzatilmadi."
            )
            source = "Open-Meteo · " + wx["data"]["daily"]["time"][0]
        else:
            answer = "Savol uchun dalillar yetarli emas. NDVI, hosil muddati, sug‘orish yoki ob-havo xavfi haqida so‘rashingiz mumkin."
        return jsonify(
            field=f["details"]["name"], message=answer, source=source, mode="rules-v1"
        )

    @app.get("/api/v1/admin")
    @require("admin")
    def admin():
        with engine.connect() as c:
            from collections import defaultdict
            from decimal import Decimal
            from pilot_gis import quote

            by_org = defaultdict(list)
            for org, geometry in c.execute(
                select(fields.c.org, versions.c.geometry)
                .join(
                    versions,
                    (versions.c.field == fields.c.id)
                    & (versions.c.version == fields.c.version),
                )
                .join(orgs, fields.c.org == orgs.c.id)
                .where(fields.c.active, orgs.c.demo.is_not(True))
            ):
                by_org[org].append(dict(geometry=geometry))
            quotes = [quote(c, rows) for rows in by_org.values()]
            count = lambda table: c.scalar(select(func.count()).select_from(table))
            return jsonify(
                users=count(users),
                organizations=count(orgs),
                active_fields=c.scalar(
                    select(func.count()).select_from(fields).where(fields.c.active)
                ),
                jobs=dict(
                    c.execute(
                        select(jobs.c.status, func.count()).group_by(jobs.c.status)
                    ).all()
                ),
                potential_monthly=str(
                    sum((Decimal(q["monthly_usd"]) for q in quotes), Decimal(0))
                ),
                potential_annual=str(
                    sum((Decimal(q["annual_usd"]) for q in quotes), Decimal(0))
                ),
                monitoring_ha=sum(q["area_ha"] for q in quotes),
                revenue=None,
                mrr=None,
                arr=None,
                profit=None,
                model="rules-v1",
                message="To‘lov provayderi ulanmagan.",
            )
