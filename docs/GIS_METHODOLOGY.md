# GIS hisoblash

GeoJSON longitude, latitude tartibida EPSG:4326. Leaflet toGeoJSON koordinatalarni GeoJSON tartibiga o‘tkazadi. Server yopilgan chiziq, takroriy vertex, 4 000 nuqta limiti, bo‘shlik, topologiya va pilot chegarasini tekshiradi. Teshiklar va bir necha qismlardan tashkil topgan dala qabul qilinadi. Maydon mijoz yuborgan raqamdan olinmaydi.

PostGIS ST_Area(g::geography), ST_Perimeter(g::geography) va ST_PointOnSurface ishlatadi. Mahalliy preview WGS84 ellipsoidida pyproj.Geod ishlatadi. Frontend chizish vaqtida sferik taxmin beradi. Narx hisobida bitta tashkilot faol dalalarining topologik birlashmasi olinadi va pul Decimal bilan sentgacha yaxlitlanadi.

Tahrirlangan geometriya uchun eski kontur va uning kuzatuvlari saqlanadi. Rasmiy kadastr chegarasi faqat vakolatli kadastr manbasidan tasdiqlanishi mumkin.
