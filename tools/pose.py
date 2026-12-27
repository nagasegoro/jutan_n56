"""絨毯に座る姿勢(あぐら)を、人の骨組みから計算する。環境変数 JUTAN_SKELETON = mp_m_freemode_01.yft.xml(同梱していない)"""
import math
import os
import re
from pathlib import Path

import numpy as np


def quat_mul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return np.array([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz])


def conj(q):
    return np.array([-q[0], -q[1], -q[2], q[3]])


def rotate(q, v):
    return quat_mul(quat_mul(q, np.array([*v, 0.0])), conj(q))[:3]


def turn(axis, degrees):
    a = math.radians(degrees) / 2
    return np.array([*(np.array(axis, float) / np.linalg.norm(axis) * math.sin(a)), math.cos(a)])


def swing(a, b):
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    q = np.array([*np.cross(a, b), 1.0 + a @ b])
    return q / np.linalg.norm(q)


def load(path):
    text = Path(path).read_text(encoding="utf-8")
    text = text[text.index("<Bones"):text.index("</Bones>")]
    num = lambda s: np.array([float(v) for v in re.findall(r'"([^"]*)"', s)])  # noqa: E731
    return [(m[1], int(m[2]), int(m[3]), num(m[4]), num(m[5])) for m in re.finditer(
        r'<Item>\s*<Name>(.*?)</Name>\s*<Tag value="(\d+)" />.*?<ParentIndex value="(-?\d+)" />.*?<Translation (.*?) />\s*<Rotation (.*?) />', text, re.S)]


BONES = load(os.environ["JUTAN_SKELETON"])
INDEX = {b[0]: i for i, b in enumerate(BONES)}


def solve(local):
    pos, rot = [], []
    for i, (_, _, parent, t, _) in enumerate(BONES):
        pos.append(t if parent < 0 else pos[parent] + rotate(rot[parent], t))
        rot.append(local[i] if parent < 0 else quat_mul(rot[parent], local[i]))
    return pos, rot


def sit(breath=0.0, sway=0.0):
    """あぐら。手はひざの上。breath = 息(−1〜1)・sway = 体の横のゆれ(度)"""
    local = [b[4].copy() for b in BONES]
    local[0] = np.array([0.0, 0.0, 0.0, 1.0])

    def world_turn(name, q):
        _, rot = solve(local)
        i = INDEX[name]
        local[i] = quat_mul(conj(rot[BONES[i][2]]), quat_mul(q, rot[i]))

    def aim(name, child, target):
        pos, _ = solve(local)
        world_turn(name, swing(pos[INDEX[child]] - pos[INDEX[name]], np.array(target, float)))

    def reach(upper, fore, hand, goal, pole):
        """2 本の骨で goal に手足を届かせる。pole = ひじ・ひざの向く方向"""
        pos, _ = solve(local)
        a, b, c = (pos[INDEX[n]] for n in (upper, fore, hand))
        l1, l2, d = np.linalg.norm(b - a), np.linalg.norm(c - b), np.array(goal) - a
        n = min(np.linalg.norm(d), (l1 + l2) * 0.999)
        d = d / np.linalg.norm(d)
        x = (l1 ** 2 - l2 ** 2 + n ** 2) / (2 * n)
        side = np.array(pole, float) - (np.array(pole) @ d) * d
        mid = a + d * x + side / np.linalg.norm(side) * math.sqrt(max(0.0, l1 ** 2 - x ** 2))
        aim(upper, fore, mid - a)
        pos, _ = solve(local)
        aim(fore, hand, np.array(goal) - pos[INDEX[fore]])

    world_turn("SKEL_Spine0", turn((0, 1, 0), sway))
    world_turn("SKEL_Spine1", turn((1, 0, 0), -4 + 0.8 * breath))
    world_turn("SKEL_Spine3", turn((1, 0, 0), 2 - 0.8 * breath))
    pos, _ = solve(local)
    hip = (pos[INDEX["SKEL_L_Thigh"]] + pos[INDEX["SKEL_R_Thigh"]]) / 2
    for side, s, forward in (("L", -1, 0.25), ("R", 1, 0.37)):
        reach(f"SKEL_{side}_Thigh", f"SKEL_{side}_Calf", f"SKEL_{side}_Foot", hip + np.array([-s * 0.10, forward, -0.040]), (s, 0.45, 0.10))
        aim(f"SKEL_{side}_Foot", f"SKEL_{side}_Toe0", (-s * 0.92, 0.36, -0.12))
    pos, _ = solve(local)
    for side, s in (("L", -1), ("R", 1)):
        knee = pos[INDEX[f"SKEL_{side}_Calf"]]
        reach(f"SKEL_{side}_UpperArm", f"SKEL_{side}_Forearm", f"SKEL_{side}_Hand", knee + np.array([-s * 0.05, -0.075, 0.105]), (s * 0.7, -0.6, -0.4))
        aim(f"SKEL_{side}_Hand", f"SKEL_{side}_Finger20", (s * 0.25, 0.85, -0.45))
    return local


if __name__ == "__main__":
    import sys
    pos, _ = solve(sit())
    pos = np.array(pos)
    np.savez(sys.argv[1], pos=pos, parent=[b[2] for b in BONES], name=[b[0] for b in BONES])
    for n in ("SKEL_Pelvis", "SKEL_L_Thigh", "SKEL_L_Calf", "SKEL_L_Foot", "SKEL_L_Toe0", "SKEL_R_Calf", "SKEL_R_Foot", "SKEL_L_Hand", "SKEL_R_Hand", "SKEL_Head"):
        print(n, pos[INDEX[n]].round(2))
