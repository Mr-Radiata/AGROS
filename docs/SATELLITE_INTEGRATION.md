# Sentinel-2

STAC intersects va 120 kunlik sana diapazoni, sahifalash, tile cloud cover < 90%. Bitta kun va orbitada kesishgan plitalar yagona dala panjarasida birlashtiriladi. 2026-12-03 kuni sentinel-2-c1-l2a katalogida red, green, blue, nir, nir08, rededge1, swir16 va scl assetlari tekshirildi.

WarpedVRT dala bounds bo‘yicha taxminan 10 metrlik EPSG:4326 panjarasiga moslaydi. Optik kanallarda bilinear, SCLda nearest. Scale va offset har bir asset metadatasidan olinadi. 20 metrli kanal resampling orqali yangi fizik detal bermaydi. SCL 4 va 5, poligon niqobi va chekli qiymatlar tahlilga kiradi. NDVI, NDMI, NDRE, SAVI, EVI, MSI va GNDVI qiymatlari uchun o‘rtacha, median, min/max, std, kvartillar, P10/P90, piksel soni va qamrov saqlanadi.

MIN_PIXELS=5 va MIN_COVERAGE=0.5 boshlang‘ich muhandislik chegaralari. Bu qiymatlar mahalliy agronomik benchmark bilan kalibrlanishi kerak. Ishonchli kuzatuv alohida saqlanadi. Kam ma’lumot kelishi oldingi ishonchli kuzatuvni almashtirmaydi. PNG qatlamlari hamda yangi tahlillarda ko‘p kanalli GeoTIFF va SHA-256 metadata mahalliy diskka yoziladi.

Earth Search manbasi https://earth-search.aws.element84.com/v1. Scene availability va bulutlilik sabab har kuni yangi kuzatuv kafolatlanmaydi. Har 12 soatlik slot uchun bitta job, konfliktga chidamli observation unique constraint va xatodan keyin ortuvchi kutish oralig‘i ishlatiladi.
