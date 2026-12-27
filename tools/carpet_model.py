"""絨毯の形(Blender の中で使う)。前 = +Y・上 = +Z・原点 = 絨毯の中心の表面。"""
import math

import bmesh
import bpy

HX, HY, THICK = 0.95, 1.25, 0.022
NX, NY = 40, 52


def height(x, y):
    """座る所(まん中)は平ら。まわりだけ波打ち、前の端は少し巻き上がり、四隅は軽く垂れる。"""
    u, v = x / HX, y / HY
    out = max(0.0, max(abs(u) - 0.55, abs(v) - 0.42) / 0.5)
    z = 0.050 * out * math.sin(v * 5.6 + u * 1.7 + 0.6) + 0.022 * out * math.sin(u * 7.0 - v * 2.3)
    z += 0.17 * max(0.0, v - 0.62) ** 2 / 0.144 - 0.06 * max(0.0, -v - 0.66) ** 2 / 0.1156
    return z - 0.055 * max(0.0, abs(u) - 0.6) * max(0.0, abs(v) - 0.6) / 0.16


def normal(x, y, e=0.01):
    a = (height(x + e, y) - height(x - e, y)) / (2 * e)
    b = (height(x, y + e) - height(x, y - e)) / (2 * e)
    n = math.sqrt(a * a + b * b + 1)
    return -a / n, -b / n, 1 / n


def carpet(nx=NX, ny=NY):
    """表 = 柄・裏と横 = 濃い色"""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap 0")
    grid = {}
    for side in (0, 1):
        for i in range(nx + 1):
            for j in range(ny + 1):
                x, y = (2 * i / nx - 1) * HX, (2 * j / ny - 1) * HY
                n = normal(x, y)
                k = THICK * side
                grid[side, i, j] = (bm.verts.new((x - n[0] * k, y - n[1] * k, height(x, y) - n[2] * k)), x, y)

    def face(keys, mat):
        f = bm.faces.new([grid[k][0] for k in keys])
        f.material_index, f.smooth = mat, True
        for loop, k in zip(f.loops, keys):
            _, x, y = grid[k]
            loop[uv].uv = (0.5 + 0.5 * x / HX, 0.5 + 0.5 * y / HY) if mat == 0 else (0.75 + 0.2 * x / HX, 0.5 + 0.4 * y / HY)

    for i in range(nx):
        for j in range(ny):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            face([(0, *k) for k in q], 0)
            face([(1, *k) for k in q[::-1]], 1)
    ring = [(i, 0) for i in range(nx)] + [(nx, j) for j in range(ny)] + [(i, ny) for i in range(nx, 0, -1)] + [(0, j) for j in range(ny, 0, -1)]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        face([(1, *a), (1, *b), (0, *b), (0, *a)], 1)
    me = bpy.data.meshes.new("carpet")
    bm.to_mesh(me)
    bm.free()
    return me


# 房の輪郭(半径, 上からの長さ)。結び玉 → くびれ → 糸の束
TASSEL = [(0.004, 0.000), (0.016, 0.004), (0.026, 0.016), (0.029, 0.030), (0.025, 0.044), (0.015, 0.054), (0.017, 0.060), (0.017, 0.068), (0.015, 0.073),
          (0.022, 0.082), (0.031, 0.100), (0.036, 0.130), (0.039, 0.170), (0.042, 0.215), (0.030, 0.217), (0.0, 0.205)]


def tassels(around=24):
    """四隅の角房。糸の束は、1 本おきに太さを変えてひだにする。"""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap 0")
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (HX + 0.004), sy * (HY + 0.004)
            top = height(sx * HX, sy * HY) - 0.004
            rows = []
            for r, d in TASSEL:
                row = []
                for k in range(around):
                    a = 2 * math.pi * k / around
                    fold = 1 + (0.11 if k % 2 else -0.11) * min(1.0, max(0.0, (d - 0.074) / 0.04))
                    lean = 0.25 * max(0.0, d - 0.07) ** 1.3
                    row.append(bm.verts.new((x + sx * lean + r * fold * math.cos(a), y + sy * lean + r * fold * math.sin(a), top - d)))
                rows.append(row)
            for n in range(len(rows) - 1):
                for k in range(around):
                    q = [rows[n][k], rows[n + 1][k], rows[n + 1][(k + 1) % around], rows[n][(k + 1) % around]]
                    f = bm.faces.new(q)
                    f.smooth = True
                    for loop, (kk, nn) in zip(f.loops, ((k, n), (k, n + 1), (k + 1, n + 1), (k + 1, n))):
                        loop[uv].uv = (0.02 + 0.46 * kk / around, 1 - TASSEL[nn][1] / 0.22)
    me = bpy.data.meshes.new("tassels")
    bm.to_mesh(me)
    bm.free()
    return me
