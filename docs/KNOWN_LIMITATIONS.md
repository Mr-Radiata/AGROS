# Pilot cheklovlari

- Mavsumiy 2–3 yillik arxiv, lokal stress maydonini kalibrlash va kasallikka xos tasdiqlangan model ochiq. Hozir 120 kunlik Sentinel oynasi ishlatiladi.
- NDMI barg/suv bilan bog‘liq optik signal. NDRE azot miqdorini bevosita o‘lchamaydi. Past NDVI uchun kasallik tashxisi chiqarilmaydi.
- Ekin tavsiyasi mavsum va suv chegarasiga tayangan shartli saralash. Mahalliy nav, rotatsiya, tuproq va ko‘p yillik iqlim kalibratsiyasi yetishmaydi.
- Hosil oynasi navi bo‘yicha GDD modeli bilan validatsiyalanmagan. O‘g‘itlash jurnali bor, tasdiqlangan laboratoriya dozasi yoki kimyoviy preparat katalogi yo‘q.
- Admin hisoblagichlari va narx taklifi mavjud. Haqiqiy to‘lov, aktiv pullik obuna davrlari, MRR/ARR, sof foyda va billing integratsiyasi tayyor emas.
- Kengaytirilgan mavsumlar bazasi, to‘liq ruscha/inglizcha interfeys, tashqi xabarnomalar, to‘liq kasallik katalogi va ML registry keyingi bosqichda.
- Ob-havo griddagi model prognozi. Tarixiy qayta tahlil prognoz arxivi o‘rnida backtesting uchun ishlatilmaydi.
- GeoBoundaries chegaralari soddalashtirilgan va manba yiliga tegishli. Chegaradagi istisnolar va keyingi ma’muriy bo‘linishlar operatsion tekshiruv talab qiladi.
- Docker mavjud bo‘lmagan ushbu hostda compose konteynerlari ishga tushirilmadi. Native PostgreSQL/PostGIS va mahalliy Chrome alohida tekshirildi.
- Juda ko‘p dalalar, rastr xotirasi, parallel worker yuklamasi va tashqi servis kvotalari bo‘yicha yuk testi hali bajarilmagan.
