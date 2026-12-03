# AGROS — Smart Agriculture Platform

**Satellite Intelligence · Artificial Intelligence · Precision Agriculture**

AGROS — sun’iy yo‘ldosh tasvirlari, meteorologik ma’lumotlar va intellektual tahlil algoritmlari asosida qishloq xo‘jaligida samarali qarorlar qabul qilishga yordam beruvchi raqamli platforma.

Platforma fermerlar, dehqonlar, tomorqa egalari, agroklasterlar hamda qishloq xo‘jaligida faoliyatini boshlayotgan yoshlar uchun mo‘ljallangan.

**Pilot hudud:** Surxondaryo viloyati, O‘zbekiston.

**Mahsulot bosqichi:** MVP — Minimum Viable Product.

---

## Loyiha maqsadi

AGROS qishloq xo‘jaligi jarayonlarini raqamlashtirish, ekin maydonlarini masofadan monitoring qilish, agrotexnik xavflarni baholash va ma’lumotlarga asoslangan qarorlar qabul qilish imkoniyatini yaratadi.

Platformaning asosiy maqsadlari:

- Ekin maydonlarini masofadan monitoring qilish.
- Hosildorlikka tahdid soluvchi omillarni erta baholash.
- Suv va boshqa qishloq xo‘jaligi resurslaridan samarali foydalanish.
- Fermerlarga individual agrotexnik tavsiyalar taqdim etish.
- Qishloq xo‘jaligida iqtisodiy yo‘qotishlarni kamaytirish.
- Zamonaviy texnologiyalarni kichik yer egalari uchun ham ommalashtirish.

## Platformaning asosiy imkoniyatlari

| Modul | Funksional imkoniyat |
|---|---|
| GIS Field Management | Yer maydonlarini xaritada ixtiyoriy kontur orqali belgilash va avtomatik o‘lchash |
| Satellite Monitoring | Sentinel-2 tasvirlari asosida ekin maydonlarini monitoring qilish |
| Vegetation Analytics | Vegetatsiya indekslarini hisoblash va vizual tahlil qilish |
| Weather Intelligence | Hududga mos meteorologik ma’lumotlar va prognozlar |
| Crop Intelligence | Hudud va ekin xususiyatlariga asoslangan agrotexnik tavsiyalar |
| Irrigation Analytics | Ekinlarning suvga bo‘lgan ehtiyojini hisoblash |
| Risk Assessment | Ekinlar rivojlanishiga ta’sir qiluvchi xavf omillarini baholash |
| Farmer Dashboard | Individual monitoring va boshqaruv paneli |
| Subscription Management | Yer maydoniga asoslangan moslashuvchan obuna tizimi |

## Ishlash prinsipi

AGROS yagona ma’lumotlarni qayta ishlash arxitekturasi asosida faoliyat yuritadi.

**1. Hududni belgilash**

Foydalanuvchi interaktiv xarita orqali o‘z yer maydonining geografik chegaralarini belgilaydi. Platforma hududning maydoni va geografik koordinatalarini avtomatik hisoblaydi.

**2. Ma’lumotlarni yig‘ish**

Belgilangan geografik hudud bo‘yicha Sentinel-2 sun’iy yo‘ldosh kuzatuvlari va meteorologik ma’lumotlar olinadi.

**3. Geospatial Processing**

Sun’iy yo‘ldosh tasvirlari qayta ishlanadi, dala chegaralari bo‘yicha ajratiladi va vegetatsiya indekslari hisoblanadi.

**4. Intelligent Analytics**

Vegetatsiya ko‘rsatkichlari, meteorologik parametrlar va ekin xususiyatlari birlashtirilib, agrotexnik tahlil amalga oshiriladi.

**5. Decision Support**

Tahlil natijalari fermerning shaxsiy boshqaruv panelida xaritalar, grafiklar, ogohlantirishlar va amaliy tavsiyalar ko‘rinishida taqdim etiladi.

## Sun’iy yo‘ldosh texnologiyalari

Platformaning asosiy masofaviy monitoring manbasi — Copernicus dasturining Sentinel-2 sun’iy yo‘ldosh ma’lumotlari.

