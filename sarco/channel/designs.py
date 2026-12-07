"""Post medialari: rasm (12 dizayn x 3 shrift x 2 format), GIF (Pillow), video (FFmpeg). Hammasi params (JSON) dan qayta yaratiladi: fayl yo'qolsa ham muammo yo'q."""
import io, math, os, random, shutil, subprocess
from PIL import Image, ImageDraw, ImageFilter
from ..cards.render import render_card, TEMPLATE_ORDER, STYLE_ORDER
from .countdown import render_countdown, A

HANDLE = "@Yangiyil_Tabrigi2027"
_logo = None

def has_ffmpeg(): return shutil.which("ffmpeg") is not None

def logo(size):
    global _logo
    if _logo is None: _logo = Image.open(os.path.join(A, "logo.png")).convert("RGBA")
    im = _logo.resize((size, size), Image.LANCZOS); m = Image.new("L", (size, size), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, size - 1, size - 1), radius=size // 6, fill=255)
    im.putalpha(m); return im

def pick_design(rnd, recent):
    """Yaqinda ishlatilmagan dizayn: (shablon, shrift, format). recent = oxirgi dizaynlar ro'yxati («shablon/shrift/format»)."""
    used_t = [r.split("/")[0] for r in recent[:8]]
    pool = [t for t in TEMPLATE_ORDER if t not in used_t] or TEMPLATE_ORDER
    return rnd.choice(pool), rnd.choice(STYLE_ORDER), rnd.choice(["square", "portrait"])

def card_image(p) -> Image.Image:
    """p: dict(template, style, fmt, head, title, body, seed). Kanal belgisi va logotip bilan."""
    img = render_card(p["template"], p["fmt"], p["title"], "Bayram kayfiyati", p["body"], 2027, seed=p.get("seed", 7), style=p["style"], headline=p["head"], footer=HANDLE, strict=True).convert("RGBA")
    W, H = img.size; s = int(W * .105); pad = int(W * .08); img.alpha_composite(logo(s), (pad + 26, H - pad - s - 18))
    return img.convert("RGB")

def _snow(n, seed, size):
    r = random.Random(seed); return [dict(x=r.random() * size, y=r.random() * size, k=r.choice((1, 1, 2)), rad=r.choice((2, 2, 3, 4)), ph=r.random() * math.tau, sw=r.choice((1, 1, 2)), a=r.randrange(130, 235)) for _ in range(n)]

def _snow_layer(flakes, t, size):
    """t in [0,1): har bir parcha butun aylanish qiladi => GIF/video uzluksiz takrorlanadi."""
    L = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    for f in flakes:
        y = (f["y"] + f["k"] * t * size) % size; x = (f["x"] + 14 * math.sin(f["ph"] + math.tau * f["sw"] * t)) % size; r = f["rad"] * size / 540
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, f["a"]))
    return L

def render_gif(p, path, size=540, frames=24, ms=70):
    base = card_image({**p, "fmt": "square"}).resize((size, size), Image.LANCZOS).convert("RGBA"); flakes = _snow(70, p.get("seed", 7), size); out = []
    pal = base.convert("RGB").quantize(colors=200, method=Image.MEDIANCUT)
    for i in range(frames):
        fr = base.copy(); fr.alpha_composite(_snow_layer(flakes, i / frames, size)); out.append(fr.convert("RGB").quantize(palette=pal, dither=Image.Dither.NONE))
    out[0].save(path, save_all=True, append_images=out[1:], duration=ms, loop=0, disposal=2)
    return path

def render_video(p, path, size=720, secs=7, fps=24):
    if not has_ffmpeg(): raise RuntimeError("ffmpeg topilmadi")
    big = card_image({**p, "fmt": "square"}); n = secs * fps; flakes = _snow(90, p.get("seed", 7), size)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(fps), "-vcodec", "mjpeg", "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "25", "-preset", "veryfast", "-movflags", "+faststart", "-an", path]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for i in range(n):
            z = 1.0 + .07 * i / n; c = int(big.width / z); o = (big.width - c) // 2
            fr = big.crop((o, o, o + c, o + c)).resize((size, size), Image.LANCZOS).convert("RGBA"); fr.alpha_composite(_snow_layer(flakes, i / n, size)); fr = fr.convert("RGB")
            fade = min(1, i / 12, (n - 1 - i) / 12)
            if fade < 1: fr = Image.blend(Image.new("RGB", fr.size, (0, 0, 0)), fr, max(0, fade))
            b = io.BytesIO(); fr.save(b, "JPEG", quality=92); pr.stdin.write(b.getvalue())
        pr.stdin.close(); err = pr.stderr.read().decode()[-300:]
        if pr.wait() != 0: raise RuntimeError("ffmpeg: " + err)
    finally:
        if pr.poll() is None: pr.kill()
    return path

def render_media(kind, p, out_base):
    """Qaytaradi (path, media_type) — media_type: photo | animation | video | None (so'rovnoma)."""
    if kind == "quiz": return None, None
    if kind == "countdown": path = out_base + ".jpg"; render_countdown(p["days"], seed=p.get("seed", 1)).save(path, "JPEG", quality=93); return path, "photo"
    if kind == "gif": return render_gif(p, out_base + ".gif"), "animation"
    if kind == "video": return render_video(p, out_base + ".mp4"), "video"
    path = out_base + ".jpg"; card_image(p).save(path, "JPEG", quality=92); return path, "photo"
