# DataFlow — Flask asosida ma'lumotlarni qayta ishlovchi veb-ilova

**Fan:** Veb-tizimlar (30a-24 guruh)
**Kurs loyihasi mavzusi:** Python Flask freymvorki asosida ma'lumotlarni qayta ishlovchi veb-ilova ishlab chiqish
**Bajaruvchi:** Oxunova Umida

## Loyiha maqsadi
Foydalanuvchi CSV yoki Excel faylni yuklaydi, tizim uni avtomatik tahlil qiladi, tozalaydi, saralaydi,
guruhlaydi va natijani diagramma ko'rinishida ko'rsatadi. Qayta ishlangan ma'lumotni CSV sifatida yuklab olish mumkin.

## Imkoniyatlar
- CSV / XLSX faylni yuklash (10 MB gacha), kodlashni avtomatik aniqlash
- Umumiy statistika: qatorlar, ustunlar, bo'sh katakchalar, takroriy qatorlar
- Har bir ustun bo'yicha: tur, bo'sh, noyob, min, max, o'rtacha, mediana, std
- Tozalash: takrorlarni o'chirish, bo'sh qatorlarni o'chirish, bo'shliqlarni tozalash,
  raqamli bo'shlarni o'rtacha / mediana / nol bilan to'ldirish
- Qidirish, saralash va sahifalash
- Guruhlash (yig'indi, o'rtacha, soni, min, max) va diagramma (ustunli, doira, chiziqli) — Chart.js
- JSON API: `/api/dataset/<id>/summary`, `/api/dataset/<id>/aggregate`
- Natijani CSV sifatida yuklab olish

## Texnologiyalar
Python 3.10+, Flask, pandas, openpyxl, Jinja2, HTML/CSS, JavaScript (Chart.js), pytest

## Loyiha tuzilmasi
```
flask_data_app/
├── app.py              # Flask ilova, marshrutlar (routes)
├── processing.py       # pandas asosidagi qayta ishlash mantig'i
├── templates/          # Jinja2 shablonlari (base, index, dataset)
├── static/style.css    # dizayn
├── sample_data/        # namunaviy ma'lumot (talabalar.csv)
├── uploads/            # yuklangan fayllar saqlanadi
├── test_app.py         # avtomatik testlar
└── requirements.txt
```

## Ishga tushirish
```bash
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Linux / macOS
pip install -r requirements.txt
python app.py
```
Brauzerda oching: http://127.0.0.1:5000

## Testlar
```bash
pip install pytest
pytest
```

## Marshrutlar
| Marshrut | Metod | Vazifasi |
|---|---|---|
| `/` | GET | Bosh sahifa, yuklangan to'plamlar |
| `/upload` | POST | Fayl yuklash |
| `/dataset/<id>` | GET | Statistika, jadval, diagramma |
| `/dataset/<id>/process` | POST | Ma'lumotni tozalash |
| `/dataset/<id>/download` | GET | CSV yuklab olish |
| `/dataset/<id>/delete` | POST | O'chirish |
| `/api/dataset/<id>/summary` | GET | Statistika (JSON) |
| `/api/dataset/<id>/aggregate` | GET | Guruhlash natijasi (JSON) |

## Xulosa
Loyiha Flask yordamida ma'lumotlarni yuklash, qayta ishlash va vizuallashtirishning to'liq siklini amalga oshiradi.
Kelgusida ma'lumotlar bazasi (SQLite), foydalanuvchi autentifikatsiyasi va ko'proq tahlil usullarini qo'shish mumkin.

## GitHub'ga yuklash
```bash
git init
git add .
git commit -m "Flask ma'lumotlarni qayta ishlash ilovasi"
git branch -M main
git remote add origin https://github.com/<login>/<repo-nomi>.git
git push -u origin main
```

## Vercel'ga joylash
1. vercel.com → **Add New → Project** → GitHub repozitoriyni tanlang
2. Framework: **Flask** (avtomatik aniqlanadi) → **Deploy**
3. Eslatma: Vercel'da yuklangan fayllar vaqtinchalik (`/tmp`) saqlanadi va vaqt o'tib o'chib ketishi mumkin.
   Doimiy saqlash kerak bo'lsa Render.com yoki PythonAnywhere ishlating
   (Render: Start command — `gunicorn app:app`).
