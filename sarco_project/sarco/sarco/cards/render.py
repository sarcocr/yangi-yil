"""Greeting card renderer (Pillow). Prototype with 2 original templates.
Font paths are configurable via SARCO_FONT_DIR; DejaVu is used because it covers Latin, Cyrillic and Uzbek Latin."""
import os, random, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FORMATS = {"story": (1080, 1920), "square": (1080, 1080), "portrait": (1080, 1350)}
FONT_DIR = os.environ.get("SARCO_FONT_DIR", "/usr/share/fonts/truetype/dejavu")

def _font(bold_serif: bool, size: int):
    name = "DejaVuSerif-Bold.ttf" if bold_serif else "DejaVuSans.ttf"
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)

def _wrap(draw, text, font, max_w):
    lines, cur = [], ""
    for w in text.split():
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=font) <= max_w: cur = trial
        else: lines.append(cur); cur = w
    return lines + ([cur] if cur else [])

def _gradient(w, h, top, bottom):
    img = Image.new("RGB", (w, h)); px = img.load()
    for y in range(h):
        t = y / (h - 1)
        c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        for x in range(w): px[x, y] = c
    return img

def _star(d, cx, cy, r, fill):
    pts = [(cx + (r if i % 2 == 0 else r * .45) * math.sin(i * math.pi / 5),
            cy - (r if i % 2 == 0 else r * .45) * math.cos(i * math.pi / 5)) for i in range(10)]
    d.polygon(pts, fill=fill)

TEMPLATES = {
  "midnight_gold": dict(top=(8, 18, 48), bottom=(14, 40, 70), ink=(244, 226, 170), sub=(220, 214, 196), snow=True),
  "emerald_ivory": dict(top=(6, 58, 44), bottom=(10, 30, 28), ink=(250, 244, 226), sub=(214, 190, 120), snow=False),
}

def render_card(template: str, fmt: str, recipient: str, sender: str, message: str, year: int, seed: int = 7) -> Image.Image:
    W, H = FORMATS[fmt]; T = TEMPLATES[template]; rnd = random.Random(seed)
    img = _gradient(W, H, T["top"], T["bottom"]).convert("RGBA")
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    for _ in range(int(W * H / 9000)):                       # soft lights / snow
        x, y, r = rnd.randrange(W), rnd.randrange(H), rnd.choice((2, 3, 4, 6))
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, rnd.randrange(60, 170)) if T["snow"] else (240, 210, 130, rnd.randrange(40, 130)))
    img = Image.alpha_composite(img, layer.filter(ImageFilter.GaussianBlur(1.2)))
    d = ImageDraw.Draw(img)
    gold = T["sub"] if template == "emerald_ivory" else T["ink"]
    pad = int(W * .08)
    d.rounded_rectangle((pad, pad, W - pad, H - pad), radius=36, outline=gold, width=4)
    d.rounded_rectangle((pad + 18, pad + 18, W - pad - 18, H - pad - 18), radius=24, outline=gold + (120,) if len(gold) == 3 else gold, width=1)
    _star(d, W // 2, pad + int(W * .13), int(W * .06), gold)
    big = _font(True, int(W * .20)); d.text((W // 2, int(H * .30)), str(year), font=big, fill=T["ink"], anchor="mm")
    nm_font = _font(True, int(W * .075))
    for i, ln in enumerate(_wrap(d, recipient, nm_font, W - 2 * pad - 60)[:2]):
        d.text((W // 2, int(H * .45) + i * int(W * .09)), ln, font=nm_font, fill=gold, anchor="mm")
    body = _font(False, int(W * .042)); y = int(H * .56)
    for ln in _wrap(d, message, body, W - 2 * pad - 80)[:8]:
        d.text((W // 2, y), ln, font=body, fill=T["sub"], anchor="mm"); y += int(W * .06)
    d.text((W // 2, H - pad - int(W * .07)), "— " + sender, font=_font(True, int(W * .045)), fill=T["ink"], anchor="mm")
    return img.convert("RGB")
