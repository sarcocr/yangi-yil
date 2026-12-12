"""Kichik QR kodlovchi (stdlib): bayt rejimi, xatoni tuzatish darajasi M, 1–6-versiyalar (106 baytgacha). matrix(text) -> [[bool]]."""
_V = {1: (10, 1, 16), 2: (16, 1, 28), 3: (26, 1, 44), 4: (18, 2, 64), 5: (24, 2, 86), 6: (16, 4, 108)}   # EC bayt/blok, bloklar, ma'lumot baytlari

def _mul(a, b):
    r = 0
    for i in range(7, -1, -1):
        r = (r << 1) ^ ((r >> 7) * 0x11D)
        r ^= ((b >> i) & 1) * a
    return r

def _ecc(data, n):
    gen, root = [1], 1
    for _ in range(n):
        gen = [a ^ _mul(b, root) for a, b in zip(gen + [0], [0] + gen)]; root = _mul(root, 2)
    rem = [0] * n
    for byte in data:
        f = byte ^ rem.pop(0); rem.append(0)
        rem = [r ^ _mul(g, f) for r, g in zip(rem, gen[1:])]
    return rem

def _codewords(raw, ver):
    ec, blocks, total = _V[ver]
    bits = "0100" + format(len(raw), "08b") + "".join(format(b, "08b") for b in raw)
    bits += "0" * min(4, total * 8 - len(bits)); bits += "0" * (-len(bits) % 8)
    data = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
    data += [(0xEC, 0x11)[i % 2] for i in range(total - len(data))]
    size = total // blocks; chunks = [data[i * size:(i + 1) * size] for i in range(blocks)]; eccs = [_ecc(c, ec) for c in chunks]
    return [c[i] for i in range(size) for c in chunks] + [e[i] for i in range(ec) for e in eccs]

def matrix(text):
    raw = text.encode()
    ver = next((v for v, (_, _, t) in _V.items() if len(raw) <= t - 2), None)
    if ver is None: raise ValueError("too_long")
    n = 17 + 4 * ver; m = [[None] * n for _ in range(n)]
    def put(x, y, v):
        if 0 <= x < n and 0 <= y < n: m[y][x] = bool(v)
    for cx, cy in ((3, 3), (n - 4, 3), (3, n - 4)):
        for dy in range(-4, 5):
            for dx in range(-4, 5): put(cx + dx, cy + dy, max(abs(dx), abs(dy)) not in (2, 4))
    for i in range(8, n - 8): put(i, 6, i % 2 == 0); put(6, i, i % 2 == 0)
    if ver > 1:
        c = n - 7
        for dy in range(-2, 3):
            for dx in range(-2, 3): put(c + dx, c + dy, max(abs(dx), abs(dy)) != 1)
    f1 = [(8, i) for i in range(6)] + [(8, 7), (8, 8), (7, 8)] + [(14 - i, 8) for i in range(9, 15)]
    f2 = [(n - 1 - i, 8) for i in range(8)] + [(8, n - 15 + i) for i in range(8, 15)]
    for x, y in f1 + f2: put(x, y, 0)
    put(8, n - 8, 1)
    bits = "".join(format(b, "08b") for b in _codewords(raw, ver)); free = []
    x, up = n - 1, True
    while x > 0:
        if x == 6: x -= 1
        for y in (range(n - 1, -1, -1) if up else range(n)):
            for xx in (x, x - 1):
                if m[y][xx] is None: free.append((xx, y))
        x -= 2; up = not up
    masks = (lambda x, y: (x + y) % 2 == 0, lambda x, y: y % 2 == 0, lambda x, y: x % 3 == 0, lambda x, y: (x + y) % 3 == 0,
             lambda x, y: (x // 3 + y // 2) % 2 == 0, lambda x, y: x * y % 2 + x * y % 3 == 0, lambda x, y: (x * y % 2 + x * y % 3) % 2 == 0, lambda x, y: ((x + y) % 2 + x * y % 3) % 2 == 0)
    def build(k):
        g = [row[:] for row in m]
        for i, (x, y) in enumerate(free): g[y][x] = (i < len(bits) and bits[i] == "1") != masks[k](x, y)
        fmt = k; rem = fmt                                              # M darajasi = 00
        for _ in range(10): rem = (rem << 1) ^ ((rem >> 9) * 0x537)
        v = ((fmt << 10) | rem) ^ 0x5412
        for seq in (f1, f2):
            for i, (x, y) in enumerate(seq): g[y][x] = bool((v >> i) & 1)
        return g
    def penalty(g):
        score = 0
        for line in [*g, *map(list, zip(*g))]:
            s = "".join("1" if v else "0" for v in line)
            run = 1
            for a, b in zip(s, s[1:] + " "):
                if a == b: run += 1
                else:
                    if run >= 5: score += run - 2
                    run = 1
            score += 40 * (s.count("10111010000") + s.count("00001011101"))
        return score
    return min((build(k) for k in range(8)), key=penalty)
