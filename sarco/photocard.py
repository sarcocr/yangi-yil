"""Rasmli tabrik: foydalanuvchining selfisi + 5 ta Yangi yil uslubi -> storyga tayyor 9:16 rasm (Pillow, internet va tashqi AI kerak emas).
Diqqat: bu haqiqiy AI emas. Rasm doira ichiga joylanadi, uslubga qarab rang filtri, qor/yulduzcha, ramka va (santa uslubida) qalpoq chiziladi.
Yuz aniqlash yo'q: kvadrat kesish rasmning yuqoriroq qismiga yo'naltirilgan (odatda yuz shu yerda bo'ladi)."""
import io, math, random
from PIL import Image, ImageDraw, ImageFilter, ImageOps, ImageEnhance, ImageChops
from . import boxart as B

STYLES = ("violet", "snow", "gold", "pink", "santa")
LABELS = {"uz": {"violet": "💜 Binafsha", "snow": "❄️ Qorli", "gold": "✨ Oltin", "pink": "🌸 Pushti", "santa": "🎅 Santa"},
          "ru": {"violet": "💜 Фиолетовый", "snow": "❄️ Снежный", "gold": "✨ Золотой", "pink": "🌸 Розовый", "santa": "🎅 Санта"},
          "en": {"violet": "💜 Violet", "snow": "❄️ Snowy", "gold": "✨ Golden", "pink": "🌸 Pink", "santa": "🎅 Santa"}}
BG = {"violet": ((84, 34, 160), (22, 9, 54), [(60, 700, 1020, 1560, (255, 143, 208, 75)), (-260, -300, 900, 500, (201, 182, 255, 70))]),
      "snow": ((46, 88, 176), (10, 22, 66), [(-200, 500, 1100, 1500, (160, 210, 255, 70)), (300, -200, 1300, 600, (255, 255, 255, 40))]),
      "gold": ((96, 52, 20), (22, 10, 6), [(100, 600, 980, 1500, (255, 200, 110, 80)), (-200, -300, 800, 400, (255, 230, 170, 50))]),
      "pink": ((176, 52, 140), (54, 12, 70), [(0, 650, 1080, 1550, (255, 170, 220, 90)), (300, -300, 1300, 500, (255, 220, 240, 50))]),
      "santa": ((140, 22, 48), (38, 6, 24), [(80, 650, 1000, 1550, (255, 120, 120, 70)), (-200, -300, 800, 400, (255, 200, 160, 45))])}
RING = {"violet": B.GOLD, "snow": (235, 246, 255), "gold": (255, 226, 150), "pink": (255, 255, 255), "santa": (255, 255, 255)}

def _square(photo, size):
    """Kvadrat kesish: kenglikka sig'dirib, balandlikda yuqoriroqni olamiz (yuz odatda rasm tepasiga yaqin)."""
    im = ImageOps.exif_transpose(photo).convert("RGB"); w, h = im.size; s = min(w, h)
    left = (w - s) // 2; top = 0 if h <= s else int(max(0, min(h - s, h * .42 - s / 2)))
    return im.crop((left, top, left + s, top + s)).resize((size, size), Image.LANCZOS)

def _tone(im, style):
    if style == "snow":
        return Image.blend(ImageEnhance.Contrast(im).enhance(1.05), Image.new("RGB", im.size, (120, 170, 255)), .16)
    if style == "gold":
        g = ImageOps.autocontrast(ImageOps.grayscale(im)); return ImageOps.colorize(g, (40, 20, 8), (255, 226, 160), mid=(190, 120, 50))
    if style == "pink":
        return Image.blend(ImageEnhance.Color(im).enhance(1.15), Image.new("RGB", im.size, (255, 140, 200)), .14)
    if style == "santa":
        return Image.blend(ImageEnhance.Contrast(im).enhance(1.05), Image.new("RGB", im.size, (255, 90, 90)), .07)
    return Image.blend(im, Image.new("RGB", im.size, (170, 120, 255)), .08)

def _hat(im, cx, cy, r):
    """Santa qalpog'i: doira tepasiga qizil uchburchak, oq hoshiya va dumaloq pompon (matnga tegmasligi uchun past)."""
    d = ImageDraw.Draw(im, "RGBA"); top = cy - r
    d.polygon([(cx - r * .86, top + r * .30), (cx + r * .42, top - r * .36), (cx + r * .86, top + r * .30)], fill=(214, 34, 56, 255))
    d.polygon([(cx - r * .86, top + r * .30), (cx - r * .1, top - r * .16), (cx + r * .1, top + r * .30)], fill=(240, 70, 86, 120))
    d.rounded_rectangle((cx - r * .92, top + r * .18, cx + r * .92, top + r * .44), radius=int(r * .13), fill=(255, 255, 255, 255))
    d.ellipse((cx + r * .30, top - r * .52, cx + r * .56, top - r * .26), fill=(255, 255, 255, 255))

def render(photo_bytes, style, name, lang="uz", site="", year=2027):
    style = style if style in STYLES else "violet"; T = B.tx(lang); name = B.clean_name(name)
    top, bot, glows = BG[style]; rnd = random.Random(sum(map(ord, style)) * 7)
    im = B._bg_vertical(1080, 1920, top, bot).convert("RGBA"); im = Image.alpha_composite(im, B._blob((1080, 1920), glows)).convert("RGB")
    B._snow(im, rnd, 260 if style == "snow" else 170); B._sparkles(im, rnd, 18, [(120, 150, 960, 560), (120, 640, 960, 1450), (150, 1540, 930, 1690)])
    B._story_top(im, T["photo_pill"], T["photo_title"], name, False, lang, name)
    D = 640; cx, cy = 540, 1010
    src = _tone(_square(Image.open(io.BytesIO(photo_bytes)), D), style)
    mask = Image.new("L", (D * 3, D * 3), 0); ImageDraw.Draw(mask).ellipse((0, 0, D * 3 - 1, D * 3 - 1), fill=255); mask = mask.resize((D, D), Image.LANCZOS)
    ring = RING[style]; R = D // 2
    G = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(G).ellipse((cx - R - 30, cy - R - 30, cx + R + 30, cy + R + 30), fill=(*ring, 120)); G = G.filter(ImageFilter.GaussianBlur(34))
    im.paste(Image.alpha_composite(im.convert("RGBA"), G).convert("RGB")); d = ImageDraw.Draw(im, "RGBA")
    d.ellipse((cx - R - 16, cy - R - 16, cx + R + 16, cy + R + 16), fill=(*ring, 255)); d.ellipse((cx - R - 6, cy - R - 6, cx + R + 6, cy + R + 6), fill=(30, 10, 70, 255))
    im.paste(src, (cx - R, cy - R), mask)
    if style == "santa": _hat(im, cx, cy, R)
    d = ImageDraw.Draw(im, "RGBA")
    for ang in (-40, 28, 150, 215):   # halqa atrofida yulduzchalar
        a = math.radians(ang); B._sparkle(d, cx + (R + 70) * math.cos(a), cy + (R + 70) * math.sin(a), 22, (255, 217, 138, 235))
    yf, _ = B._fit(d, T["photo_year"].format(y=year), lambda z: B.font(z, "ExtraBold"), 700, 150, 80)
    B._glow_text(im, (540, 1385), T["photo_year"].format(y=year), yf, B.WHITE, glow=ring, strength=100, blur=18)
    B._story_bottom(im, T, site, pill=False, site_y=1790)
    buf = io.BytesIO(); im.save(buf, "PNG", optimize=True); return buf.getvalue()
