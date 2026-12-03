# Trening

Dala kundaligida foydalanuvchi roziligi, dala va kontur versiyasi saqlanadi. Yangi kuzatuv verified=false bilan boshlanadi. Agronomning mustaqil tasdig‘i va sanaga mos feature tayyorlash keyingi ma’lumot yig‘ish bosqichi. Qurilma telemetriyasi, demo qiymatlari yoki barg fotosuratlari Sentinel-2 uchun tasdiqlangan label sifatida ishlatilmaydi.

ml/train.py CSV’da field, day, consent, verified, target va FEATURES ro‘yxatidagi ustunlarni kutadi. target binar. Keyingi vaqt oralig‘ida qatnashgan dalalar treningdan chiqariladi. Ikkala bo‘limda ikki sinf, kamida ikki dala va yigirmata kuzatuv texnik minimum. Bular tadqiqot aniqligini kafolatlamaydi. Imputer va scaler faqat fit bo‘limida o‘rganiladi.

```powershell
python -m pip install -r ml/requirements.txt
python ml/train.py verified.csv 2026-08-01 ml/artifacts/baseline-v1
```

Mavjud artifact ustiga yozilmaydi. Chiqish evaluation.json va baseline.joblib. Dataset hash, PR average precision, ROC-AUC, Brier, chalkashlik matritsasi va classification report saqlanadi. Haqiqiy trening bajarilmadi. Mahalliy agronom tekshiruvi, alohida validatsiya va kelajak mavsumidagi baholashdan keyin inference promotion qarori qabul qilinadi.
