import unittest
from datetime import datetime

from parser import parse_lead

MSG1 = """🔔 Yangi lid · #lid

👤 @jalolov_sodiq_sh · Sodiq jalolov · Instagram
📞 +998772598057
💬 Oziq ovqat paketlari narxini so'radi, 2, 3, 5 va 10 kg o'lchamlarda, oq rangda kerakligini aytdi.
🕐 13.12.2026 20:21

ПАКЕТЫ | УПАКОВКА | ПЛЕНКА"""

MSG2 = """🔔 Yangi lid · #lid

👤 @dunya__atelier · Asal_poyonova · Instagram
📞 +998971062345
📣 Reklama: inomarka hayda
💬 Reyter paketlari haqida so'radi, 40x50 sm o'lchamdagi, 1
rangli bosmali, 100 kg miqdorda kerakligini aytdi.
🕐 13.12.2026 20:43

ПАКЕТЫ | УПАКОВКА | ПЛЕНКА"""


class ParserTest(unittest.TestCase):
    def test_basic(self):
        lead = parse_lead(MSG1)
        self.assertEqual(lead.username, "jalolov_sodiq_sh")
        self.assertEqual(lead.name, "Sodiq jalolov")
        self.assertEqual(lead.source, "Instagram")
        self.assertEqual(lead.phone, "+998772598057")
        self.assertIsNone(lead.ad)
        self.assertTrue(lead.comment.startswith("Oziq ovqat"))
        self.assertEqual(lead.lead_time, datetime(2026, 12, 13, 20, 21))
        self.assertEqual(lead.tags, ["ПАКЕТЫ", "УПАКОВКА", "ПЛЕНКА"])

    def test_ad_and_multiline_comment(self):
        lead = parse_lead(MSG2)
        self.assertEqual(lead.ad, "inomarka hayda")
        self.assertIn("rangli bosmali", lead.comment)
        self.assertEqual(lead.name, "Asal_poyonova")

    def test_non_lead(self):
        self.assertIsNone(parse_lead("Salom, bugun yig'ilish bor"))
        self.assertIsNone(parse_lead(""))

    def test_waiting_and_complaint_and_report_ignored(self):
        waiting = """⏰ Mijoz bog'lanishingizni kutmoqda

👤 @sa_mandar9930 · Одилбек Мавланов · Instagram
📞 +998976603900
💬 Заказ бўйича телефон бўлмади ☎️?

Mijozga va'da qilingan qo'ng'iroq yoki xabar hali yetmagan.

ПАКЕТЫ | УПАКОВКА | ПЛЕНКА"""
        complaint = """🙋 Operator kerak · #shikoyat

👤 @sherzod.boltayev_ · Sherzod Boltayev · Instagram
🏷️ Norozilik
💬 Kg ga qarab dedinggizku narhini bilmoqchiman.

ПАКЕТЫ | УПАКОВКА | ПЛЕНКА"""
        report = """Kunlik hisobot · ПАКЕТЫ | УПАКОВКА | ПЛЕНКА
13-dekabr, yakshanba
Izohlar: 8 ta javob, 0 ta yashirildi, 0 ta shikoyat"""
        for text in (waiting, complaint, report):
            self.assertIsNone(parse_lead(text))


    def test_no_name_and_literal_newline(self):
        text = """🔔 Yangi lid · #lid

👤 @hon_pilas_molud · Instagram
📞 +998916821010
💬 BOPP paket narxini so'radi.\\n100 kg kerakligini aytdi.
🕐 13.12.2026 00:03"""
        lead = parse_lead(text)
        self.assertIsNone(lead.name)
        self.assertEqual(lead.source, "Instagram")
        self.assertEqual(lead.comment, "BOPP paket narxini so'radi.\n100 kg kerakligini aytdi.")


    def test_telegram_instead_of_phone(self):
        text = """🔔 Yangi lid · #lid

👤 @soliha_sofia_zubayr · Happy Mum · Instagram
✈️ @zubayr_shakir
💬 Reyter paketlar narxini so'radi, 30x40 va 40x50 sm
o'lchamlari kerakligini aytdi.
🕐 13.12.2026 00:35

ПАКЕТЫ | УПАКОВКА | ПЛЕНКА"""
        lead = parse_lead(text)
        self.assertIsNone(lead.phone)
        self.assertEqual(lead.telegram, "zubayr_shakir")
        self.assertEqual(lead.name, "Happy Mum")
        self.assertIn("o'lchamlari", lead.comment)


class StorageTest(unittest.TestCase):
    def test_sent_and_failed_messages(self):
        from storage import Storage
        db = Storage(":memory:")
        db.save(1, 10, "+998772598057", "jalolov_sodiq_sh", "sent", crm_id="55")
        db.save(1, 11, "+998900000000", "x", "error", error="boom")
        self.assertTrue(db.is_done(1, 10))
        self.assertFalse(db.is_done(1, 11))  # xato bo'lganlar qayta yuboriladi


class PayloadTest(unittest.TestCase):
    def test_orbit_bot_lead_body(self):
        from crm import build_payload
        body = build_payload(parse_lead(MSG2), chat_id=-100123, message_id=7, raw_text=MSG2)
        self.assertEqual(body["external_id"], "tg:-100123:7")
        self.assertEqual(body["instagram_username"], "dunya__atelier")
        self.assertEqual(body["ad"], "inomarka hayda")
        self.assertEqual(body["tags"], ["ПАКЕТЫ", "УПАКОВКА", "ПЛЕНКА"])
        self.assertTrue(body["time"].startswith("2026-12-13T20:43:00"))


if __name__ == "__main__":
    unittest.main()
