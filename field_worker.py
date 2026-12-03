import hashlib
import logging
import os
import time
from celery import Celery
from sqlalchemy import select, update, insert, and_
from sqlalchemy.exc import IntegrityError
from database import engine, base, orgs
from pilot_store import fields, versions, observations, jobs
from field_satellite import search, analyze

celery = Celery(
    "agros", broker=os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
)
celery.conf.update(
    timezone="Asia/Tashkent",
    beat_schedule={
        "weather": {"task": "field_worker.weather_queue", "schedule": 3600.0},
        "dispatch": {"task": "field_worker.dispatch", "schedule": 30.0},
        "discover": {"task": "field_worker.discover", "schedule": 3600.0},
    },
)
ROOT = base / "rasters"


def enqueue(c, revision):
    now = int(time.time())
    slot = now // (3600 * int(os.getenv("SATELLITE_CHECK_INTERVAL_HOURS", "12")))
    try:
        with c.begin_nested():
            return c.execute(
                insert(jobs).values(
                    revision=revision, slot=slot, status="pending", due=now
                )
            ).inserted_primary_key[0]
    except IntegrityError:
        return c.scalar(
            select(jobs.c.id).where(jobs.c.revision == revision, jobs.c.slot == slot)
        )


@celery.task
def discover():
    with engine.begin() as c:
        revs = c.scalars(
            select(versions.c.id)
            .join(fields, fields.c.id == versions.c.field)
            .join(orgs, fields.c.org == orgs.c.id)
            .where(fields.c.active, fields.c.version == versions.c.version, orgs.c.demo.is_not(True))
        ).all()
        for rev in revs:
            enqueue(c, rev)


@celery.task
def dispatch():
    now = int(time.time())
    ready = and_(
        jobs.c.due <= now, jobs.c.status.in_(["pending", "retry", "processing"])
    )
    with engine.connect() as c:
        ids = c.scalars(
            select(jobs.c.id).where(ready).order_by(jobs.c.due).limit(8)
        ).all()
    for key in ids:
        process.delay(key)


@celery.task(soft_time_limit=1500, time_limit=1600)
def process(key):
    now = int(time.time())
    with engine.begin() as c:
        row = c.execute(
            update(jobs)
            .where(
                jobs.c.id == key,
                jobs.c.due <= now,
                jobs.c.status.in_(["pending", "retry", "processing"]),
            )
            .values(status="processing", attempt=jobs.c.attempt + 1, due=now + 1800)
            .returning(jobs.c.revision, jobs.c.attempt)
        ).first()
        if not row:
            return
        rev, attempt = row
        geometry = c.scalar(select(versions.c.geometry).where(versions.c.id == rev))
        seen = dict(
            c.execute(
                select(observations.c.scene, observations.c.result).where(
                    observations.c.revision == rev
                )
            ).all()
        )
    ok = False
    try:
        for scenes in search(geometry):
            digest = hashlib.sha256(
                "|".join(sorted(s["id"] for s in scenes)).encode()
            ).hexdigest()
            if digest in seen:
                ok |= seen[digest]["quality"] == "usable"
                continue
            result = analyze(geometry, scenes, ROOT / str(rev) / digest)
            result.update(directory=digest, processed=int(time.time()))
            with engine.begin() as c:
                try:
                    with c.begin_nested():
                        c.execute(
                            insert(observations).values(
                                revision=rev,
                                scene=digest,
                                day=result["acquired"][:10],
                                result=result,
                            )
                        )
                except IntegrityError:
                    pass
            ok |= result["quality"] == "usable"
        status = "completed" if ok else "insufficient"
        msg = None if ok else "Yetarli tiniq pikselga ega kuzatuv topilmadi."
    except Exception:
        logging.exception("Sentinel processing job %s", key)
        status = "retry" if attempt < 4 else "failed"
        msg = "Sentinel katalogi yoki rastrni qayta ishlashda xato. Worker jurnalini tekshiring."
    with engine.begin() as c:
        c.execute(
            update(jobs)
            .where(jobs.c.id == key, jobs.c.attempt == attempt)
            .values(
                status=status,
                message=msg,
                due=int(time.time()) + 60 * 2 ** min(attempt, 8),
            )
        )


@celery.task
def weather_queue():
    from pilot_store import weather

    cutoff = (
        int(time.time()) - int(os.getenv("WEATHER_REFRESH_INTERVAL_HOURS", "3")) * 3600
    )
    cached = select(weather.c.revision).where(
        weather.c.kind == "forecast", weather.c.fetched >= cutoff
    )
    with engine.connect() as c:
        revs = c.scalars(
            select(versions.c.id)
            .join(fields, fields.c.id == versions.c.field)
            .join(orgs, fields.c.org == orgs.c.id)
            .where(
                fields.c.active, orgs.c.demo.is_not(True),
                fields.c.version == versions.c.version,
                versions.c.id.not_in(cached),
            )
        ).all()
    for rev in revs:
        refresh_weather.delay(rev)


@celery.task(autoretry_for=(OSError,), retry_backoff=True, max_retries=3)
def refresh_weather(rev):
    from pilot_store import weather
    from field_alerts import sync
    from field_weather import fetch, advisory

    with engine.connect() as c:
        metrics = c.scalar(select(versions.c.metrics).where(versions.c.id == rev))
    if not metrics:
        return
    data = fetch(metrics["center"], "forecast")
    now = int(time.time())
    with engine.begin() as c:
        cond = (weather.c.revision == rev) & (weather.c.kind == "forecast")
        if not c.execute(
            update(weather).where(cond).values(data=data, fetched=now)
        ).rowcount:
            try:
                with c.begin_nested():
                    c.execute(
                        insert(weather).values(
                            revision=rev, kind="forecast", fetched=now, data=data
                        )
                    )
            except IntegrityError:
                pass
        sync(c, rev, advisory(data["daily"], {}))
