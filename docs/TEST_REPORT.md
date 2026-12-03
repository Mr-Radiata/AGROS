# Tayyor nusxa sinovlari

2026-12-03. Python 3.11, mahalliy Windows va Chrome.

- SQLite’da 14 pytest holati o‘tdi. PostgreSQL 18 + PostGIS 3.7’da ham ayni 14 test o‘tdi. Sinovlar poligon, maydon, tenant izolyatsiyasi, CSRF, tarif, versiyalash, sug‘orish, yordamchi, jurnal, SCL, scale/offset va ikkita rastrning birlashishini tekshiradi.
- Chrome brauzerida 360 va 1920 pikselda hisob ochish, L shakl chizish, saqlash, tahrirlash, chiqish va qayta kirish o‘tdi.
- Earth Search va Open-Meteo jonli tekshirildi. Namuna konturida 2026-11-24 kuzatuvidan 414 yaroqli piksel olindi. Qisman tarix saqlandi. Katta tarixiy so‘rovda tarmoq uzilishi ham kuzatildi. Avval saqlangan NDVI qatlamiga API 200 qaytardi.
- Compose konteyner sinovi bajarilmagan. Ushbu hostda Docker yo‘q.

Takrorlash: python -m pytest -q. PostGIS sinovi oldidan AGROS_TEST_DB ni alohida sinov bazasiga o‘rnating. Chrome sinovi uchun python -m pip install playwright, PILOT_URL muhit o‘zgaruvchisi va python tests/pilot_browser.py ishlatiladi.
