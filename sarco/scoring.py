"""Server-side scoring and tree placement. Correct answers never leave the server."""
QUESTIONS_PER_TREE = 10

# Proposed SARCO tiers (SARCO design; to be adjusted once real Archa behavior is verified).
TIERS = [(9, "top"), (7, "upper"), (5, "lower"), (0, "gift_box")]

def score(correct: list[int], given: list[int]) -> int:
    if len(given) != len(correct):
        raise ValueError("wrong number of answers")
    return sum(1 for c, g in zip(correct, given) if c == g)

def tier(points: int) -> str:
    for threshold, name in TIERS:
        if points >= threshold:
            return name
    return "gift_box"

def rank(attempts: list[dict]) -> list[dict]:
    """Sort by score desc, then earliest submission. Adds 'place' (1-based)."""
    ordered = sorted(attempts, key=lambda a: (-a["score"], a["submitted_at"]))
    for i, a in enumerate(ordered, 1):
        a = a  # in place
        a["place"] = i
    # the single best friend (place 1, score >= 9) hangs under the star
    return ordered


# ---- toy (ornament) placement on the tree drawing (SVG viewBox 0 0 200 290) -------------------------
# Rule: a friend's name toy hangs at a height set only by score. 12/12 -> top (just under the star),
# 1/12 and 0/12 -> bottom, in between linear. Same score -> same row, spread sideways (never stacked up/down).
Y_TOP, Y_BOTTOM = 56.0, 232.0

def _half_width(y: float) -> float:
    """Half width of the tree silhouette at height y (matches the SVG path in web/index.html)."""
    if y <= 100: return 46 * (y - 28) / 72
    if y <= 164: return 24 + 42 * (y - 100) / 64
    return 38 + 46 * (y - 164) / 76

def toy_y(points: int, total: int = 12) -> float:
    k = min(total, max(1, points))
    return round(Y_BOTTOM - (k - 1) / (total - 1) * (Y_BOTTOM - Y_TOP), 1)

def toy_layout(friends: list[dict], total: int = 12) -> list[dict]:
    """friends: [{name, score}] in arrival order. Returns [{name,label,score,x,y,w,h,more}] with no overlaps.
    When a row is full, the rest are folded into a '+N' toy at the end of that row."""
    H = 12.0; rows: dict[int, list[dict]] = {}
    for f in friends: rows.setdefault(min(total, max(1, f["score"])), []).append(f)
    out = []
    for k, items in rows.items():
        y = toy_y(k, total); span = max(46.0, 2 * _half_width(y) - 6); gap = 3.0
        placed, used = [], 0.0
        for idx, f in enumerate(items):
            name = (f.get("name") or "?").strip() or "?"
            w = min(46.0, 8 + 4.6 * len(name), span)
            chars = max(1, int((w - 8) / 4.6 + 1e-6)); label = name if len(name) <= chars else name[:max(1, chars - 1)] + "…"
            left = len(items) - idx
            if used + w + (gap if placed else 0) > span or (left > 1 and used + w + gap + 22 > span and placed):
                more = len(items) - idx; w2 = 22.0
                if placed and used + gap + w2 > span: placed.pop(); more += 1; used = sum(p["w"] for p in placed) + gap * max(0, len(placed) - 1)
                placed.append({"name": f"+{more}", "label": f"+{more}", "score": k, "w": w2, "more": more}); used += (gap if len(placed) > 1 else 0) + w2
                break
            placed.append({"name": name, "label": label, "score": f["score"], "w": w, "more": 0}); used += (gap if len(placed) > 1 else 0) + w
        total_w = sum(p["w"] for p in placed) + gap * (len(placed) - 1); x = 100 - total_w / 2
        for p in placed:
            p.update(x=round(x + p["w"] / 2, 1), y=y, h=H); x += p["w"] + gap; out.append(p)
    return out
