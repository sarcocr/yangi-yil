"""«Yangi yil qutisi» — bot xabarlari (uz/ru/en)."""
from html import escape

BX = {
 "uz": {"cap": "💌 <b>{n}</b>ning Yangi yil qutisi\n\n📬 Ichida {c} ta maktub. 1-yanvar 00:00 da ochiladi 🔓 Ungacha u faqat ishoralarni ko‘radi 👀\n\nUnga ham bitta maktub tashla 👇",
        "cap0": "💌 <b>{n}</b>ning Yangi yil qutisi\n\n📬 Quti hali bo‘sh. 1-yanvar 00:00 da ochiladi 🔓 Ungacha u faqat ishoralarni ko‘radi 👀\n\nBirinchi maktubni sen tashla 👇",
        "write": "💌 {n}ga maktub yozish", "mine": "📬 Menga ham quti", "share": "📤 Do‘stga ulashish",
        "title": "Yangi yil qutisi", "desc": "Do‘stlaring senga maktub yozadi",
        "w_intro": "💌 {n} sizdan Yangi yil maktubini kutyapti!\nIliq so‘z yozing — u 1-yanvar 00:00 da (Toshkent vaqti) o‘qiydi. Ungacha faqat ishorani ko‘radi 👀", "w_btn": "✍️ Maktub yozish",
        "w_self": "Bu sizning o‘z qutingiz. Havolani do‘stlaringizga yuboring — ular maktub yozadi 📬", "w_open": "Quti allaqachon ochilgan 🔓",
        "m_intro": "📬 Sizning Yangi yil qutingiz tayyor!\nHavolani do‘stlaringizga yuboring — ular sizga maktub yozadi. Maktublar 1-yanvar 00:00 da ochiladi.", "m_btn": "📬 Qutimni ochish",
        "new": "💌 Qutingizga yangi maktub tushdi! Hozir ichida {n} ta maktub. 1-yanvar 00:00 da ochiladi 🔓", "new_btn": "📬 Qutimni ko‘rish",
        "opened": "🎉 Qutingiz ochildi! Ichida {n} ta maktub sizni kutyapti 💌", "opened_btn": "📬 Maktublarni o‘qish",
        "sent_chat": "Kartochka chatingizga yuborildi ✅ Uni do‘stlaringizga uzating."},
 "ru": {"cap": "💌 Новогодний ящик: <b>{n}</b>\n\n📬 Внутри писем: {c}. Откроется 1 января в 00:00 🔓 А пока видны только намёки 👀\n\nБрось и ты письмо 👇",
        "cap0": "💌 Новогодний ящик: <b>{n}</b>\n\n📬 Пока пусто. Откроется 1 января в 00:00 🔓 А пока видны только намёки 👀\n\nБудь первым 👇",
        "write": "💌 Написать: {n}", "mine": "📬 И мне ящик", "share": "📤 Поделиться с другом",
        "title": "Новогодний ящик", "desc": "Друзья напишут тебе письма",
        "w_intro": "💌 {n} ждёт от вас новогоднего письма!\nНапишите тёплые слова — он(а) прочтёт их 1 января в 00:00 (по Ташкенту). А пока увидит лишь намёк 👀", "w_btn": "✍️ Написать письмо",
        "w_self": "Это ваш собственный ящик. Отправьте ссылку друзьям — они напишут вам 📬", "w_open": "Ящик уже открыт 🔓",
        "m_intro": "📬 Ваш новогодний ящик готов!\nОтправьте ссылку друзьям — они напишут вам письма. Откроется 1 января в 00:00.", "m_btn": "📬 Открыть мой ящик",
        "new": "💌 В ваш ящик упало новое письмо! Теперь внутри: {n}. Откроется 1 января в 00:00 🔓", "new_btn": "📬 Посмотреть ящик",
        "opened": "🎉 Ваш ящик открылся! Писем внутри: {n} 💌", "opened_btn": "📬 Читать письма",
        "sent_chat": "Открытка отправлена в ваш чат ✅ Перешлите её друзьям."},
 "en": {"cap": "💌 <b>{n}</b>’s New Year box\n\n📬 {c} letter(s) inside. Opens on 1 January at 00:00 🔓 Until then they only see hints 👀\n\nDrop them a letter too 👇",
        "cap0": "💌 <b>{n}</b>’s New Year box\n\n📬 Nothing inside yet. Opens on 1 January at 00:00 🔓 Until then they only see hints 👀\n\nBe the first 👇",
        "write": "💌 Write to {n}", "mine": "📬 I want a box too", "share": "📤 Share with a friend",
        "title": "New Year box", "desc": "Your friends will write you letters",
        "w_intro": "💌 {n} is waiting for your New Year letter!\nWrite something warm — they’ll read it on 1 January at 00:00 (Tashkent time). Until then they only see a hint 👀", "w_btn": "✍️ Write a letter",
        "w_self": "This is your own box. Send the link to friends — they’ll write to you 📬", "w_open": "The box is already open 🔓",
        "m_intro": "📬 Your New Year box is ready!\nSend the link to friends — they’ll write you letters. It opens on 1 January at 00:00.", "m_btn": "📬 Open my box",
        "new": "💌 A new letter dropped into your box! {n} inside now. Opens on 1 January at 00:00 🔓", "new_btn": "📬 See my box",
        "opened": "🎉 Your box is open! {n} letter(s) are waiting 💌", "opened_btn": "📬 Read the letters",
        "sent_chat": "The card is in your chat ✅ Forward it to your friends."},
}
def bx(lang): return BX.get(lang) or BX["uz"]

def caption(lang, name, count):
    t = bx(lang); n = escape(name or "")
    return (t["cap"] if count else t["cap0"]).format(n=n, c=count)

def share_markup(lang, name, bot_username, code, share_url=""):
    """Rasm ostidagi tugmalar: «{Ism}ga maktub yozish» va «Menga ham quti» (ikkalasi ham botga olib boradi)."""
    t = bx(lang); n = (name or "")[:24]
    rows = [[{"text": t["write"].format(n=n), "url": f"https://t.me/{bot_username}?start={code}"}], [{"text": t["mine"], "url": f"https://t.me/{bot_username}?start=mybox"}]]
    if share_url: rows.append([{"text": t["share"], "url": share_url}])
    return {"inline_keyboard": rows}
