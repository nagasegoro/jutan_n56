"""絨毯の柄(4 分の 1。左右・前後に折り返して使う)と、房の色の絵を作る。python -X utf8 tools/make_texture.py <出力フォルダ>
単位は m。原点 = 絨毯の中心、(HX, HY) = 角。すべて自作の図形。金は光らない糸の色。"""
import io
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
HX, HY, N, SS = 0.95, 1.25, 1024, 2
S = N * SS
FIELD, BAND, DARK, GOLD, PALE = (72, 47, 150), (50, 31, 110), (36, 22, 84), (196, 154, 70), (222, 188, 112)
gold = Image.new("L", (S, S), 0)          # 刺繍
pale = Image.new("L", (S, S), 0)          # 明るい糸
G, P = ImageDraw.Draw(gold), ImageDraw.Draw(pale)
SX, SY = S / HX, S / HY


def px(p):
    return p[0] * SX, S - p[1] * SY


def poly(points, d=G, fill=255):
    d.polygon([px(p) for p in points], fill=fill)


def disc(x, y, r, d=G, fill=255):
    poly([(x + r * math.cos(a), y + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 40)], d, fill)


def line(points, w, d=G):
    points = np.array(points, float)
    t = np.gradient(points, axis=0)
    n = np.stack([-t[:, 1], t[:, 0]], 1) / (np.linalg.norm(t, axis=1)[:, None] + 1e-9)
    w = np.broadcast_to(w, len(points))[:, None] / 2
    a, b = points + n * w, points - n * w
    for i in range(len(points) - 1):
        poly([a[i], a[i + 1], b[i + 1], b[i]], d)
    for p, r in ((points[0], w[0, 0]), (points[-1], w[-1, 0])):
        disc(*p, r, d)


def leaf(x, y, angle, length, width, curl=0.25, vein=True):
    """付け根 (x, y) から angle(度)へ伸びる、少し曲がった葉。まん中に地の色の筋。"""
    t = np.linspace(0, 1, 24)
    a = math.radians(angle)
    ax, side = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
    mid = np.array([x, y]) + np.outer(t * length, ax) + np.outer(curl * length * t ** 2, side)
    half = width / 2 * np.sin(np.pi * t ** 0.75)
    poly(np.concatenate([mid + np.outer(half, side), (mid - np.outer(half, side))[::-1]]))
    if vein:
        for i in range(3, 19):
            G.line([px(mid[i]), px(mid[i + 1])], fill=0, width=max(2, int(width * SX * 0.09)))


def flower(x, y, r, petals=8, turn=0.0):
    for k in range(petals):
        leaf(x + r * 0.22 * math.cos(2 * math.pi * k / petals + turn), y + r * 0.22 * math.sin(2 * math.pi * k / petals + turn), math.degrees(2 * math.pi * k / petals + turn), r * 0.80, r * 0.50, 0.0)
    disc(x, y, r * 0.30, G, 0)
    disc(x, y, r * 0.24, P)


def spiral(x, y, r, start, turns, w, sign=1):
    """外から内へ巻く蔓。先に小さな玉。"""
    t = np.linspace(0, 1, 70)
    a = math.radians(start) + sign * 2 * math.pi * turns * t
    rad = r * (1 - 0.86 * t)
    p = np.stack([x + rad * np.cos(a), y + rad * np.sin(a)], 1)
    line(p, w * (1 - 0.45 * t))
    disc(*p[-1], w * 1.1, P)


def frame(d, w, target=G):
    """縁から d の所に、幅 w の枠"""
    x, y = HX - d, HY - d
    poly([(0, y - w), (x - w, y - w), (x - w, 0), (x, 0), (x, y), (0, y)], target)


# 縁の枠
for d, w in ((0.012, 0.020), (0.046, 0.006), (0.226, 0.006), (0.240, 0.014), (0.300, 0.006)):
    frame(d, w)
# 玉の列(内側の細い帯)
for i in range(60):
    for x, y in ((HX - 0.277, i * 0.0390 + 0.0195), (i * 0.0390 + 0.0195, HY - 0.277)):
        if x <= HX - 0.27 and y <= HY - 0.27:
            disc(x, y, 0.0085, P)


