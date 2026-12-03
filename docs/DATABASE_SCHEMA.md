# Ma’lumotlar bazasi

| Jadval | Asosiy munosabat yoki cheklov |
|---|---|
| organizations, users | Bir foydalanuvchi bitta tashkilotga mansub, email yoki telefon identifikatori takrorlanmaydi |
| pilot_fields | org, faol holat, joriy versiya, ekin kartasi |
| pilot_field_versions | field + version unique, GeoJSON WGS84, serverda topilgan maydon, perimetr va ichki nuqta |
| pilot_jobs | revision + slot unique, urinish, keyingi muddat, holat, xato xabari |
| pilot_observations | revision + scene unique, sana, indeks statistikalari, rastr metama’lumoti |
| pilot_weather | revision + kind unique, oxirgi forecast yoki history javobi va olingan vaqt |
| pilot_alerts | revision + day + indicator unique, dalil va bajarilish holati |
| pilot_field_notes | tashkilot, dala, kundalik turi, sana, rozilik, kirituvchi, kontur versiyasi |
| team_invitations, password_resets | Muddati cheklangan token xeshlari |
| records, telemetry_events, demo_snapshots | Oldingi tizim ma’lumotlari |

PostGIS’da kontur ifodasiga GiST indeks yaratiladi. Tarif faol konturlarning birlashmasidan hisoblanadi. Arxivlash dala va tarixni saqlaydi. Geometriya versiyasi ekin mavsumi modelining o‘rnini to‘liq bosmaydi. Alembic reviziyalari migrations/versions ichida.
