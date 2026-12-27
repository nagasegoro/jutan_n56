"""絵 → 乗り物 → なびく布 → 座る姿勢 → stream/。python -X utf8 tools/build_all.py
要るもの: Blender 4.2 + Sollumz 2.9.x・Pillow・numpy・CodeWalker.Core で作った xml2bin 変換ツール(同梱していない)。
環境変数: JUTAN_BLENDER / JUTAN_XML2BIN / JUTAN_SKELETON(pose.py)"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORK, STREAM, NAME = ROOT / "work" / "build", ROOT / "stream", "jutan_n56"
TEXTURES = ("jutan_d", "jutan_t", "jutan_s")
BLENDER, EXE = os.environ.get("JUTAN_BLENDER", "blender"), os.environ.get("JUTAN_XML2BIN")
if not EXE:
    sys.exit("JUTAN_XML2BIN を設定してください / set JUTAN_XML2BIN")


def run(*cmd):
    if subprocess.run([str(c) for c in cmd]).returncode:
        sys.exit(f"失敗 / failed: {cmd[:6]}")


def texture(name):
    dds = (WORK / f"{name}.dds").read_bytes()
    size, mips = int.from_bytes(dds[12:16], "little"), int.from_bytes(dds[28:32], "little")
    shutil.copyfile(WORK / f"{name}.dds", WORK / NAME / f"{name}.dds")
    return f'''<Item><Name>{name}</Name><Unk32 value="128" /><Usage>DIFFUSE</Usage><UsageFlags>X32, X64, X128, UNK24</UsageFlags><ExtraFlags value="0" />
  <Width value="{size}" /><Height value="{size}" /><MipLevels value="{mips}" /><Format>D3DFMT_DXT1</Format><FileName>{name}.dds</FileName></Item>'''


run(sys.executable, "-X", "utf8", ROOT / "tools/make_texture.py", WORK)
run(BLENDER, "-b", "--python-exit-code", "1", "-P", ROOT / "tools/build_vehicle.py", "--", WORK)
run(BLENDER, "-b", "--python-exit-code", "1", "-P", ROOT / "tools/build_cloth.py", "--", WORK)
(WORK / NAME).mkdir(exist_ok=True)
(WORK / f"{NAME}.ytd.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<TextureDictionary>\n' + "\n".join(map(texture, TEXTURES)) + "\n</TextureDictionary>\n", encoding="utf-8")
CLOTH, MOTION = f"{NAME}_cloth", f"{NAME}@cloth"
xml = (WORK / f"{CLOTH}.ydr.xml").read_text(encoding="utf-8")
vec = lambda tag, out, pad: "<%s x=\"%g\" y=\"%g\" z=\"%g\" />" % (out, *(float(v) + pad for v in re.search(rf'<{tag} x="([^"]+)" y="([^"]+)" z="([^"]+)"', xml).groups()))  # noqa: E731
radius = float(re.search(r'<BoundingSphereRadius value="([^"]+)"', xml).group(1)) + 0.15
(WORK / f"{NAME}.ytyp.xml").write_text(f'''<?xml version="1.0" encoding="UTF-8"?>
<CMapTypes><extensions /><archetypes><Item type="CBaseArchetypeDef"><lodDist value="200" /><flags value="512" /><specialAttribute value="0" />{vec("BoundingBoxMin", "bbMin", -0.15)}{vec("BoundingBoxMax", "bbMax", 0.15)}{vec("BoundingSphereCenter", "bsCentre", 0)}<bsRadius value="{radius:g}" /><hdTextureDist value="30" /><name>{CLOTH}</name><textureDictionary>{NAME}</textureDictionary><clipDictionary>{MOTION}</clipDictionary><drawableDictionary /><physicsDictionary /><assetType>ASSET_TYPE_DRAWABLE</assetType><assetName>{CLOTH}</assetName><extensions /></Item></archetypes><name>{NAME}</name><dependencies /><compositeEntityTypes /></CMapTypes>
''', encoding="utf-8")
STREAM.mkdir(exist_ok=True)
for f in (f"{NAME}.yft", f"{NAME}.ytd", f"{NAME}.ytyp", f"{CLOTH}.ydr", f"{MOTION}.ycd"):
    run(EXE, "xml2bin", WORK / f"{f}.xml", STREAM / f)
run(sys.executable, "-X", "utf8", ROOT / "tools/build_anim.py")
print("OK", {p.name: p.stat().st_size for p in STREAM.iterdir()})