# 太い帯の唐草: 帯のまん中を波がうねり、山と谷に花、間に葉と渦
def border(length, put):
    waves = round(length / 0.40)
    pitch = length / waves
    s = np.linspace(0, length - 0.02, 400)
    line([put(u, 0.043 * math.cos(2 * math.pi * u / pitch)) for u in s], 0.0085)
    for i in range(waves * 2 + 1):
        u, up = i * pitch / 2, 1 if i % 2 == 0 else -1
        yield u, up, pitch


def run(length, put, angle_of):
    for u, up, pitch in border(length, put):
        if u < length - 0.045:
            flower(*put(u, -0.022 * up), 0.046, 8, 0.2)
        for side in (1, -1):
            v = u + side * pitch * 0.25
            if 0.01 < v < length - 0.06:
                x, y = put(v, 0.0)
                leaf(x, y, angle_of(62 * up * side + (0 if side > 0 else 180)), 0.075, 0.032, 0.30 * up)
                leaf(x, y, angle_of(-62 * up * side + (180 if side > 0 else 0)), 0.062, 0.026, -0.30 * up)


MID = 0.139                                   # 縁から帯のまん中まで
run(HY - 0.236, lambda u, v: (HX - MID + v, u), lambda a: 90 - a)
run(HX - 0.236, lambda u, v: (u, HY - MID + v), lambda a: a)


def cartouche(w, h):
    """前後の縁のまん中の飾り枠(右半分)。端は花びらのようにとがる"""
    a = np.linspace(math.pi / 2, -math.pi / 2, 80)
    c, k = np.cos(a), np.sin(a)
    return np.stack([w * (0.80 * np.abs(c) ** 0.55 + 0.20 * np.abs(c) ** 9), HY - MID + h * np.sign(k) * np.abs(k) ** 0.62], 1)


for d in (G, P):
    poly(cartouche(0.155, 0.080), d, 0)
    poly([(0, HY - 0.224), (0.127, HY - 0.224), (0.127, HY - 0.054), (0, HY - 0.054)], d, 0)
line(cartouche(0.146, 0.070), 0.0075)
line(cartouche(0.132, 0.059), 0.0028, P)
cx, cy = HX - MID, HY - MID
poly([(cx - .088, cy - .088), (cx + .088, cy - .088), (cx + .088, cy + .088), (cx - .088, cy + .088)], G, 0)
flower(cx, cy, 0.078, 8, math.pi / 8)

# 隅飾り(内側の四角の角から、中心へ向かう唐草)
ix, iy = HX - 0.306, HY - 0.306
t = np.linspace(0, 1, 80)
arc = np.stack([ix - 0.43 * (1 - t) ** 1.5, iy - 0.52 * t ** 1.5], 1)
scallop = 0.020 * np.abs(np.sin(np.pi * 5 * t))[:, None] * np.array([-0.77, -0.64])
line(arc + scallop, 0.011)
line(arc + scallop + np.array([-0.017, -0.014]), 0.0045, P)
flower(ix - 0.105, iy - 0.115, 0.074, 10)
spiral(ix - 0.225, iy - 0.062, 0.050, 10, 1.4, 0.0085)
spiral(ix - 0.058, iy - 0.262, 0.050, 80, 1.4, 0.0085, -1)
for a, l in ((180, 0.10), (270, 0.115), (225, 0.105)):
    leaf(ix - 0.105 + 0.075 * math.cos(math.radians(a)), iy - 0.115 + 0.075 * math.sin(math.radians(a)), a, l * 0.75, 0.036, 0.1)
for x, y, a in ((0.300, 0.030, 188), (0.028, 0.345, 262), (0.310, 0.082, 205), (0.066, 0.352, 246)):
    leaf(ix - x, iy - y, a, 0.055, 0.022)


# まん中の大きな飾り(だ円の花形。y を 1.22 倍)
def med(r, a):
    return r * math.cos(a), r * 1.22 * math.sin(a)


angles = np.linspace(-0.03, math.pi / 2 + 0.03, 260)
lobe = lambda a, r, depth, n: r + depth * abs(math.sin(n * a / 2))  # noqa: E731
line([med(lobe(a, 0.395, 0.034, 16), a) for a in angles], 0.012)
line([med(lobe(a, 0.372, 0.030, 16), a) for a in angles], 0.0045, P)
line([med(lobe(a, 0.225, 0.022, 16), a) for a in angles], 0.0085)
for k in range(5):
    a = k * math.pi / 8
    x, y = med(0.300, a)
    flower(x, y, 0.043, 8, a)
    x, y = med(0.445, a)
    deg = math.degrees(math.atan2(1.22 * math.sin(a), math.cos(a)))
    leaf(x, y, deg, 0.070, 0.036, 0.0)
    disc(*med(0.535, a), 0.009, P)
