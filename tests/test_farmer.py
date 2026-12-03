"""Use an isolated DB. AGROS_TEST_DB optionally selects a disposable PostGIS database."""

import os
import tempfile
import uuid
from pathlib import Path
import numpy as np
import pytest

scratch = tempfile.TemporaryDirectory()
os.environ["AGROSALT_DATA"] = scratch.name
os.environ["DATABASE_URL"] = os.getenv(
    "AGROS_TEST_DB", "sqlite:///" + str(Path(scratch.name) / "tests.db")
)
from app import app
from database import engine
import atexit

atexit.register(engine.dispose)
from pilot_gis import validate, measure, price
from field_satellite import indices, BANDS, band_window
from field_weather import irrigation
from field_worker import process

G = {
    "type": "Polygon",
    "coordinates": [
        [
            [67.34, 37.34],
            [67.342, 37.34],
            [67.342, 37.341],
            [67.341, 37.341],
            [67.341, 37.342],
            [67.34, 37.342],
            [67.34, 37.34],
        ]
    ],
}


@pytest.mark.parametrize(
    "a,m,y",
    [
        (0, "0.00", "0.00"),
        (0.2, "0.50", "5.00"),
        (1, "0.50", "5.00"),
        (1.5, "1.50", "15.00"),
        (10, "10.00", "100.00"),
    ],
)
def test_prices(a, m, y):
    q = price(a)
    assert (q["monthly_usd"], q["annual_usd"]) == (m, y)


def test_indices():
    b = {k: np.array([0.2, 0]) for k in BANDS}
    b["nir"][0] = 0.6
    r = indices(b)
    assert r["NDVI"][0] == pytest.approx(0.5)
    assert np.isnan(r["NDVI"][1])
    assert r["MSI"][0] == pytest.approx(1 / 3)


def test_geometry():
    with engine.connect() as c:
        m = measure(c, validate(G))
        assert 29000 < m["area_m2"] < 31000 and 750 < m["perimeter_m"] < 850
        assert measure(
            c, validate(dict(type="MultiPolygon", coordinates=[G["coordinates"]]))
        )["area_ha"] == pytest.approx(m["area_ha"])
    for ring in (
        [[0, 0], [1, 0], [0, 1], [0, 0]],
        [[67, 37], [68, 38], [67, 38], [68, 37], [67, 37]],
        [[67, 37]] * 4,
    ):
        with pytest.raises(ValueError):
            validate(dict(type="Polygon", coordinates=[ring]))


def test_raster_source_and_irrigation():
    with pytest.raises(ValueError):
        band_window({"href": "https://example.com/a.tif"}, {}, False)
    f = dict(area_ha=2, details=dict(kc=1, efficiency=0.8))
    d = dict(time=["2026-12-01"], et0_fao_evapotranspiration=[4], precipitation_sum=[1])
    assert irrigation(d, f)["min_m3"] == 75 and irrigation(d, f)["m3"] == 100


def account():
    c = app.test_client()
    token = c.get("/api/session").json["csrf"]
    p = "test-choice-123"
    r = c.post(
        "/api/register",
        json=dict(
            email=uuid.uuid4().hex + "@example.test",
            password=p,
            confirm=p,
            terms=True,
            name="Sinov",
            kind="Fermer",
        ),
        headers={"X-CSRF-Token": token},
    )
    assert r.status_code == 200
    return c, {"X-CSRF-Token": r.json["csrf"]}


def test_field_flow(monkeypatch):
    a, h = account()
    b, bh = account()
    url = "/api/v1/fields"
    assert app.test_client().get(url).status_code == 401
    d = dict(name="Test", state="empty", geometry=G)
    assert a.post(url, json=d).status_code == 403
    r = a.post(url, json=d, headers=h)
    assert r.status_code == 201, r.data
    f = r.json
    path = f"{url}/{f['id']}"
    assert (
        b.get(path).status_code == 404
        and b.patch(path, json={}, headers=bh).status_code == 404
    )
    assert b.get(f"/api/v1/jobs/{f['job']}").status_code == 404
    assert a.patch(path, json={"version": 0}, headers=h).status_code == 409
    second = a.post(url, json=d, headers=h).json
    q = a.get("/api/v1/subscriptions/current").json
    assert q["overlap"] and q["area_ha"] == pytest.approx(f["area_ha"])
    triangle = dict(
        type="Polygon", coordinates=[[G["coordinates"][0][i] for i in [0, 1, 2, 0]]]
    )
    edited = a.patch(
        path + "/geometry", json=dict(version=1, geometry=triangle), headers=h
    )
    assert edited.json["version"] == 2
    assert a.get(path + "/satellite/observations").json["observations"] == []
    monkeypatch.setattr("field_worker.search", lambda g: iter([]))
    process.run(f["job"])
    assert a.get(f"/api/v1/jobs/{f['job']}").json["status"] == "insufficient"
    assert (
        a.delete(path, headers=h).status_code == 200 and a.get(path).status_code == 404
    )
    assert a.get(url).json[0]["id"] == second["id"]


