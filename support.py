import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from getpass import getpass
from flask import jsonify, request
from sqlalchemy import Table, Column, Integer, String, insert, select, update, delete
from werkzeug.security import generate_password_hash
from database import engine, meta, users

leads=Table("contact_requests",meta,Column("id",Integer,primary_key=True),Column("name",String(120)),Column("email",String(180)),Column("message",String(2000)))
recovery=Table("password_resets",meta,Column("digest",String(64),primary_key=True),Column("uid",Integer,nullable=False),Column("expires",Integer,nullable=False))

def now(): return int(datetime.now(timezone.utc).timestamp())
def issue(email):
    if email == "demo@agros.example": raise ValueError("Demo paroli sozlamalar orqali boshqariladi.")
    with engine.begin() as c:
        uid=c.execute(select(users.c.id).where(users.c.email==email,users.c.password.is_not(None))).scalar_one()
        token=secrets.token_urlsafe(32)
        c.execute(delete(recovery).where(recovery.c.uid==uid))
        c.execute(insert(recovery).values(uid=uid,digest=hashlib.sha256(token.encode()).hexdigest(),expires=now()+900))
    return token

def install_support(app,txt):
    @app.post("/api/contact")
    def contact():
        d=request.json
        with engine.begin() as c: c.execute(insert(leads).values(name=txt(d,"name"),email=txt(d,"email",180),message=txt(d,"message",2000)))
        return jsonify(ok=True)

    @app.post("/api/recover")
    def recover():
        d=request.json
        password=txt(d,"password",128)
        if len(password)<10: raise ValueError("Parol kamida 10 belgi bo‘lsin.")
        digest=hashlib.sha256(txt(d,"token").encode()).hexdigest()
        with engine.begin() as c:
            uid=c.execute(delete(recovery).where(recovery.c.digest==digest,recovery.c.expires>=now()).returning(recovery.c.uid)).scalar_one_or_none()
            if not uid: raise ValueError("Kod xato yoki amal qilish muddati tugagan.")
            c.execute(update(users).where(users.c.id==uid).values(password=generate_password_hash(password)))
        return jsonify(ok=True)

if __name__=="__main__":
    print(issue(input("Tasdiqlangan foydalanuvchi emaili: ").strip().lower()))
