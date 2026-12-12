"""Chop etiladigan QR poster (sinf, ofis devori uchun)."""
import io, random
from PIL import ImageDraw
from . import boxart
from .qr import matrix

TXT = {"uz": ("YANGI YIL QUTISI", "Telefon kamerasi bilan skaner qiling", "va maktub yozing 💌", "1-yanvar 00:00 da ochiladi"),
       "ru": ("НОВОГОДНИЙ ЯЩИК", "Наведите камеру телефона", "и напишите письмо", "Откроется 1 января в 00:00"),
       "en": ("NEW YEAR BOX", "Scan with your phone camera", "and write a letter", "Opens on 1 January at 00:00")}

def poster(title, link, lang="uz", brand=""):
    W, H = 1240, 1754; t = TXT.get(lang) or TXT["uz"]
    im = boxart._violet_bg(W, H, [(60, 500, 1180, 1500, (255, 143, 208, 70))]); boxart._snow(im, random.Random(7), 140)
    d = ImageDraw.Draw(im)
    def line(y, text, size, color):
        text = text.replace("💌", "").strip()
        while size > 24 and d.textlength(text, font=boxart.font(size)) > W - 120: size -= 4
        d.text((W / 2, y), text, font=boxart.font(size), fill=color, anchor="mm")
    line(190, t[0], 84, (255, 217, 138)); line(320, boxart.clean_name(title, "", 40), 72, (255, 255, 255))
    g = matrix(link); n = len(g); cell = 800 // (n + 8); side = cell * (n + 8); x0, y0 = (W - side) // 2, 430
    d.rounded_rectangle((x0, y0, x0 + side, y0 + side), radius=40, fill=(255, 255, 255))
    for y, row in enumerate(g):
        for x, on in enumerate(row):
            if on: d.rectangle((x0 + (x + 4) * cell, y0 + (y + 4) * cell, x0 + (x + 5) * cell - 1, y0 + (y + 5) * cell - 1), fill=(26, 11, 61))
    line(1350, t[1], 46, (255, 255, 255)); line(1420, t[2], 46, (255, 255, 255)); line(1540, t[3], 40, (201, 182, 255)); line(1650, brand, 40, (255, 143, 208))
    buf = io.BytesIO(); im.save(buf, "PNG"); return buf.getvalue()
