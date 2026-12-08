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

## 📬 Yangi yil qutisi (sarco/boxart.py, boxtext.py, Service.box_*)
- Har bir foydalanuvchida bitta quti (`box_…` kodi). Do'stlar maktub yozadi, egasi **1-yanvar 00:00 (Toshkent)** gacha faqat ishoralarni (bosh harf + vaqt) ko'radi — matn va to'liq ism serverdan umuman chiqmaydi. Bitta odam bir qutiga ko'pi bilan 3 ta, har biri ≤ 500 belgi. O'zimga maktub ham shu qutiga tushadi.
- **«📤 Havolamni yuborish»** → Mini App `savePreparedInlineMessage` + `WebApp.shareMessage` orqali tayyor kartochka (rasm + 2 tugma: «{Ism}ga maktub yozish», «Menga ham quti») odam tanlagan chatga «orqali @bot» bilan ketadi. Eski mijozlarda zaxira: kartochka o'z chatingizga tushadi (ulashish tugmasi bilan).
- **«📷 Storyda ulashish»** → 9:16 rasm («Havola shu yerda» uzuq-uzuq joyi bilan) oynada ochiladi: **Rasmni saqlash** (+ Telegram 7.8+ da «Storyga joylash» — `shareToStory`, havola avtomatik qo'shiladi). Xuddi shu **archa uchun ham** bor (Archa sahifasi va «Do'stlarni taklif qilish» sahifasidagi «📷 Storyda ulashish»).
- Bot: `/start box_…` → «Maktub yozish» (Mini App ichida), `/start mybox`; yangi maktub tushganda egasiga xabar; 1-yanvar 00:00 dan keyin «Qutingiz ochildi» xabari (bir martadan, `notif` yoqilgan bo'lsa).
- Story rasmlari pastida **@bot nomi** chiqadi (`@sarcotabrikchi_bot`), sayt emas. `BRAND_SITE` faqat qo'lda boshqa yozuv kerak bo'lsa. Rasmlar `/card/<token>.png|jpg` orqali 24 soat ochiq turadi (taxmin qilib bo'lmaydigan nom).
- Telegram talablari: `shareMessage`/`downloadFile` — Bot API 8.0+, `shareToStory` — 7.8+ (eski mijozlarda avtomatik zaxira yo'llar ishlaydi). Namuna rasmlar: `out/box_*.{jpg,png}`.

## v15: yangi funksiyalar
- **📸 Instagram story** (quti, archa, 1-yanvar kartochkasi): story oynasidagi «Instagram storyga» tugmasi. Instagram tashqi ilovadan story joylashga ruxsat bermaydi, shuning uchun: 1) telefonning «Ulashish» oynasi (rasm fayli bilan) → Instagram Stories; 2) bo'lmasa rasm saqlanadi (yoki chatga fayl bo'lib keladi), havola nusxalanadi, Instagram story kamerasi ochilishga uriniladi; odam rasmni tanlab «Havola» stikerini qo'yadi.
- **🖼 Rasmli tabrik** (`/rasm` yoki menyudagi tugma; sarco/photocard.py, photoflow.py): «Tabrik kimga?» (ism yoziladi) → selfi → 5 uslub (binafsha, qorli, oltin, pushti, Santa) → 9:16 rasm. Rasm tagida: 📤 Dostga ulashish, 🎨 Uslubni o'zgartirish, 📎 Fayl sifatida yuklash, ⬅️ Oldingi sahifaga qaytish (bosh menyu). Rasmda «Havola shu yerda» tugmasi yo'q, @bot yozuvi pastroqda. Bu haqiqiy AI emas: Pillow bilan rang filtri, ramka, qor va qalpoq. Yuz aniqlanmaydi (kesish rasmning yuqoriroq qismiga yo'naltirilgan).
- **💌 1-yanvardan keyin**: har bir maktub ostida «❤️ Rahmat» (yozuvchiga xabar boradi) va «📷 Mening 2027 maktublarim» story kartochkasi (do'stlar ismi emas, faqat bosh harflari).
- **👥 Guruh qutisi** (sinf, jamoa, oila): quti oynasidan yaratiladi (har kimga ko'pi bilan 5 ta). Havola `?start=grp_…`; har kim ko'pi bilan 3 ta maktub yozadi; 1-yanvar 00:00 da guruh a'zolariga ochiladi, ungacha faqat son va bosh harflar.
- **⏰ 31-dekabr eslatmasi**: «Qutingiz bugun tunda ochiladi» (bir martadan; `notif` yoqilgan, quti ochgan foydalanuvchilarga).

## Tabrikni do'stga ulashish («Siz ham yasang» tugmasi bilan)
- «📤 Dostga ulashish» / «📤 Yuborish» bosilganda do'st chatini tanlanadi va **tabrik rasmi** yuboriladi, rasm tagida tugma bo'ladi: rasmli tabrik uchun «🖼 Siz ham rasmli tabrik yasang», boshqa tabriklar uchun «🎁 Siz ham o'z tabrigingizni yasang». Tugma bosilsa — bot ochiladi.
- Buning uchun **@BotFather → /setinline** ni yoqing (bot nomini tanlang, istalgan placeholder yozing), keyin botni qayta ishga tushiring. Yoqilmagan bo'lsa, ulashish eski usulda (rasm havolasi) ishlaydi, hech narsa buzilmaydi.
- Ulashilgan rasm serverda 24 soat saqlanadi (`/card/<token>.jpg`); undan keyin tugma bo'sh natija qaytaradi.

