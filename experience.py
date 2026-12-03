"""Tenant-scoped onboarding, maintenance requests and team invitations."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import secrets
from flask import jsonify, request, g, abort
from sqlalchemy import Table, Column, Integer, String, JSON, ForeignKey, insert, select, update, delete
from werkzeug.security import generate_password_hash
from database import engine, meta, orgs, users
from AGROSALT.agronomy import field_data
profiles=Table("onboarding_profiles",meta,Column("org",Integer,ForeignKey("organizations.id"),primary_key=True),Column("data",JSON,nullable=False))
invites=Table("team_invitations",meta,Column("id",Integer,primary_key=True),Column("org",Integer,ForeignKey("organizations.id")),Column("email",String(180)),Column("role",String(30)),Column("digest",String(64),unique=True),Column("expires",Integer),Column("status",String(30)))

now=lambda:int(datetime.now(timezone.utc).timestamp())

def install_experience(app,require,add,records,ref,txt,choice,plans,start):
    @app.get("/api/experience")
    @require()
    def experience():
        org=g.user["org"]
        with engine.connect() as c:
            profile=c.execute(select(profiles.c.data).where(profiles.c.org==org)).scalar() or {}
            invitations=[dict(r) for r in c.execute(select(invites.c.id,invites.c.email,invites.c.role,invites.c.status,invites.c.expires).where(invites.c.org==org)).mappings()] if g.user["role"]=="owner" else []
            return jsonify(profile=profile,invitations=invitations,service=records(c,org,"service"),email=g.user["email"])

    @app.post("/api/onboarding")
    @require("owner")
    def onboarding():
        org=g.user["org"]
        d=request.json
        step=d.get("step")
        if step not in (4,5,6,7): raise ValueError("Bosqichni tekshiring.")
        with engine.begin() as c:
            c.execute(select(orgs.c.id).where(orgs.c.id==org).with_for_update())
            p=c.execute(select(profiles.c.data).where(profiles.c.org==org)).scalar_one_or_none()
            data=dict(p or {})
            if step>data.get("next",4): raise ValueError("Avval oldingi bosqichni saqlang.")
            if step==4: data["water"]=choice(d,"water",("Kanal","Quduq","Suv ombori","Boshqa"))
            elif step==5: data["hardware"]=choice(d,"hardware",("Mavjud","O‘rnatish kerak","Keyin tanlayman"))
            elif step==6 and d.get("field") and not data.get("field"):
                data["field"]=add(c,org,"field",dict(**field_data(d["field"]),source="Qo‘lda"))
            elif step==7:
                plan=choice(d,"plan",plans)
                c.execute(update(orgs).where(orgs.c.id==org).values(plan=plan))
                data["complete"]=True
            data["next"]=max(data.get("next",4),min(step+1,7))
            if p is None: c.execute(insert(profiles).values(org=org,data=data))
            else: c.execute(update(profiles).where(profiles.c.org==org).values(data=data))
        return jsonify(profile=data)

    @app.post("/api/service")
    @require("owner","operator")
    def service():
        d=request.json
        with engine.begin() as c:
            device,_=ref(c,g.user["org"],"device",d.get("device"))
            add(c,g.user["org"],"service",dict(device=device,kind=choice(d,"kind",("Kalibratsiya","O‘rnatish","Integratsiya")),note=txt(d,"note"),status="So‘rov saqlandi"))
        return jsonify(ok=True)

    install_team(app,require,txt,choice,start)

def install_team(app,require,txt,choice,start):
    @app.post("/api/invitations")
    @require("owner")
    def invite():
        from re import fullmatch
        email=txt(request.json,"email",180).lower()
        if not fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email): raise ValueError("Email manzilini tekshiring.")
        role=choice(request.json,"role",("viewer","operator"))
        token=secrets.token_urlsafe(32)
        with engine.begin() as c:
            if c.execute(select(users.c.id).where(users.c.email==email)).first(): raise ValueError("Bu email bilan hisob mavjud.")
            c.execute(update(invites).where(invites.c.org==g.user["org"],invites.c.email==email,invites.c.status=="pending").values(status="revoked"))
            c.execute(insert(invites).values(org=g.user["org"],email=email,role=role,status="pending",expires=now()+86400*3,digest=sha256(token.encode()).hexdigest()))
        return jsonify(token=token)

    @app.post("/api/accept-invitation")
    def accept():
        d=request.json
        pw=txt(d,"password",128)
        if len(pw)<10: raise ValueError("Parol kamida 10 belgi bo‘lsin.")
        with engine.begin() as c:
            r=c.execute(update(invites).where(invites.c.digest==sha256(txt(d,"token").encode()).hexdigest(),invites.c.status=="pending",invites.c.expires>=now()).values(status="accepted").returning(invites.c.org,invites.c.email,invites.c.role)).mappings().first()
            if not r: raise ValueError("Taklif muddati tugagan yoki ishlatilgan.")
            uid=c.execute(insert(users).values(**r,password=generate_password_hash(pw))).inserted_primary_key[0]
        return start(uid)
