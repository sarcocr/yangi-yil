"""Yangi funksiyalar matnlari (uz/ru/en): 31-dekabr eslatmasi, rahmat, guruh qutisi, rasmli tabrik."""
EX = {
 "uz": {"eve": "🎁 Qutingiz bugun tunda, 00:00 da ochiladi! Ichida {n} ta maktub kutyapti 💌", "eve0": "🎁 Qutingiz bugun tunda ochiladi, lekin hozircha bo‘sh. Havolani do‘stlaringizga yuboring — ular oxirgi soatlarda ham yoza oladi 📬", "eve_btn": "📬 Qutimni ko‘rish",
        "thanks": "❤️ {n} maktubingiz uchun rahmat aytdi!", "grp_new": "💌 «{g}» guruh qutisiga yangi maktub tushdi! Hozir ichida {n} ta.", "grp_btn": "👥 Guruh qutisi",
        "grp_intro": "👥 «{g}» guruh qutisi!\\nIliq so‘z yozing — maktublar 1-yanvar 00:00 da (Toshkent vaqti) guruhdagilarga ochiladi.", "grp_write": "✍️ Maktub yozish", "grp_open": "Bu guruh qutisi allaqachon ochilgan 🔓",
        "recap_caption": "💌 Mening {y} maktublarim! Sen ham quti och: {link}",
        "ph_ask": "📸 Selfingizni rasm sifatida yuboring (yuzingiz ko‘rinib tursin). Keyin Yangi yil uslubini tanlaysiz.", "ph_pick": "Uslubni tanlang 👇", "ph_wait": "Tayyorlanmoqda… ⏳", "ph_bad": "Bu rasm emas. Selfini rasm sifatida yuboring yoki /rasm ni qayta bosing.", "ph_none": "Avval /rasm ni bosib, selfi yuboring.",
        "ph_done": "Tayyor! 🎄 Storyga qo‘yish uchun rasmni saqlang (Telegram yoki Instagram storysi). Havola: {link}", "ph_doc": "📎 Faylsifatida (sifatli)", "ph_fail": "Rasmni tayyorlab bo‘lmadi. Boshqa rasm yuborib ko‘ring.", "ph_cancel": "Bekor qilish", "ph_cancelled": "Bekor qilindi.", "ph_btn": "🖼 Rasmli tabrik"},
 "ru": {"eve": "🎁 Ваш ящик откроется сегодня ночью, в 00:00! Писем внутри: {n} 💌", "eve0": "🎁 Ваш ящик откроется сегодня ночью, но пока пуст. Отправьте ссылку друзьям — они успеют написать в последние часы 📬", "eve_btn": "📬 Посмотреть ящик",
        "thanks": "❤️ {n} благодарит за ваше письмо!", "grp_new": "💌 В групповой ящик «{g}» упало новое письмо! Теперь внутри: {n}.", "grp_btn": "👥 Групповой ящик",
        "grp_intro": "👥 Групповой ящик «{g}»!\\nНапишите тёплые слова — письма откроются для участников 1 января в 00:00 (по Ташкенту).", "grp_write": "✍️ Написать письмо", "grp_open": "Этот групповой ящик уже открыт 🔓",
        "recap_caption": "💌 Мои письма {y}! Открой и ты ящик: {link}",
        "ph_ask": "📸 Отправьте селфи как фото (лицо должно быть видно). Потом выберете новогодний стиль.", "ph_pick": "Выберите стиль 👇", "ph_wait": "Готовлю… ⏳", "ph_bad": "Это не фото. Отправьте селфи как фото или снова нажмите /rasm.", "ph_none": "Сначала нажмите /rasm и отправьте селфи.",
        "ph_done": "Готово! 🎄 Сохраните картинку и выложите в сторис (Telegram или Instagram). Ссылка: {link}", "ph_doc": "📎 Файлом (качество)", "ph_fail": "Не удалось подготовить картинку. Попробуйте другое фото.", "ph_cancel": "Отмена", "ph_cancelled": "Отменено.", "ph_btn": "🖼 Открытка с фото"},
 "en": {"eve": "🎁 Your box opens tonight at 00:00! {n} letter(s) are waiting inside 💌", "eve0": "🎁 Your box opens tonight, but it’s still empty. Send your link to friends — they can still write in the last hours 📬", "eve_btn": "📬 See my box",
        "thanks": "❤️ {n} said thank you for your letter!", "grp_new": "💌 A new letter dropped into the group box “{g}”! {n} inside now.", "grp_btn": "👥 Group box",
        "grp_intro": "👥 Group box “{g}”!\\nWrite something warm — the letters open for the group on 1 January at 00:00 (Tashkent time).", "grp_write": "✍️ Write a letter", "grp_open": "This group box is already open 🔓",
        "recap_caption": "💌 My {y} letters! Get your own box: {link}",
        "ph_ask": "📸 Send your selfie as a photo (face visible). Then pick a New Year style.", "ph_pick": "Pick a style 👇", "ph_wait": "Preparing… ⏳", "ph_bad": "That isn’t a photo. Send the selfie as a photo or press /rasm again.", "ph_none": "Press /rasm first and send a selfie.",
        "ph_done": "Done! 🎄 Save the image and post it to your story (Telegram or Instagram). Link: {link}", "ph_doc": "📎 As a file (quality)", "ph_fail": "Couldn’t prepare the image. Try another photo.", "ph_cancel": "Cancel", "ph_cancelled": "Cancelled.", "ph_btn": "🖼 Photo card"},
}
for _l in EX.values():
    for _k, _v in list(_l.items()): _l[_k] = _v.replace("\\n", "\n")
def ex(lang): return EX.get(lang) or EX["uz"]
