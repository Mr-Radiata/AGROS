import hashlib
import json
import os
import re
import secrets
from datetime import timedelta
from functools import wraps

from flask import Flask, abort, g, jsonify, request, send_from_directory, session
from sqlalchemy import select, insert
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash, check_password_hash

from database import engine, users, orgs, base

app = Flask(__name__, static_folder="web", static_url_path="/assets")
if os.getenv("APP_ENV") == "production" and len(os.getenv("SECRET_KEY", "")) < 32:
    raise RuntimeError(
        "Production SECRET_KEY kamida 32 belgidan iborat bo‘lishi kerak."
    )
secret = base / "session.key"
if not os.getenv("SECRET_KEY") and not secret.exists():
    try:
        with secret.open("xb") as f:
            f.write(secrets.token_bytes(48))
    except FileExistsError:
        pass
app.config.update(
    SECRET_KEY=os.getenv("SECRET_KEY") or secret.read_bytes(),
    MAX_CONTENT_LENGTH=2_000_000,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("HTTPS_ONLY") == "1"
    or os.getenv("APP_ENV") == "production",
    PERMANENT_SESSION_LIFETIME=timedelta(hours=12),
)
KINDS = (
    "Fermer",
    "Dehqon",
    "Tomorqa egasi",
    "Yangi yer egasi",
    "Agroklaster",
    "Agronom",
)


def txt(d, k, limit=120):
    v = d.get(k)
    if not isinstance(v, str) or not 1 <= len(v.strip()) <= limit:
        raise ValueError(f"{k} maydonini tekshiring.")
    return v.strip()


def choice(d, k, allowed):
    v = txt(d, k)
    if v not in allowed:
        raise ValueError("Tanlov noto‘g‘ri.")
    return v


def credentials(d):
    email = txt(d, "email", 180).lower()
    if email == "demo@agros.example":
        raise ValueError("Bu demo email band. Demo hisobga kirish bo‘limidan foydalaning.")
    pw = d.get("password", "")
    if (
        not (
            re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email)
            or re.fullmatch(r"\+[1-9][0-9]{7,14}", email)
        )
        or not isinstance(pw, str)
        or not 10 <= len(pw) <= 128
    ):
        raise ValueError("Email va 10–128 belgili parol kiriting.")
    return email, generate_password_hash(pw)


def require(*roles):
    def decorator(fn):
        @wraps(fn)
        def protected(*args, **kwargs):
            if not g.user:
                abort(401)
            if roles and g.user["role"] not in roles:
                abort(403)
            return fn(*args, **kwargs)

        return protected

    return decorator


# Single-process pilot limit for anonymous form submissions.
from threading import Lock
from time import monotonic
from collections import deque

gate_lock = Lock()
attempts = {}


@app.before_request
def public_limits():
    if request.method != "POST" or request.path not in {
        "/api/login",
        "/api/register",
        "/api/recover",
        "/api/demo",
        "/api/contact",
        "/api/accept-invitation",
    }:
        return
    t = monotonic()
    key = (request.remote_addr, request.path)
    with gate_lock:
        for stale in [k for k, v in attempts.items() if v[-1] <= t - 300]:
            del attempts[stale]
        bucket = attempts.setdefault(key, deque())
        while bucket and bucket[0] <= t - 300:
            bucket.popleft()
        if len(bucket) >= 30:
            return jsonify(
                error="So‘rovlar ko‘paydi. Birozdan so‘ng qayta urining."
            ), 429
        bucket.append(t)


@app.before_request
def context():
    if not request.path.startswith("/api/"):
        return
    if request.method in ("POST", "PATCH") and not isinstance(
        request.get_json(silent=True), dict
    ):
        raise ValueError("JSON obyekt yuboring.")
    if request.method in ("POST", "PATCH", "DELETE"):
        token = session.get("csrf", "")
        if not token or not secrets.compare_digest(
            token, request.headers.get("X-CSRF-Token", "")
        ):
            abort(403)
    with engine.connect() as c:
        g.user = (
            c.execute(select(users).where(users.c.id == session.get("uid", -1)))
            .mappings()
            .first()
        )

    if g.user and g.user["email"] == "demo@agros.example":
        from demo_account import enabled
        if not enabled():
            g.user = None
            session.clear()
    if g.user and session.get("version") != session_key(g.user):
        g.user = None
        session.clear()


@app.after_request
def headers(res):
    res.headers["X-Content-Type-Options"] = "nosniff"
    res.headers["X-Frame-Options"] = "DENY"
    if request.path.startswith("/api/"):
        res.headers["Cache-Control"] = "no-store"
    elif request.path == "/" or request.path in ("/assets/pilot.js", "/assets/pilot.css"):
        res.headers["Cache-Control"] = "no-cache"
    elif request.path.startswith("/assets/"):
        res.headers["Cache-Control"] = "public, max-age=3600"
    return res