for k in range(4):
    a = (k + 0.5) * math.pi / 8
    x, y = med(0.262, a)
    deg = math.degrees(math.atan2(1.22 * math.sin(a), math.cos(a)))
    leaf(x, y, deg + 24, 0.085, 0.026, -0.25)
    leaf(x, y, deg - 24, 0.085, 0.026, 0.25)
for k in range(9):
    a = k * math.pi / 16
    x, y = med(0.075, a)
    leaf(x, y, math.degrees(math.atan2(1.22 * math.sin(a), math.cos(a))), 0.125 if k % 2 == 0 else 0.090, 0.040 if k % 2 == 0 else 0.022, 0.0)
disc(0, 0, 0.060)
disc(0, 0, 0.047, G, 0)
disc(0, 0, 0.036, P)

# 前後の飾り(中心の飾りの先)
leaf(0, 0.640, 90, 0.15, 0.090, 0.0)
spiral(0.080, 0.690, 0.044, 200, 1.35, 0.008, -1)
leaf(0.040, 0.650, 28, 0.075, 0.028, 0.3)
flower(0, 0.835, 0.034, 6)
# 地に散らす小花
for x, y in ((0.560, 0.075), (0.470, 0.420), (0.225, 0.720), (0.560, 0.250), (0.350, 0.590)):
    flower(x, y, 0.021, 6)

# ---- N56(折り返すと裏文字になるので、別の絵に縫って、あとで前後の飾り枠に置く)
letters = Image.new("L", (S, S), 0)
L = ImageDraw.Draw(letters)
OX, OY, LH = HX / 2 + 0.003, HY / 2, 0.072


def stroke(points, w, x):
    """文字の 1 画。points = 高さを 1 とした座標、x = 文字の左端"""
    line([(OX + x + a * LH, OY + (b - 0.5) * LH) for a, b in points], np.array(w) * LH if np.ndim(w) else w * LH, L)


def arc_points(x, y, rx, ry, a0, a1, n=60):
    a = np.radians(np.linspace(a0, a1, n))
    return list(zip(x + rx * np.cos(a), y + ry * np.sin(a)))


def swell(n, thin, thick):
    return thin + (thick - thin) * np.sin(np.linspace(0, math.pi, n))


N_X, FIVE_X, SIX_X = -0.092, -0.012, 0.043
stroke([(0.12, 0.0), (0.12, 1.0)], 0.085, N_X)
stroke([(0.82, 0.0), (0.82, 1.0)], 0.085, N_X)
stroke([(0.12, 0.98), (0.82, 0.02)], 0.17, N_X)
for a, b in ((0.12, 0.0), (0.82, 1.0)):
    stroke([(a - 0.12, b), (a + 0.12, b)], 0.055, N_X)
stroke([(-0.04, 1.0), (0.14, 1.0)], 0.055, N_X)
stroke([(0.14, 0.97), (0.36, 1.0), (0.60, 0.98)], 0.13, FIVE_X)
stroke([(0.15, 0.97), (0.09, 0.54)], 0.08, FIVE_X)
stroke(arc_points(0.28, 0.32, 0.31, 0.30, 128, -140), swell(60, 0.08, 0.15), FIVE_X)
stroke(arc_points(0.66, 0.36, 0.60, 0.62, 100, 182), swell(60, 0.07, 0.15), SIX_X)
stroke(arc_points(0.35, 0.30, 0.28, 0.29, 0, 360), 0.115, SIX_X)
for x, y in ((FIVE_X + 0.06 * LH, OY + (0.15 - 0.5) * LH), (SIX_X + 0.58 * LH, OY + (0.92 - 0.5) * LH)):
    disc(OX + x, y, 0.0062, L)