def test_journal_assistant_and_advice(monkeypatch):
    a, h = account()
    b, bh = account()
    f = a.post(
        "/api/v1/fields",
        json=dict(
            name="Dala",
            state="planted",
            crop="Kartoshka",
            planted="2026-02-01",
            stage="mid",
            efficiency=0.8,
            geometry=G,
        ),
        headers=h,
    ).json
    root = f"/api/v1/fields/{f['id']}/"
    d = dict(
        time=["2026-12-03"],
        temperature_2m_min=[-1],
        temperature_2m_max=[10],
        wind_gusts_10m_max=[2],
        precipitation_sum=[1],
        et0_fao_evapotranspiration=[3],
    )
    monkeypatch.setattr("farmer_api.fetch", lambda center, kind: dict(daily=d))
    assert a.get(root + "weather/forecast").json["data"]["daily"] == d
    assert (
        a.get(root + "irrigation").json["data"]["min_m3"]
        < a.get(root + "irrigation").json["data"]["m3"]
    )
    assert len(a.get(root + "recommendations").json["data"]) == 1
    assert a.get(root + "harvest").json["window"] == ["2026-05-17", "2026-06-26"]
    assert a.post(
        root + "crop-suitability", json=dict(days=145, water_mm=700), headers=h
    ).json["candidates"]
    note = a.post(
        root + "observations",
        json=dict(kind="task", message="Dalani tekshirish"),
        headers=h,
    ).json
    assert (
        a.patch(
            "/api/v1/tasks/" + str(note["id"]), json=dict(status="done"), headers=h
        ).status_code
        == 200
    )
    assert b.get("/api/v1/tasks").json == []
    assert (
        b.post(
            "/api/v1/assistant/chat",
            json=dict(field=f["id"], question="NDVI"),
            headers=bh,
        ).status_code
        == 404
    )
    assert a.get("/api/v1/admin").status_code == 403


def test_weather_failure(monkeypatch):
    import requests

    a, h = account()
    f = a.post(
        "/api/v1/fields", json=dict(name="Dala", state="empty", geometry=G), headers=h
    ).json

    def timeout(*args):
        raise requests.Timeout()

    monkeypatch.setattr("farmer_api.fetch", timeout)
    assert a.get(f"/api/v1/fields/{f['id']}/weather/forecast").status_code == 503


def test_demo_and_login(monkeypatch):
    monkeypatch.setenv("AGROS_DEMO_ENABLED", "1")
    c=app.test_client()
    csrf=c.get('/api/session').json['csrf']
    h={'X-CSRF-Token':csrf}
    bad=c.post('/api/login',json={'email':'nonexistent@example.test','password':'wrong'},headers=h)
    assert bad.status_code==401 and 'noto‘g‘ri' in bad.json['error']
    from demo_account import EMAIL, password, seed
    from sqlalchemy import update, select
    from database import users
    uid=seed()
    with engine.begin() as db:
        db.execute(update(users).where(users.c.id==uid).values(password=None))
    bad_demo=c.post('/api/login',json={'email':EMAIL,'password':'wrong'},headers=h)
    assert bad_demo.status_code==401
    demo=c.post('/api/login',json={'email':EMAIL,'password':password()},headers=h)
    assert demo.status_code==200, demo.data
    h={'X-CSRF-Token':demo.json['csrf']}
    d=c.get('/api/v1/dashboard').json
    assert d['demo'] and d['role']=='viewer' and len(d['fields'])==1
    f=d['fields'][0]; path=f"/api/v1/fields/{f['id']}"
    sat=c.get(path+'/satellite/observations').json
    assert len(sat['observations'])==21 and sat['latest']['indices']['NDVI']['median']>0
    assert c.get(path+'/raster/'+sat['latest']['directory']+'/NDVI').status_code==200
    def fail(*a): raise AssertionError('Demo must never call live weather')
    monkeypatch.setattr('farmer_api.fetch',fail)
    assert c.get(path+'/weather/forecast').json['demo'] is True
    assert c.get(path+'/recommendations').status_code==200
    assert c.patch(path,json={'version':1},headers=h).status_code==403
    assert c.post(path+'/satellite/refresh',json={},headers=h).status_code==403
    assert c.post('/api/demo',json={},headers=h).status_code==200
    assert len(c.get('/api/v1/dashboard').json['fields'])==1
    a, ah=account()
    assert a.get(path).status_code==404


def test_demo_disabled(monkeypatch):
    from demo_account import EMAIL, password
    monkeypatch.setenv('APP_ENV','production')
    monkeypatch.setenv('AGROS_DEMO_ENABLED','1')
    c=app.test_client()
    session=c.get('/api/session').json
    assert not session['demo_enabled']
    h={'X-CSRF-Token':session['csrf']}
    assert c.post('/api/login',json={'email':EMAIL,'password':password()},headers=h).status_code==401
    assert c.post('/api/demo',json={},headers=h).status_code==404
