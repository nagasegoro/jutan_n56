"""布のなびき。骨の並びと、時間ごとの動き。波は前(+Y)から後ろへ流れる。人が座る所はほとんど動かない。"""
import math

import numpy as np

from carpet_model import HX, HY, height

FPS = 30
XS, YS = np.linspace(-HX, HX, 5), np.linspace(-HY, HY, 9)
# 名前: 長さ(秒)・波の数・高さ(m)・房が後ろへ流れる角度・房のゆれ(度)
CLIPS = {"hover": (4.0, 2, 0.020, 0, 11), "cruise": (3.0, 3, 0.036, 22, 11), "fast": (2.0, 4, 0.052, 44, 12)}
TIP = 0.105                                   # 房の 2 つ目の関節(上からの長さ)
GRID = [(f"cloth_{i}_{j}", x, y) for i, x in enumerate(XS) for j, y in enumerate(YS)]
CORNERS = [(f"tassel_{'l' if sx < 0 else 'r'}{'f' if sy > 0 else 'b'}", sx, sy) for sx in (-1, 1) for sy in (-1, 1)]
# (名前, 親, 親からの位置)
BONES = [(n, "cloth_root", (float(x), float(y), height(x, y))) for n, x, y in GRID]
for _n, _sx, _sy in CORNERS:
    BONES += [(_n, "cloth_root", (_sx * HX, _sy * HY, height(_sx * HX, _sy * HY))), (f"{_n}_tip", _n, (0.0, 0.0, -TIP))]


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def lift(clip, x, y, t):
    _, waves, amp, _, _ = CLIPS[clip]
    u, v = x / HX, y / HY
    edge = smooth(max((abs(u) - 0.62) / 0.38, (abs(v) - 0.40) / 0.60))
    a = amp * (0.08 + 0.92 * edge) * (1 + 0.6 * max(0.0, -v))
    w = 2 * math.pi
    return a * (math.sin(w * (y / 1.25 + waves * t) + 0.9 * u) + 0.35 * math.sin(w * (y / 0.9 + (waves + 1) * t) - 2.0 * u + 1.0))


def quat(rx, ry):
    a, b = rx / 2, ry / 2
    return math.sin(a) * math.cos(b), math.cos(a) * math.sin(b), -math.sin(a) * math.sin(b), math.cos(a) * math.cos(b)


def pose(clip, t):
    """t = 0〜1。骨ごとの (上下の移動, 回転)"""
    out, e = [], 0.01
    for _, x, y in GRID:
        dy = (lift(clip, x, y + e, t) - lift(clip, x, y - e, t)) / (2 * e)
        dx = (lift(clip, x + e, y, t) - lift(clip, x - e, y, t)) / (2 * e)
        out.append((lift(clip, x, y, t), quat(math.atan(dy), -math.atan(dx))))
    _, waves, _, back, swing = CLIPS[clip]
    for k, (_, sx, sy) in enumerate(CORNERS):
        a = 2 * math.pi * (waves * t + sy * 0.9) + k * 0.7
        out.append((lift(clip, sx * HX, sy * HY, t), quat(math.radians(-back + swing * math.sin(a)), math.radians(swing * 0.7 * math.cos(a)))))
        a -= 1.1                              # 先は遅れて揺れる
        out.append((0.0, quat(math.radians(-back * 0.35 + swing * 1.2 * math.sin(a)), math.radians(swing * 0.8 * math.cos(a)))))
    return out


def frames(clip):
    n = round(CLIPS[clip][0] * FPS)
    return [pose(clip, k / n) for k in range(n + 1)]


def weights(x, y):
    """頂点がどの骨にどれだけ付くか(となりの 4 本)"""
    def near(v, axis):
        i = min(len(axis) - 2, max(0, int(np.searchsorted(axis, v) - 1)))
        s = smooth((v - axis[i]) / (axis[i + 1] - axis[i]))
        return ((i, 1 - s), (i + 1, s))
    return [(f"cloth_{i}_{j}", a * b) for i, a in near(x, XS) for j, b in near(y, YS) if a * b > 1e-4]


def tassel_weights(x, y, z):
    n = f"tassel_{'l' if x < 0 else 'r'}{'f' if y > 0 else 'b'}"
    top = height(math.copysign(HX, x), math.copysign(HY, y))
    tip = smooth((top - z - 0.075) / 0.07)
    return [(b, w) for b, w in ((n, 1 - tip), (f"{n}_tip", tip)) if w > 1e-4]
