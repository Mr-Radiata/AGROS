# API shartnomasi

GET /api/v1/openapi.json ishlayotgan Flask marshrutlaridan OpenAPI 3.0 hujjatini beradi. API sessiya cookie bilan ishlaydi. GET /api/session orqali olingan csrf qiymatini POST, PATCH va DELETE so‘rovlarida X-CSRF-Token sarlavhasiga kiriting. Login yoki ro‘yxatdan keyin qaytgan yangi tokenni ishlating.

| Vazifa | Endpoint |
|---|---|
| Hisob | POST /api/register, /api/login, /api/logout, /api/recover |
| Birinchi dala | POST /api/v1/fields — name, state, geometry. planted holatida crop majburiy |
| Geometriya | POST /api/v1/fields/validate-geometry, PATCH /api/v1/fields/{id}/geometry — version va geometry |
| Arxivlash | DELETE /api/v1/fields/{id} |
| Kuzatuv | GET /api/v1/fields/{id}/satellite/observations, POST /satellite/refresh, GET /api/v1/jobs/{id} |
| Indeks va xarita | GET /api/v1/fields/{id}/indices, /layers, /timeseries, /raster/{digest}/{layer} |
| Meteorologiya | GET /api/v1/fields/{id}/weather/{current,hourly,forecast,history} |
| Agronomiya | GET /api/v1/fields/{id}/{health,risks,recommendations,irrigation,harvest,fertilization} |
| Ekin tanlash | POST /api/v1/fields/{id}/crop-suitability — days va water_mm |
| Kundalik | POST /api/v1/fields/{id}/observations — kind, message, day, training_consent |
| Yordamchi | POST /api/v1/assistant/chat — field va question |
| Kabinet | GET /api/v1/dashboard, /reports, /tasks, /alerts, /subscriptions/current, /admin |
| Narx | GET /api/v1/pricing?area=1.5, POST /api/v1/subscriptions/quote |
| Hamkorlar | POST /api/invitations, /api/accept-invitation |

Takrorlangan login 409, eskirgan kontur versiyasi 409, kiritish xatosi 400, sessiyasiz so‘rov 401, ruxsatsiz rol 403, boshqa tashkilot dalasi 404, keshi mavjud bo‘lmagan ob-havo uzilishi 503. Xatolik matni error kalitida. Jurnal 50 tadan sahifalanadi. Kengaytirilgan umumiy filtrlash va saralash keyingi bosqichda.
