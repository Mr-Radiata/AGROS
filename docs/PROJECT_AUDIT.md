# AGROS — dastlabki audit
2026-12-03. Manba: Desktop/AGROS_POSTGRES_INDEXED.zip. Asl arxiv zaxira sifatida saqlandi. Undagi session.key yangi nusxaga olinmadi. Hech qanday tashqi ishlab turgan baza taqdim etilmagan.

| Qism | Topilma | Qaror |
|---|---|---|
| app.py, support.py | Flask, Werkzeug parol xeshlash, tashkilot bo‘yicha rollar, CSRF, tiklash kodi | Hisoblar va sessiya formatini saqlash, barcha o‘zgartiruvchi metodlarni himoyalash |
| database.py, postgres.sql | SQLAlchemy Core, JSONB records, avtomatik DDL, standart parol | Eski ma’lumotlarni saqlab, dala versiyalari va vazifalarni qo‘shish |
| geography, infrastructure, web/map | Eski xarita dalaning individual raster natijasini bermaydi | Ixtiyoriy Polygon/MultiPolygon va GIS o‘lchovi |
| AGROSALT | Markaziy piksel, uchta kanal, eski agronomik talab hisobi | Dala niqobi, SCL va meteorologiyaga asoslangan hisob |
| HACATON, integrations, operations, commerce, experience | Suv taqsimoti, qurilma, buyurtma va eski tariflar | Yangi ilovada eski endpointlarni ro‘yxatdan o‘tkazmaslik |
| web, data/demo_seed.json | Tayyor dizayn resurslari, Leaflet, namuna statistika | Brend resurslari va Leafletni qayta ishlatish, yangi foydalanuvchini bo‘sh kabinetga kiritish |
| tests, docs | Eski mahsulot ssenariylari | Alohida yangi API, GIS va brauzer tekshiruvlari |
| compose, Dockerfile | PostGIS mavjud, worker va scheduler yo‘q | Fon vazifalari, doimiy disk, majburiy production secretlar |
