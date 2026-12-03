from datetime import date
from flask import abort, g, jsonify, request
from sqlalchemy import insert, update, select
from sqlalchemy.exc import IntegrityError
from pilot_store import alerts, fields, versions
from database import engine, orgs


def sync(c, revision, items):
    for item in items:
        key = (
            (alerts.c.revision == revision)
            & (alerts.c.day == item["day"])
            & (alerts.c.indicator == item["indicator"])
        )
        if not c.execute(update(alerts).where(key).values(evidence=item)).rowcount:
            try:
                with c.begin_nested():
                    c.execute(
                        insert(alerts).values(
                            revision=revision,
                            day=item["day"],
                            indicator=item["indicator"],
                            status="open",
                            evidence=item,
                        )
                    )
            except IntegrityError:
                pass
    # A new forecast can withdraw a hazard before its due date.
    keys = {(i["day"], i["indicator"]) for i in items}
    for id_, day, kind in c.execute(
        select(alerts.c.id, alerts.c.day, alerts.c.indicator).where(
            alerts.c.revision == revision, alerts.c.status == "open"
        )
    ):
        if (day, kind) not in keys:
            c.execute(update(alerts).where(alerts.c.id == id_).values(status="expired"))


def install_alerts(app, require):
    def visible():
        return (
            select(alerts, fields.c.id.label("field"))
            .join(versions, alerts.c.revision == versions.c.id)
            .join(
                fields,
                (fields.c.id == versions.c.field)
                & (fields.c.version == versions.c.version),
            )
            .where(fields.c.org == g.user["org"], fields.c.active)
        )

    @app.get("/api/v1/alerts")
    @require()
    def inbox():
        with engine.connect() as c:
            is_demo = c.scalar(select(orgs.c.demo).where(orgs.c.id == g.user["org"]))
            q = visible()
            if not is_demo:
                q = q.where(alerts.c.day >= date.today().isoformat())
            if request.args.get("field", type=int):
                q = q.where(fields.c.id == request.args.get("field", type=int))
            return jsonify(
                [
                    dict(x)
                    for x in c.execute(q.order_by(alerts.c.day).limit(100)).mappings()
                ]
            )

    @app.patch("/api/v1/alerts/<int:key>")
    @require("owner", "operator")
    def mark_alert(key):
        status = request.json.get("status")
        if status not in ("done", "deferred", "open"):
            raise ValueError("Holat noto‘g‘ri.")
        with engine.begin() as c:
            if not c.execute(visible().where(alerts.c.id == key)).first():
                abort(404)
            c.execute(update(alerts).where(alerts.c.id == key).values(status=status))
        return jsonify(status=status)