# ---- 色を付ける
yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
mx, my = xx / SX, (S - yy) / SY
edge = np.minimum(HX - mx, HY - my)
base = np.where(((edge > 0.05) & (edge < 0.226))[..., None], np.float32(BAND), np.float32(FIELD))
base = np.where(((edge > 0.254) & (edge < 0.300))[..., None], np.float32(DARK), base)
base = np.where((edge < 0.046)[..., None], np.float32(DARK), base)
m = np.hypot(mx, my / 1.22)
wave = np.abs(np.sin(8 * np.arctan2(my / 1.22, mx)))
base = np.where((m < 0.395 + 0.034 * wave)[..., None], np.float32(BAND), base)
base = np.where((m < 0.225 + 0.022 * wave)[..., None], np.float32((88, 60, 170)), base)
rng = np.random.default_rng(56)
g, p = (np.asarray(im.filter(ImageFilter.GaussianBlur(1.2)), np.float32)[..., None] / 255 for im in (gold, pale))
pile = 1 + 0.05 * np.sin(mx * 2 * math.pi / 0.0042) * np.sin(my * 2 * math.pi / 0.0042) + rng.normal(0, 0.035, (S, S)).astype(np.float32)
stitch = 0.90 + 0.13 * np.sin((mx * 0.78 + my * 0.62) * 2 * math.pi / 0.0052) + rng.normal(0, 0.03, (S, S)).astype(np.float32)
shade = np.asarray(gold.filter(ImageFilter.GaussianBlur(7)), np.float32)[..., None] / 255          # 刺繍のきわに落ちる影
col = base * pile[..., None] * (1 - 0.30 * shade * (1 - g))
col = col * (1 - g) + np.float32(GOLD) * stitch[..., None] * g
col = col * (1 - p) + np.float32(PALE) * stitch[..., None] * p
img = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).resize((N, N), Image.LANCZOS)

# ---- 房(縦の糸)と裏地
T = 128
t = np.zeros((T, T, 3), np.float32)
threads = 0.80 + 0.20 * np.sin(np.arange(T) * 2 * math.pi / 8)[None, :] + rng.normal(0, 0.04, (T, T))
t[:, :T // 2] = (np.float32(GOLD) * threads[..., None])[:, :T // 2]
t[:, T // 2:] = (np.float32(DARK) * (1 + rng.normal(0, 0.06, (T, T, 1))))[:, T // 2:]
Image.fromarray(np.clip(t, 0, 255).astype(np.uint8)).save(OUT / "jutan_t.png")
full = Image.new("RGB", (N * 2, N * 2))
full.paste(img, (N, 0))
full.paste(img.transpose(Image.FLIP_LEFT_RIGHT), (0, 0))
full.paste(full.crop((0, 0, 2 * N, N)).transpose(Image.FLIP_TOP_BOTTOM), (0, N))
hw, hh = round(0.115 * SX / SS), round(0.05 * SY / SS)
tx, ty = px((OX, OY))
crop = (round(tx) - hw * SS, round(ty) - hh * SS, round(tx) + hw * SS, round(ty) + hh * SS)
mask = letters.filter(ImageFilter.GaussianBlur(1.2)).crop(crop).resize((hw * 2, hh * 2), Image.LANCZOS)
thread = Image.fromarray(np.clip(np.float32(PALE) * stitch[..., None], 0, 255).astype(np.uint8)).crop(crop).resize((hw * 2, hh * 2), Image.LANCZOS)
for y, turned in ((round(MID / HY * N), True), (round(2 * N - MID / HY * N), False)):
    a, b = (im.transpose(Image.ROTATE_180) if turned else im for im in (thread, mask))
    full.paste(a, (N - hw, y - hh), b)
full.save(OUT / "jutan_d.png")
full.resize((912, 1200), Image.LANCZOS).save(OUT / "柄の確認.png")


def write_dds(name, im):
    """DXT1 + ミップマップ"""
    n, payload, levels = im.width, b"", 0
    while im.width >= 4:
        b = io.BytesIO()
        im.save(b, "DDS", pixel_format="DXT1")
        payload, levels = payload + b.getvalue()[128:], levels + 1
        if levels == 1:
            head = bytearray(b.getvalue()[:128])
        im = im.resize((im.width // 2, im.height // 2), Image.BOX)
    head[8:12] = (0x1 | 0x2 | 0x4 | 0x1000 | 0x20000 | 0x80000).to_bytes(4, "little")
    head[20:24] = (n * n // 2).to_bytes(4, "little")
    head[28:32] = levels.to_bytes(4, "little")
    head[108:112] = (0x1000 | 0x8 | 0x400000).to_bytes(4, "little")
    (OUT / f"{name}.dds").write_bytes(bytes(head) + payload)


write_dds("jutan_d", full)
write_dds("jutan_t", Image.open(OUT / "jutan_t.png"))
write_dds("jutan_s", Image.new("RGB", (16, 16)))
print("OK")
