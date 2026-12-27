"""なびく布(骨つきの ydr)と、その動き(ycd の XML)を作る。blender -b -P tools/build_cloth.py -- <出力フォルダ> [確認の絵のフォルダ]"""
import importlib
import re
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import carpet_model as cm  # noqa: E402
import cloth_motion as motion  # noqa: E402

ARGS = [Path(a).resolve() for a in sys.argv[sys.argv.index("--") + 1:]]
OUT, NAME, DICT = ARGS[0], "jutan_n56_cloth", "jutan_n56@cloth"
SZ = next(k for k in bpy.context.preferences.addons.keys() if k.endswith("sollumz"))
mod = lambda p: importlib.import_module(SZ + "." + p)  # noqa: E731
SollumType, LODLevel = mod("sollumz_properties").SollumType, mod("lods").LODLevel
DETAIL = {LODLevel.HIGH: (cm.NX, cm.NY, 24), LODLevel.MEDIUM: (22, 28, 12), LODLevel.LOW: (12, 14, 6), LODLevel.VERYLOW: (6, 8, 4)}
bh, dh = mod("tools.blenderhelper"), mod("tools.drawablehelper")
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)

arm = bpy.data.armatures.new(f"{NAME}.skel")
draw = bh.create_blender_object(SollumType.DRAWABLE, NAME, arm)
bpy.context.view_layer.objects.active = draw
bpy.ops.object.mode_set(mode="EDIT")
for n, parent, pos in [("cloth_root", None, (0, 0, 0))] + motion.BONES:
    b = arm.edit_bones.new(n)
    if parent:
        b.parent = arm.edit_bones[parent]
        pos = tuple(b.parent.head + Vector(pos))
    b.head, b.tail, b.roll = pos, (pos[0], pos[1] + 0.05, pos[2]), 0
bpy.ops.object.mode_set(mode="OBJECT")
for b in arm.bones:
    have = {f.name for f in b.bone_properties.flags}
    for f in ("RotX", "RotY", "RotZ", "TransX", "TransY", "TransZ"):
        if f not in have:
            b.bone_properties.flags.add().name = f


def material(tex):
    m = mod("ydr.shader_materials").create_shader("default.sps")
    m.name = f"{NAME}_{tex}"
    m.node_tree.nodes["DiffuseSampler"].image = bpy.data.images.load(str(OUT / f"{tex}.png"))
    for n in m.node_tree.nodes:
        if hasattr(n, "texture_properties"):
            n.texture_properties.embedded = False
    return m


TOP, PLAIN = material("jutan_d"), material("jutan_t")


def ready(me, *mats):
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    for d in me.color_attributes.new(name="Color 1", type="BYTE_COLOR", domain="CORNER").data:
        d.color = (1, 1, 1, 1)
    return me


def add_model(name, lods, weight):
    ob = bh.create_blender_object(SollumType.DRAWABLE_MODEL, name, lods[LODLevel.HIGH])
    ob.parent = draw
    for lv, me in lods.items():
        ob.sz_lods.get_lod(lv).mesh = me
    for m in lods[LODLevel.HIGH].materials:
        mod("ydr.operators.materials").post_create_shader_update_object(ob, m)
    for lv in lods:
        ob.sz_lods.active_lod_level = lv
        ob.vertex_groups.clear()
        for n, *_ in motion.BONES:
            ob.vertex_groups.new(name=n)
        for v in ob.data.vertices:
            for n, w in weight(v.co):
                ob.vertex_groups[n].add([v.index], w, "REPLACE")
    ob.sz_lods.active_lod_level = LODLevel.HIGH
    bh.add_armature_modifier(ob, draw)


