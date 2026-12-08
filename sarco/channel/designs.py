"""Post medialari: rasm (12 dizayn x 3 shrift x 2 format), GIF (Pillow), video (FFmpeg). Hammasi params (JSON) dan qayta yaratiladi: fayl yo'qolsa ham muammo yo'q."""
import io, math, os, random, shutil, subprocess
from PIL import Image, ImageDraw, ImageFilter
from . import premium as P
from .countdown import render_countdown, A

HANDLE = P.HANDLE
_logo = None

def has_ffmpeg(): return shutil.which("ffmpeg") is not None

def logo(size):
    global _logo
    if _logo is None: _logo = Image.open(os.path.join(A, "logo.png")).convert("RGBA")
    im = _logo.resize((size, size), Image.LANCZOS); m = Image.new("L", (size, size), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, size - 1, size - 1), radius=size // 6, fill=255)
    im.putalpha(m); return im

def pick_design(rnd, recent):
    """Yaqinda ishlatilmagan dizayn: (mavzu-rang, bezak, format). recent = oxirgi dizaynlar («mavzu/bezak/format»)."""
    used_t = [r.split("/")[0] for r in recent[:4]]; used_d = [r.split("/")[1] for r in recent[:2] if r.count("/") >= 2]
    themes = [t for t in P.THEME_ORDER if t not in used_t] or P.THEME_ORDER; decors = [d for d in P.DECORS if d not in used_d] or P.DECORS
    return rnd.choice(themes), rnd.choice(decors), rnd.choice(["portrait", "portrait", "portrait", "square"])

def card_image(p) -> Image.Image:
    """p: dict(kind, template, style, fmt, head, title, hook, body, seed) -> premium kartochka (RGB)."""
    return P.render_still(p)

def _ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

def render_gif(p, path, width=480, frames=28, ms=80):
    """Uzluksiz takrorlanadigan GIF: chiroqlar yilt-yilt, qor, yaltirash va matn ustidan o'tuvchi nur."""
    post = P.Post({**p, "fmt": p.get("fmt") if p.get("fmt") in P.SIZES else "portrait"}); out = []
    imgs = [post.frame(i / frames, width, shine=_ease((i - 4) / (frames - 10)) if 4 <= i <= frames - 6 else None) for i in range(frames)]
    strip = Image.new("RGB", (width, imgs[0].height * 3)); [strip.paste(imgs[k], (0, imgs[0].height * j)) for j, k in enumerate((0, frames // 3, 2 * frames // 3))]
    pal = strip.quantize(colors=250, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    for im in imgs: out.append(im.quantize(palette=pal, dither=Image.Dither.FLOYDSTEINBERG))
    out[0].save(path, save_all=True, append_images=out[1:], duration=ms, loop=0, disposal=1, optimize=False)
    return path

def render_video(p, path, width=720, secs=8, fps=24):
    """Kirish animatsiyasi (panel -> matn), sekin yaqinlashuvchi fon, yilt-yilt chiroqlar, qor, nur o'tishi, oxirida so'nish."""
    if not has_ffmpeg(): raise RuntimeError("ffmpeg topilmadi")
    post = P.Post({**p, "fmt": p.get("fmt") if p.get("fmt") in P.SIZES else "portrait"}); n = secs * fps; oh = int(post.H * width / post.W) // 2 * 2
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(fps), "-vcodec", "mjpeg", "-i", "-", "-vf", f"scale={width}:{oh}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "22", "-preset", "veryfast", "-movflags", "+faststart", "-an", path]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for i in range(n):
            t = i / fps; ph = (i / n) % 1.0
            fr = post.frame(ph, width, zoom=1.0 + .06 * i / n, panel_a=_ease((t - .15) / .8), text_a=_ease((t - .8) / .9), rise=int(26 * (1 - _ease((t - .8) / 1.1))),
                            shine=_ease((t - 3.2) / 2.2) if 3.2 <= t <= 5.4 else None, fade=min(1.0, (secs - t) / .6, .35 + t / .6))
            b = io.BytesIO(); fr.save(b, "JPEG", quality=93); pr.stdin.write(b.getvalue())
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