@app.errorhandler(ValueError)
def invalid(e):
    return jsonify(error=str(e)), 400


@app.errorhandler(IntegrityError)
def conflict(e):
    return jsonify(error="Bu yozuv allaqachon mavjud."), 409


def http_error(e):
    return jsonify(
        error={
            401: "Hisobga kiring.",
            403: "Kirish huquqi yo‘q.",
            404: "Topilmadi.",
            413: "Fayl juda katta.",
        }[e.code]
    ), e.code


for status in (401, 403, 404, 413):
    app.register_error_handler(status, http_error)


def session_key(user):
    return hashlib.sha256((user["password"] or str(user["id"])).encode()).hexdigest()


def start(uid):
    with engine.connect() as c:
        user = c.execute(select(users).where(users.c.id == uid)).mappings().one()
    session.clear()
    session.update(uid=uid, version=session_key(user), csrf=secrets.token_urlsafe(32))
    session.permanent = True
    return jsonify(csrf=session["csrf"])


@app.get("/api/session")
def current():
    return jsonify(
        csrf=session.setdefault("csrf", secrets.token_urlsafe(32)), logged=bool(g.user), demo_enabled=__import__("demo_account").enabled(), build="profile-v3", demo_default=__import__("demo_account").password() == __import__("demo_account").DEFAULT_PASSWORD
    )


@app.post("/api/register")
def register():
    d = request.json
    if d.get("terms") is not True or d.get("confirm") != d.get("password"):
        raise ValueError("Shartlarni va parolni tasdiqlang.")
    email, pw = credentials(d)
    with engine.begin() as c:
        if c.scalar(select(users.c.id).where(users.c.email == email)) is not None:
            return jsonify(error="Bu email yoki telefon bilan hisob mavjud. Kirish bo‘limidan foydalaning."), 409
        org = c.execute(
            insert(orgs).values(name=txt(d, "name"), kind=choice(d, "kind", KINDS))
        ).inserted_primary_key[0]
        uid = c.execute(
            insert(users).values(org=org, email=email, password=pw, role="owner")
        ).inserted_primary_key[0]
    return start(uid)


@app.post("/api/login")
def login():
    d = request.json
    email = txt(d, "email", 180).lower()
    if email == "demo@agros.example":
        from demo_account import enabled, password, seed
        supplied = d.get("password")
        if not enabled() or not isinstance(supplied, str) or not secrets.compare_digest(supplied.encode(), password().encode()):
            return jsonify(error="Demo email yoki parol noto‘g‘ri, yoki demo rejimi o‘chirilgan."), 401
        seed()
    with engine.connect() as c:
        row = (
            c.execute(
                select(users).where(users.c.email == email)
            )
            .mappings()
            .first()
        )
    if (
        not row
        or not row["password"]
        or not isinstance(d.get("password"), str)
        or len(d["password"]) > 128
        or not check_password_hash(row["password"], d["password"])
    ):
        return jsonify(error="Email/telefon yoki parol noto‘g‘ri. Hisobingiz bo‘lmasa, avval ro‘yxatdan o‘ting."), 401
    return start(row["id"])


@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify(ok=True)


from support import install_support
from farmer_api import install_farmer

install_support(app, txt)
from experience import install_team

install_team(app, require, txt, choice, start)
install_farmer(app, require)
from farmer_api import owned
from field_tools import install_tools

install_tools(app, require, owned)
from field_alerts import install_alerts

install_alerts(app, require)


@app.get("/")
def frontend():
    return send_from_directory(app.static_folder, "index.html")


from contract import install_contract

install_contract(app)

from pathlib import Path
from demo_account import enabled as demo_enabled, seed as seed_demo

@app.post("/api/demo")
def demo_login():
    if not demo_enabled():
        abort(404)
    # Convenience route uses the same persisted, restricted account.
    if os.getenv("AGROS_DEMO_PASSWORD"):
        return jsonify(error="Demo hisobga email va sozlangan parol orqali kiring."), 403
    return start(seed_demo())

SAMPLE = Path(__file__).parent / "data" / "demo_field"


@app.get("/api/sample")
def sample():
    scene = json.loads((SAMPLE / "sample.json").read_text(encoding="utf8"))["result"]
    wx = json.loads((SAMPLE / "weather.json").read_text(encoding="utf8"))
    return jsonify(
        scene=scene["acquired"],
        ndvi=scene["indices"]["NDVI"]["median"],
        weather=f"Open-Meteo · {wx['data']['daily']['time'][0]} · kunlik maksimum {wx['data']['daily']['temperature_2m_max'][0]} °C",
    )


@app.get("/api/sample/ndvi")
def sample_image():
    return send_from_directory(SAMPLE, "NDVI.png")


if __name__ == "__main__":
    from waitress import serve
    if demo_enabled():
        seed_demo()
    serve(app, host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "8766")))
