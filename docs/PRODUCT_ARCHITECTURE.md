# Mahsulot arxitekturasi

Flask sahifani va sessiyali API’ni beradi. Mahalliy Leaflet, Geoman va Chart.js aktivlari kabinetga yuklanadi. Dala yaratilganda bitta SQL tranzaksiyada tashkilotga tegishli dala, uning birinchi geometriya versiyasi va tahlil vazifasi saqlanadi. HTTP javobi rastr yuklanishini kutmaydi.

Celery Beat muddati kelgan vazifalarni Redis orqali workerga yuboradi. Worker SQL shartli UPDATE orqali vazifani egallaydi. Har bir kuzatuv alohida tranzaksiyada yoziladi. Xarita endpointi rastr faylini yuborishdan oldin sessiya tashkiloti va faol geometriya versiyasini tekshiradi. Ob-havo joriy kech saqlanishi va davriy yangilanishi mumkin. Muddatli profilaktik tavsiyalar dala kartasi va prognozga bog‘lanadi.

Asosiy hisoblarda sun’iy statistika yo‘q. Demo konturi va keshi data/demo_field ichida. Mahalliy preview uchun SQLAlchemy SQLite adapteri, geodezik maydon hisobi va bitta fon oqimi ishlatiladi.
