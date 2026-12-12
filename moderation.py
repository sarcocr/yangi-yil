"""Maktublardagi haqoratli so'zlar filtri (uz lotin/kirill, ru). Ro'yxatni BAD_WORDS muhit o'zgaruvchisi bilan kengaytiring (vergul bilan).
Faqat so'z BOSHI tekshiriladi, shuning uchun qisqa yoki ko'p ma'noli o'zaklar ataylab kiritilmagan. Bu oddiy filtr: aylanib o'tish mumkin, shikoyat tugmasi ham kerak."""
import os, re

STEMS = ("jalab", "qanjiq", "qanjik", "qotoq", "qutoq", "kotoq", "sikaman", "sikay", "sikdim", "haromi", "dalbayob", "gandon",
         "жалаб", "қанжиқ", "қўтоқ", "далбаёб", "гандон",
         "хуй", "хуе", "хуё", "пизд", "ебат", "ебан", "ёбан", "бляд", "мудак", "пидор", "сука")

def has_bad_words(text):
    stems = STEMS + tuple(w.strip().lower() for w in os.environ.get("BAD_WORDS", "").split(",") if w.strip())
    s = re.sub(r"[\'`‘’ʻʼ\u200b-\u200d]", "", (text or "").lower())
    return any(tok.startswith(stems) for tok in re.findall(r"\w+", s))
