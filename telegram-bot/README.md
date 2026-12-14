# Telegram → Orbit CRM lid bot

Convers bot Telegram guruhga tashlagan Instagram lidlarini ("🔔 Yangi lid · #lid") o'qiydi va Orbit CRM'ga yuboradi:
har bir lid — kontakt, Instagram lidi, ochiq bitim va izoh (savol, reklama, teglar). Bir xabar ikki marta yaratilmaydi;
mijoz qayta yozsa, CRM uni ochiq bitimiga izoh qilib qo'shadi.

Telegram botlari boshqa botlarning xabarlarini ko'rmaydi, shuning uchun guruhga a'zo **oddiy Telegram akkaunt**
(userbot, Telethon) ishlatiladi.

## O'rnatish (macOS)

```bash
cd telegram-bot
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env   # keyin .env ni to'ldiring
```

1. https://my.telegram.org → API development tools → `TG_API_ID`, `TG_API_HASH`.
2. `.venv/bin/python main.py --chats` → birinchi marta telefon raqam va kodni so'raydi, keyin guruhlar ID sini
   chiqaradi. Kerakli ID ni `SOURCE_CHAT` ga yozing.
3. Orbit → **Sozlamalar → Instagram → Telegram bot (Convers)**: "Bot manzili" ni `CRM_API_URL` ga, "Bot tokeni" ni
   `CRM_API_TOKEN` ga yozing. Lidlar shu kartadagi bosqich va mas'ulga tushadi.
4. Avval `DRY_RUN=true` bilan tekshiring (payload logga chiqadi), keyin `DRY_RUN=false`.

## Ishga tushirish

```bash
.venv/bin/python main.py                            # tinglash
.venv/bin/python main.py --from "14.12.2026 09:00"  # shu vaqtdan beri kelgan lidlarni CRM'ga tushirish
.venv/bin/python main.py --backfill 50              # oxirgi 50 ta xabar
```

Birinchi ishga tushirishda bot guruhdagi **avvaldan bor barcha lidlarni** CRM'ga qo'shadi, keyin faqat yangilarini oladi
(o'chiq turgan paytda kelganlari ham qo'shiladi). Qaysi xabargacha o'qilgani `leads.db` da saqlanadi; test (`DRY_RUN=true`)
va haqiqiy rejim alohida hisoblanadi, shuning uchun test qilingan lidlar ham haqiqiy rejimda qo'shiladi.

`.env`, `*.session`, `leads.db`, `bot.log` git'ga tushmaydi. Testlar: `make bot-test` (loyiha ildizidan).
