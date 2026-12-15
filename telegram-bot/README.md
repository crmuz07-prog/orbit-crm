# Telegram → Orbit CRM: Convers lidlari

Convers bot Telegram guruhga tashlagan Instagram lidlarini ("🔔 Yangi lid · #lid") **CRM serverining o'zi** o'qiydi
(`backend/app/services/telegram_leads`): har bir lid — kontakt, Instagram lidi, ochiq bitim va izoh. Terminal kerak emas.

- Server yoqilganda avval o'chiq paytda kelgan lidlarni oladi (qayerdan davom etishni CRM bazasidan biladi), keyin
  yangilarini kuzatadi. Bir xabar ikki marta yaratilmaydi; mijoz qayta yozsa, ochiq bitimiga izoh qo'shiladi.
- Lidlar Sozlamalar → Instagram dagi bosqich va mas'ulga tushadi.
- Telegram botlari boshqa botlarning xabarlarini ko'rmaydi, shuning uchun guruhga a'zo **oddiy akkaunt** sessiyasi
  ishlatiladi (Telethon).

## Render'ga ulash

1. Bu papkada `.env` (`.env.example` dan) va kirilgan sessiya (`crm_userbot.session`) bo'lsin. Sessiya yo'q bo'lsa:
   `.venv/bin/python -c "from telethon.sync import TelegramClient as C; import os; C('crm_userbot', int(os.environ['TG_API_ID']), os.environ['TG_API_HASH']).start()"`
   — telefon raqam va Telegram kodini so'raydi.
2. `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/python make_session.py`
   → `render.env` fayli yoziladi (ekranga hech narsa chiqmaydi).
3. Render → **orbit-crm-api → Environment → Add from .env** — `render.env` ichidagini joylang, saqlang (server qayta
   ishga tushadi). Logda bir daqiqadan keyin `Telegram: listening to ...` chiqadi.
4. Bepul Render server 15 daqiqa so'rovsiz uxlaydi: UptimeRobot (bepul) da `https://orbit-crm-api-bs1i.onrender.com/api/health`
   ni har 5 daqiqada tekshiradigan monitor qo'shing.
5. Shu sessiya bilan bot boshqa joyda (Mac'da) ishlamasin. `render.env` ni Render'ga qo'ygach o'chirib tashlang.