Sentinel-2 multispektral tasvirlari ekin maydonlaridagi vegetatsiya holati va o‘zgarishlarni tahlil qilish imkonini beradi.

| Indeks | Tahlil yo‘nalishi |
|---|---|
| NDVI | Vegetatsiya faolligi va o‘simliklarning rivojlanishi |
| NDMI | O‘simliklardagi namlik bilan bog‘liq o‘zgarishlar |
| NDRE | Xlorofill va vegetatsiya stressi bilan bog‘liq ko‘rsatkichlar |

Sun’iy yo‘ldosh ma’lumotlarini olish va qayta ishlashda STAC kataloglari, geospatial raster processing va fazoviy tahlil algoritmlaridan foydalaniladi.

## Meteorologik tahlil

AGROS meteorologik ma’lumotlarni yer maydonining geografik koordinatalari bilan bog‘laydi.

Meteorologik tahlil quyidagi parametrlarni qamrab oladi:

- Havo harorati.
- Atmosfera namligi.
- Yog‘ingarchilik.
- Shamol tezligi.
- Ob-havo prognozi.
- Referens evapotranspiratsiya — ET₀.

Ushbu ko‘rsatkichlar agrotexnik xavflarni baholash va sug‘orish bo‘yicha tavsiyalar shakllantirishda qo‘llaniladi.

## Intelligent Decision Support

AGROS intellektual tahlil tizimi sun’iy yo‘ldosh ma’lumotlari, meteorologik parametrlar, geografik xususiyatlar va agronomik bilimlarni yagona analitik jarayonga birlashtiradi.

MVP arxitekturasida quyidagi yondashuvlar qo‘llaniladi:

- Multispectral image processing.
- Geospatial analytics.
- Vegetation index analysis.
- Agroclimatic risk assessment.
- Rule-based decision support.
- Agronomic mathematical modeling.
- Historical data analysis.

Platformaning modulli arxitekturasi Machine Learning modellarini integratsiya qilish va mahalliy agroklimatik ma’lumotlar asosida rivojlantirishga mo‘ljallangan.

## Texnologik stack

| Qatlam | Texnologiya |
|---|---|
| Backend | Python, Flask |
| Frontend | HTML5, CSS3, JavaScript |
| Database | PostgreSQL, SQLite |
| Spatial Database | PostGIS |
| ORM | SQLAlchemy |
| GIS | Leaflet, Shapely, PyProj |
| Satellite Processing | Sentinel-2, STAC API, Rasterio |
| Data Processing | NumPy, Pandas |
| Weather Integration | Open-Meteo API |
| Background Processing | Worker-based asynchronous processing |
| Infrastructure | Docker, Docker Compose |
| Testing | Pytest, Playwright |
| Architecture | Modular REST API |

## Tizim arxitekturasi

```text
                  AGROS Platform
                        |
                  Web Application
                        |
                    REST API
                        |
        +---------------+---------------+
        |               |               |
   GIS Engine     Satellite Engine   Weather Engine
        |               |               |
        +---------------+---------------+
                        |
              Intelligent Analytics
                        |
               Recommendation Engine
                        |
              PostgreSQL / PostGIS
                        |
                Farmer Dashboard
```

Modulli arxitektura platformani yangi hududlar, ekin turlari, ma’lumot provayderlari va analitik modellar bilan kengaytirish imkonini beradi.

## Raqobatdagi ustunlik

AGROS’ning mahsulot strategiyasi quyidagi tamoyillarga asoslangan:

- Qo‘shimcha IoT qurilmalarini majburiy o‘rnatmasdan masofaviy monitoring.
- Mahalliy agroklimatik sharoitlarga moslashtirilgan tahlil.
- Fermerlar va kichik yer egalari uchun hamyonbop xizmat.
- Geografik hudud asosida individual monitoring.
- Ekinlarni ekishdan yig‘im-terimgacha qo‘llab-quvvatlashga yo‘naltirilgan mahsulot strategiyasi.
- Katta geografik hududlarga kengaytirish imkonini beruvchi dasturiy arxitektura.

## Biznes model

AGROS SaaS — Software as a Service obuna modeli asosida tijoratlashtiriladi.

