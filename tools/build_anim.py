"""座る姿勢(stream/jutan_n56@sit.ycd)を書き出す。center = 1 人(まん中)・left = 2 人のときの運転手・right = となりの人
環境変数: JUTAN_SKELETON(pose.py)・JUTAN_XML2BIN"""
import math
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pose import BONES, INDEX, sit, solve  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
WORK, NAME = ROOT / "work" / "build", "jutan_n56@sit"
FPS, FRAMES = 30, 121
SIDE = 0.43                                  # 2 人のとき、まん中から左右へずれる距離(となりの席の骨も同じ)
SKIP = re.compile(r"^(FB_|FACIAL|MH_|RB_|SM_|SPR_|EO_|PH_|IK_)")
KEEP = sorted((i for i, b in enumerate(BONES) if not SKIP.match(b[0])), key=lambda n: BONES[n][1])


def fmt(v):
    return f"{v:.7g}"


def item(kind, body):
    return f'<Item><Type value="{kind}" />{body}</Item>'


def frames(phase):
    out, last = np.array(sit(-1)), np.array(sit(1))
    ends = [q / np.linalg.norm(q, axis=1, keepdims=True) for q in (out, last)]
    ends[1] *= np.where((ends[0] * ends[1]).sum(1, keepdims=True) < 0, -1, 1)
    w = [0.5 + 0.5 * math.sin(2 * math.pi * (k / (FRAMES - 1) + phase)) for k in range(FRAMES)]
    q = np.array([ends[0] * (1 - a) + ends[1] * a for a in w])
    return q / np.linalg.norm(q, axis=2, keepdims=True)


def animation(name, x, phase, number):
    q = frames(phase)
    pos, _ = solve(list(q[0]))
    hip = (pos[INDEX["SKEL_L_Thigh"]] + pos[INDEX["SKEL_R_Thigh"]]) / 2
    root = np.array([x - hip[0], -hip[1], -hip[2]])          # 人の原点 = 左右の足の付け根のまん中
    ids = f'<Item><BoneId value="{BONES[0][1]}" /><Track value="0" /><Unk0 value="0" /></Item>'
    data = "<Item><Channels>" + item("StaticVector3", '<Value x="%s" y="%s" z="%s" />' % tuple(map(fmt, root))) + "</Channels></Item>"
    for i in KEEP:
        ids += f'<Item><BoneId value="{BONES[i][1]}" /><Track value="1" /><Unk0 value="1" /></Item>'
        if np.ptp(q[:, i], axis=0).max() < 1e-6:
            body = item("StaticQuaternion", '<Value x="%s" y="%s" z="%s" w="%s" />' % tuple(map(fmt, q[0, i])))
        else:
            body = "".join(item("RawFloat", f'<Values>{" ".join(map(fmt, q[:, i, c]))}</Values>') for c in range(4))
        data += f"<Item><Channels>{body}</Channels></Item>"
    length = fmt((FRAMES - 1) / FPS)
    clip = (f'<Item><Hash>{name}</Hash><Name>pack:/{name}.clip</Name><Type value="Animation" /><Unknown30 value="0" /><Tags /><Properties />'
            f'<AnimationHash>{name}</AnimationHash><StartTime value="0" /><EndTime value="{length}" /><Rate value="1" /></Item>')
    anim = (f'<Item><Hash>{name}</Hash><Unknown10 value="1" /><FrameCount value="{FRAMES}" /><SequenceFrameLimit value="{FRAMES + 30}" /><Duration value="{length}" />'
            f'<Unknown1C>hash_{0x4E353700 + number:08X}</Unknown1C><BoneIds>{ids}</BoneIds><Sequences><Item><Hash>hash_00000000</Hash>'
            f'<FrameCount value="{FRAMES}" /><SequenceData>{data}</SequenceData></Item></Sequences></Item>')
    return clip, anim


WORK.mkdir(parents=True, exist_ok=True)
(ROOT / "stream").mkdir(exist_ok=True)
parts = [animation(*a) for a in (("center", 0.0, 0.0, 1), ("left", -SIDE, 0.0, 2), ("right", 0.0, 0.4, 3))]
xml = WORK / f"{NAME}.ycd.xml"
xml.write_text('<?xml version="1.0" encoding="UTF-8"?>\n<ClipDictionary><Clips>' + "".join(p[0] for p in parts) + "</Clips><Animations>" + "".join(p[1] for p in parts) + "</Animations></ClipDictionary>\n", encoding="utf-8")
sys.exit(subprocess.run([os.environ["JUTAN_XML2BIN"], "xml2bin", str(xml), str(ROOT / "stream" / f"{NAME}.ycd")]).returncode)