add_model("cloth", {lv: ready(cm.carpet(a, b), TOP, PLAIN) for lv, (a, b, _) in DETAIL.items()}, lambda v: motion.weights(v.x, v.y))
add_model("cloth_tassels", {lv: ready(cm.tassels(c), PLAIN) for lv, (_, _, c) in DETAIL.items()}, lambda v: motion.tassel_weights(*v))
es = bpy.context.preferences.addons[SZ].preferences.export_settings
es.target_versions, es.target_formats, es.limit_to_selected, es.exclude_skeleton = {"GEN8"}, {"CWXML"}, True, False
bpy.ops.object.select_all(action="DESELECT")
draw.select_set(True)
bpy.context.view_layer.objects.active = draw
print("EXPORT", bpy.ops.sollumz.export_assets(directory=str(OUT)))

xml = (OUT / f"{NAME}.ydr.xml").read_text(encoding="utf-8")
TAGS = {m[1]: int(m[2]) for m in re.finditer(r'<Name>(\w+)</Name>\s*<Tag value="(\d+)" />', xml)}
ORDER = sorted(range(len(motion.BONES)), key=lambda i: TAGS[motion.BONES[i][0]])


def raw(columns):
    return "<Item><Channels>" + "".join(f'<Item><Type value="RawFloat" /><Values>{" ".join(f"{v:.6g}" for v in c)}</Values></Item>' for c in columns) + "</Channels></Item>"


clips = anims = ""
for number, name in enumerate(motion.CLIPS, 1):
    poses = motion.frames(name)
    n, length = len(poses), f"{(len(poses) - 1) / motion.FPS:.6g}"
    ids = "".join(f'<Item><BoneId value="{TAGS[motion.BONES[i][0]]}" /><Track value="{t}" /><Unk0 value="{t}" /></Item>' for t in (0, 1) for i in ORDER)
    data = "".join(raw([[p] * n for p in motion.BONES[i][2][:2]] + [[motion.BONES[i][2][2] + f[i][0] for f in poses]]) for i in ORDER)
    data += "".join(raw([[f[i][1][c] for f in poses] for c in range(4)]) for i in ORDER)
    clips += (f'<Item><Hash>{name}</Hash><Name>pack:/{name}.clip</Name><Type value="Animation" /><Unknown30 value="0" /><Tags /><Properties />'
              f'<AnimationHash>{name}</AnimationHash><StartTime value="0" /><EndTime value="{length}" /><Rate value="1" /></Item>')
    anims += (f'<Item><Hash>{name}</Hash><Unknown10 value="1" /><FrameCount value="{n}" /><SequenceFrameLimit value="{n + 30}" /><Duration value="{length}" />'
              f'<Unknown1C>hash_{0x4E353800 + number:08X}</Unknown1C><BoneIds>{ids}</BoneIds><Sequences><Item><Hash>hash_00000000</Hash>'
              f'<FrameCount value="{n}" /><SequenceData>{data}</SequenceData></Item></Sequences></Item>')
(OUT / f"{DICT}.ycd.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<ClipDictionary><Clips>{clips}</Clips><Animations>{anims}</Animations></ClipDictionary>\n', encoding="utf-8")
print("BONES", len(TAGS))

if len(ARGS) > 1:
    look = ARGS[1]
    look.mkdir(parents=True, exist_ok=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light, sc.display.shading.color_type = "STUDIO", "TEXTURE"
    sc.render.resolution_x, sc.render.resolution_y = 560, 380
    sc.world = bpy.data.worlds.new("w")
    sc.world.color = (0.62, 0.72, 0.84)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location, cam.data.lens = (3.5, 2.3, 1.35), 48
    cam.rotation_euler = (Vector((0, -0.05, -0.05)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    for name, count in (("hover", 24), ("cruise", 24), ("fast", 24)):
        for k in range(count):
            for (n, *_), (dz, (x, y, z, w)) in zip(motion.BONES, motion.pose(name, k / count)):
                p = draw.pose.bones[n]
                p.rotation_mode, p.location, p.rotation_quaternion = "QUATERNION", (0, 0, dz), Quaternion((w, x, y, z))
            sc.render.filepath = str(look / f"{name}_{k:02d}.png")
            bpy.ops.render.render(write_still=True)