Xizmat narxi foydalanuvchining monitoring qilinadigan yer maydoniga qarab belgilanadi.

| Yer maydoni | Yillik tarif |
|---|---|
| 1 gektargacha | $5 — jami |
| 1 gektardan yuqori | $10 — har bir gektar uchun |

Platforma oylik va yillik obuna modelini qo‘llab-quvvatlashga mo‘ljallangan.

Masofaviy ma’lumotlar va dasturiy tahlilga asoslangan yondashuv har bir dalada alohida apparat infratuzilmasini o‘rnatish zaruratini kamaytiradi.

## Ishga tushirish

### Local Development Environment

Minimal talablar:

- Python 3.11 yoki undan yuqori.
- Zamonaviy veb-brauzer.
- Tashqi ma’lumotlar integratsiyasi uchun internet aloqasi.

Windows operatsion tizimida loyiha papkasidagi quyidagi faylni ishga tushiring:

```bash
start.cmd
```

Veb-ilova:

```text
http://127.0.0.1:8877
```

Mahalliy muhit platformani namoyish qilish, funksional sinovdan o‘tkazish va ishlab chiqish uchun mo‘ljallangan.

### PostgreSQL & PostGIS Deployment

Docker asosidagi muhitda ishga tushirish:

```powershell
Copy-Item .env.example .env
notepad .env
docker compose up --build -d
```

Servislar holatini kuzatish:

```powershell
docker compose logs -f app worker
```

Veb-ilova:

```text
http://127.0.0.1:8766
```

Muhit konfiguratsiyasi `.env` fayli orqali boshqariladi. Ma’lumotlar bazasi rekvizitlari va maxfiy kalitlar dastur kodidan alohida saqlanadi.

## Quality Assurance

AGROS dasturiy komponentlarini tekshirish uchun avtomatlashtirilgan testlash infratuzilmasidan foydalaniladi.

Testlash yo‘nalishlari:

- Backend funksional testlari.
- Geografik hisob-kitoblar.
- Ma’lumotlar bazasi integratsiyasi.
- API endpointlari.
- Ma’lumotlarni qayta ishlash.
- Brauzer orqali funksional sinovlar.

Testlarni ishga tushirish:

```powershell
python -m pip install -r requirements.txt pytest
python -m pytest -q
```

## Data Sources

- Copernicus Sentinel-2 — multispektral sun’iy yo‘ldosh ma’lumotlari.
- Earth Search STAC — geospatial ma’lumotlar katalogi.
- Open-Meteo — meteorologik ma’lumotlar va prognozlar.
- FAO metodologiyasi — agrotexnik va sug‘orish hisob-kitoblari.

## Development Roadmap

### Phase 1 — MVP

- Geografik yer maydonlarini boshqarish.
- Sentinel-2 monitoringi.
- Meteorologik integratsiya.
- Vegetatsiya tahlili.
- Individual fermer kabineti.
- Agrotexnik qarorlarni qo‘llab-quvvatlash.

### Phase 2 — Advanced AI

- Mahalliy agroklimatik datasetlarni shakllantirish.
- Machine Learning modellarini o‘qitish.
- Kasallik xavfini prognozlash.
- Ekin tanlash algoritmlarini rivojlantirish.
- O‘g‘itlash va yig‘im-terim bo‘yicha individual prognozlar.

### Phase 3 — Commercial Scaling

- PlanetScope ma’lumotlari integratsiyasi.
- Obuna va to‘lov tizimlarini rivojlantirish.
- Mobil platforma.
- Agroklasterlar bilan hamkorlik.
- O‘zbekistonning boshqa viloyatlariga kengayish.

## Documentation

- [Project Architecture & Audit](docs/PROJECT_AUDIT.md)
- [Deployment Guide](docs/DEPLOYMENT_GUIDE.md)
- [Product Demonstration](docs/DEMO_GUIDE.md)
- [Implementation Report](docs/FINAL_IMPLEMENTATION_REPORT.md)
- [Quality Assurance](docs/TEST_REPORT.md)

---

**AGROS**

*Turning satellite data into agricultural decisions.*

**Har bir gektar ortidagi mehnatni himoya qiluvchi texnologiya.**

Developed by Moving Team | Uzbekistan | 2026