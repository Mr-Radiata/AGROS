# AGROS — frontend dizayn yangilanishi

- Bosh sahifa, brend belgisi, mahsulot imkoniyatlari, ish jarayoni, tarif kartalari va aloqa formasi yangilandi. Hero fonida boshqa veb-sayt skrinshoti o‘rniga original sxematik SVG ishlatiladi. Ushbu tasvir real NDVI kuzatuvi emasligi belgilangan.
- Fermer kabinetida yon menyu, KPI kartalari, dala tanlash, xarita, indekslar kartalari, grafik va prognoz jadvali qayta dizayn qilindi. Mavjud API manzillari, forma IDlari va biznes hisoblash qoidalari saqlandi.
- Modal oynalar, xarita boshqaruvlari, mobil moslashuv va klaviatura fokus holatlari takomillashtirildi.
- Backend, migratsiyalar, ML, provider integratsiyalari va ma’lumotlar bazasiga o‘zgartirish kiritilmadi.

## Sinov
`node --check web/pilot.js` muvaffaqiyatli.
Chromium/Playwright orqali lokal HTML/CSS/JS va nazoratli mock API javoblari bilan 360, 768, 1440, 1920 px kengliklar, tarif hisoblagichi (5 ga: $5/oy, $50/yil), demo oynasi, kirish interfeysi, kabinet, grafik, ob-havo jadvali va dala chizish oynasi tekshirildi. Sahifada gorizontal overflow va JavaScript pageerror qayd etilmadi. Tashqi xarita qatlamlari, haqiqiy autentifikatsiya, PostGIS, worker, Sentinel-2/Open-Meteo so‘rovlari va jonli server bu sinovda tekshirilmagan. Mavjud backend testlari o‘zgartirilmagan.

Ishga tushirish uchun README.md dagi avvalgi yo‘riqnomadan foydalaning. Mavjud o‘rnatishda faqat frontendning o‘zgargan fayllarini ko‘chirish mumkin: web/index.html, web/pilot.css, web/pilot.js va web/assets/field-atlas.svg. Bazani yoki .env faylini almashtirmang.
