# Xavfsizlik

Werkzeug parol xeshi, 12 soatlik sessiya, login vaqtida CSRF rotatsiyasi va parol o‘zgarganda sessiya versiyasini bekor qilish saqlangan. Cookie HttpOnly va SameSite=Lax. Production rejimida Secure yoqiladi. Eski session.key arxivdan ishchi nusxaga olinmagan. Tiklash tokeni support.py orqali operator tomonidan beriladi va bir martalik xesh sifatida saqlanadi.

Yozish so‘rovlari CSRF, rol va server validatsiyasidan o‘tadi. Agregatlar va rastr yo‘llari ham tashkilot bo‘yicha tekshiriladi. Kontur 4 000 tugun, bitta HTTP body 2 MB va rastr panjarasi 1,5 mln piksel bilan cheklangan. Sentinel aktivlari ikki ruxsat etilgan HTTPS S3 hostidan o‘qiladi. Frontend kiritilgan matnni ekranga chiqarishda escape yoki textContent ishlatadi.

Anonim forma chastota cheklovi bitta jarayon ichida. Production oldidan markazlashgan rate limiting, platforma admin rollarini boshqarish, kengaytirilgan audit log, TLS va backup tiklash sinovi kerak. Admin roli oddiy ro‘yxatdan o‘tish orqali berilmaydi.
