"""Read-only demonstration account backed by the bundled observation snapshot."""
import hashlib
import json
import os
import shutil
import threading
from pathlib import Path
from sqlalchemy import select, insert, update
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy.exc import IntegrityError
from database import engine, orgs, users
from pilot_store import fields, versions, observations, weather, jobs, notes
from pilot_gis import measure, validate
from field_worker import ROOT
from field_alerts import sync
from field_weather import advisory

SAMPLE = Path(__file__).parent / 'data' / 'demo_field'
EMAIL = 'demo@agros.example'
DEFAULT_PASSWORD = 'AgrosDemo2026!'

def password():
    return os.getenv('AGROS_DEMO_PASSWORD') or DEFAULT_PASSWORD
LOCK = threading.Lock()

def enabled():
    flag = os.getenv('AGROS_DEMO_ENABLED', 'auto')
    # Public demo credentials must never enable a production account.
    if os.getenv('APP_ENV') == 'production':
        return False
    return flag in ('1', 'auto')

def seed():
    with LOCK:
        for attempt in range(2):
            try:
                return _seed()
            except IntegrityError:
                if attempt:
                    raise

def _seed():
    sample = json.loads((SAMPLE/'sample.json').read_text(encoding='utf8'))
    history = json.loads((SAMPLE/'history.json').read_text(encoding='utf8'))
    wx = json.loads((SAMPLE/'weather.json').read_text(encoding='utf8'))
    latest = sample['result']
    with engine.begin() as c:
        row = c.execute(select(users.c.id, orgs.c.demo, users.c.role, users.c.org, users.c.password).join(orgs,users.c.org==orgs.c.id).where(users.c.email==EMAIL)).mappings().first()
        if row:
            if not row['demo'] or row['role'] != 'viewer':
                raise ValueError('Demo hisob nomi band. Administratorga murojaat qiling.')
            # Upgrade the passwordless account from earlier releases.
            if not row['password'] or not check_password_hash(row['password'], password()):
                c.execute(update(users).where(users.c.id == row['id']).values(password=generate_password_hash(password())))
            return row['id']
        org = c.execute(insert(orgs).values(name='AGROS · Hakamlar demosi',kind='Fermer',demo=True)).inserted_primary_key[0]
        uid = c.execute(insert(users).values(org=org,email=EMAIL,password=generate_password_hash(password()),role='viewer')).inserted_primary_key[0]
        # Actual sample contour; crop/owner are unknown. Agronomic scenario is explicitly separate.
        info = dict(name='Surxondaryo · Sentinel-2 namuna dalasi',state='unknown')
        field = c.execute(insert(fields).values(org=org,active=True,version=1,details=info)).inserted_primary_key[0]
        rev = c.execute(insert(versions).values(field=field,version=1,geometry=sample['geometry'],metrics=measure(c,validate(sample['geometry'])))).inserted_primary_key[0]
        for h in history:
            if h['day'] == latest['acquired'][:10]:
                continue
            result = dict(acquired=h['day']+'T00:00:00Z',date_only=True,quality=h['quality'],indices={'NDVI':{'median':h['ndvi']},'NDMI':{'median':h['ndmi']}},layers=[],source='Earth Search · Sentinel-2 L2A (saqlangan tarix)',scenes=h['scenes'])
            digest=hashlib.sha256('|'.join(h['scenes']).encode()).hexdigest()
            c.execute(insert(observations).values(revision=rev,scene=digest,day=h['day'],result=result))
        digest=hashlib.sha256('|'.join(latest['scenes']).encode()).hexdigest()
        latest=dict(latest,directory=digest)
        target=ROOT/str(rev)/digest
        target.mkdir(parents=True,exist_ok=True)
        for layer in latest['layers']:
            shutil.copyfile(SAMPLE/(layer+'.png'),target/(layer+'.png'))
        c.execute(insert(observations).values(revision=rev,scene=digest,day=latest['acquired'][:10],result=latest))
        c.execute(insert(weather).values(revision=rev,kind='forecast',fetched=wx['fetched'],data=wx['data']))
        c.execute(insert(jobs).values(revision=rev,slot=0,due=0,status='completed',attempt=0,message='Arxivdagi Sentinel-2 namuna tahlili'))
        sync(c,rev,advisory(wx['data']['daily'],info))
        for msg in ['Namuna vazifa: NDVI past zonalarni joyida tekshirish. Kasallik tasdiqlanmagan.', 'Namuna vazifa: shamol prognozidan oldin dala ishlarini rejalashtirish.']:
            c.execute(insert(notes).values(org=org,field=field,kind='task',status='open',payload={'day':wx['data']['daily']['time'][0],'message':msg,'training_consent':False}))
        return uid
