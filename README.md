# SARCO core (Phase A)
Run the checks (no installs needed):
    python3 tools/check_i18n.py
    python3 -m unittest discover -s tests -v
Regenerate the question bank: python3 tools/build_questions.py
Layout: sarco/ (rules), locales/ (uz/ru/en), data/questions.json, tools/, tests/, out/ (sample cards).

## Bot: in-chat cards + reminders
- `/tabrik` (or the menu button "Tabrik yaratish") builds a greeting card entirely inside the bot chat: sarco/cardflow.py (steps), sarco/wishes.py (texts), sarco/cards/render.py (12 designs, 3 text styles).
- Reminders (sarco/remind.py, Bot.reminder_tick): up to 3 a day at `REMIND_HOURS` (Tashkent time), `/eslatma` toggles them, admins can preview with `/remtest`.
- Run only ONE bot instance per token (long polling, 409 otherwise).

## Majburiy obuna + admin panel
- **Majburiy obuna** (sarco/gate.py): avval til tanlanadi, keyin foydalanuvchi `REQUIRED_CHANNEL` (standart `@yangiyil_tabrigi2027`) kanaliga a'zo bo'lmaguncha bot hech narsa qilmaydi — faqat «Kanalga o'tish» / «✅ Obuna bo'ldim» tugmalari chiqadi. `/start tree_...` havolasi (do'st taklifi) obunadan keyin ham saqlanadi. **Bot kanalda ADMIN bo'lishi shart.** Admin bo'lmasa bot to'xtamaydi (hamma o'tadi) va adminlarga ogohlantirish yuboradi. `REQUIRED_CHANNEL=` bo'sh bo'lsa — o'chadi.
- **Admin panel** (sarco/admin.py): `ADMIN_TELEGRAM_IDS` dagi odamlar `/admin` yozadi → 📊 Statistika, 📣 Hammaga xabar yuborish. Xabar yozasiz (matn/rasm/video) → ko'rib chiqasiz → «✅ Yuborish» → hamma foydalanuvchiga boradi (⏹ to'xtatish mumkin). Botni bloklaganlar avtomatik belgilanadi.

## Kanal avtoposti (AI Media Manager) — sarco/channel/
Kuniga 3–4 ta post (standart 09:00 / 13:00 / 18:00 / 21:00, Toshkent vaqti): **sanoq** («Yangi yilga N kun qoldi!» — kanalning o'z rasmi, raqam har kuni yangilanadi), **tabrik**, **fakt/ibora/maslahat**, **viktorina** (quiz so'rovnoma), **GIF**, **video** (ffmpeg). Har post alohida dizaynda (12 shablon × 3 shrift × 2 format), logotip va kanal nomi bilan.
Zanjir: reja (3 kun oldindan) → matn (bepul matn banki, `channel/texts.py`) → rasm/GIF/video (Pillow, FFmpeg) → **avtomatik tekshiruv** (imlo, sana, takror, rasm sifati, mavzu) → adminga tasdiqlashga yuboriladi → kanalga joylanadi → statistika va strategiya.
Admin buyruqlari: `/preview` navbatdagi post · `/plan` reja · `/stats` statistika · `/pause` `/resume` · `/auto on|off`. Postdagi tugmalar: ✅ Tasdiqlash · 🚀 Hozir joylash · 🔄 Qayta yaratish · ❌ Bekor.
Kanal postlarida «🎄 Yoqdi» tugmasi bor — bosilishlar va viktorina ovozlari bo'yicha qaysi tur yaxshi ishlagani o'lchanadi va keyingi rejada shu turlar ko'proq chiqadi (kamida 3 ta post to'planganda). Telegram bot API ko'rishlar sonini bermaydi.
Imlo tekshiruvi qoidalarga asoslangan (apostrof, tinish belgilari, ma'lum xatolar ro'yxati, takror so'zlar) — to'liq o'zbek lug'ati emas; tayyor matn banki qo'lda yozilgan va testlarda tekshiriladi. Sozlamalar: `.env.example`.
