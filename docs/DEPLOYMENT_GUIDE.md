# Deployment va tiklash

PostgreSQL 16/PostGIS 3.4, Redis, migrate, Flask/Waitress, Celery worker va Beat compose.yaml da ta’riflangan. pgdata, redisdata va appdata doimiy volume. Appdata ichida rastrlar saqlanadi. Bitta scheduler ishlating.

## Eski bazani ko‘chirish

Berilgan ZIP va uning instance/platform.db nusxasi boshlang‘ich zaxiradir. Jonli ishlab turgan bazaga ulanish taqdim qilinmagan. Quyidagi buyruqlarni aynan ko‘chiriladigan bazaga ulangandan keyin bajaring. Operatsion backup uchun pg_dump foydalanuvchisiga o‘qish huquqi kerak.

```powershell
pg_dump -Fc -h localhost -U agros -d agros -f agros-before-pilot.dump
pg_restore --list agros-before-pilot.dump
```

Avval yangi alohida bazaga tiklab tekshiring. appdata rastrlari va muhitdagi maxfiy konfiguratsiyani ham alohida zaxiralang. Oddiy PG connection URL bilan pg_dump ishlaydi. Python uchun DATABASE_URL postgresql+psycopg prefiksini ishlatadi.

```powershell
docker compose up -d db redis
docker compose run --rm migrate
docker compose up -d app worker scheduler
docker compose ps
```

Mahalliy migratsiya buyrug‘i `python -m alembic upgrade head`. Konturga ega bo‘lmagan eski nuqtaviy dalalar yangi fermer dalasiga avtomatik aylantirilmaydi. Operator eski geometriyani GeoJSON sifatida olib, monitoring konturini foydalanuvchi bilan tasdiqlashi mumkin.

Production’da TLS terminatsiyasi, APP_ENV=production, alohida secretlar va backup jadvali talab etiladi. Redis va DB portlari tashqi tarmoqqa ochilmaydi. Kodda haqiqiy to‘lov yoki tashqi xabar yuborish credentiali yo‘q.
