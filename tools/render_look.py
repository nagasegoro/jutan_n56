"""確認の絵。blender -b -P tools/render_look.py -- <絵のフォルダ> <出力フォルダ> <pose.npz>"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import carpet_model as cm  # noqa: E402

TEX, OUT, POSE = (Path(a).resolve() for a in sys.argv[sys.argv.index("--") + 1:][:3])
OUT.mkdir(parents=True, exist_ok=True)
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)


def material(name, image=None, bump=None, color=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    tree = m.node_tree
    b = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = 0.95
    b.inputs["Metallic"].default_value = 0.0
    b.inputs["Specular IOR Level"].default_value = 0.1
    if color:
        b.inputs["Base Color"].default_value = color
    if image:
        t = tree.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(TEX / image))
        tree.links.new(t.outputs[0], b.inputs["Base Color"])
    if bump:
        t, n = tree.nodes.new("ShaderNodeTexImage"), tree.nodes.new("ShaderNodeNormalMap")
        t.image = bpy.data.images.load(str(TEX / bump))
        t.image.colorspace_settings.name = "Non-Color"
        n.inputs["Strength"].default_value = 0.6
        tree.links.new(t.outputs[0], n.inputs["Color"])
        tree.links.new(n.outputs[0], b.inputs["Normal"])
    return m


def add(me, *mats):
    ob = bpy.data.objects.new(me.name, me)
    bpy.context.scene.collection.objects.link(ob)
    for m in mats:
        me.materials.append(m)
    return ob


top, plain = material("top", "jutan_d.png"), material("plain", "jutan_t.png")
c, t = add(cm.carpet(), top, plain), add(cm.tassels(), plain)
print("三角形", sum(len(p.vertices) - 2 for o in (c, t) for p in o.data.polygons))
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, -0.62))
bpy.context.object.data.materials.append(material("ground", color=(0.30, 0.31, 0.27, 1)))

data = np.load(POSE)
pos, parent, name = data["pos"], data["parent"], [str(n) for n in data["name"]]
at = {n: Vector(p) for n, p in zip(name, pos)}
low = (at["SKEL_L_Thigh"].z + at["SKEL_R_Thigh"].z) / 2 - 0.10
skin, cloth, dark = material("skin", color=(0.55, 0.38, 0.29, 1)), material("cloth", color=(0.62, 0.62, 0.60, 1)), material("trousers", color=(0.12, 0.13, 0.16, 1))
people = []


def limb(a, b, r1, r2, mat, off):
    a, b = at[a] if isinstance(a, str) else a, at[b] if isinstance(b, str) else b
    d = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=r1, radius2=r2, depth=d.length, location=(a + b) / 2 + off, rotation=d.to_track_quat("Z", "Y").to_euler())
    objs = [bpy.context.object]
    for p, r in ((a, r1), (b, r2)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=r, location=p + off)
        objs.append(bpy.context.object)
    for o in objs:
        o.data.materials.append(mat)
        for f in o.data.polygons:
            f.use_smooth = True
    people.extend(objs)


def person(x):
    hip = (at["SKEL_L_Thigh"] + at["SKEL_R_Thigh"]) / 2
    off = Vector((x - hip.x, -0.12 - hip.y, -low))
    limb("SKEL_Pelvis", "SKEL_Spine1", 0.135, 0.125, cloth, off)
    limb("SKEL_Spine1", "SKEL_Spine3", 0.125, 0.145, cloth, off)
    limb("SKEL_Spine3", "SKEL_Neck_1", 0.145, 0.055, cloth, off)
    limb("SKEL_Neck_1", at["SKEL_Head"] + Vector((0, 0.01, 0.10)), 0.052, 0.10, skin, off)
    for s in "LR":
        limb(f"SKEL_{s}_Thigh", f"SKEL_{s}_Calf", 0.082, 0.056, dark, off)
        limb(f"SKEL_{s}_Calf", f"SKEL_{s}_Foot", 0.055, 0.038, dark, off)
        limb(f"SKEL_{s}_Foot", f"SKEL_{s}_Toe0", 0.040, 0.034, skin, off)
        limb(f"SKEL_{s}_UpperArm", f"SKEL_{s}_Forearm", 0.052, 0.040, cloth, off)
        limb(f"SKEL_{s}_Forearm", f"SKEL_{s}_Hand", 0.040, 0.028, cloth, off)
        limb(f"SKEL_{s}_Hand", f"SKEL_{s}_Finger20", 0.032, 0.026, skin, off)


scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising = "CPU", 24, True
scene.render.threads_mode, scene.render.threads = "FIXED", 8
scene.render.resolution_x, scene.render.resolution_y = 1000, 720
scene.view_settings.view_transform = "Standard"
world = bpy.data.worlds.new("w")
world.use_nodes = True
next(n for n in world.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (0.50, 0.62, 0.80, 1)
next(n for n in world.node_tree.nodes if n.type == "BACKGROUND").inputs[1].default_value = 0.75
scene.world = world
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy, sun.data.angle, sun.rotation_euler = 2.6, 0.03, (math.radians(38), math.radians(12), math.radians(35))
scene.collection.objects.link(sun)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(cam)
scene.camera = cam


def shot(file, eye, target, lens=45):
    cam.location, cam.data.lens = eye, lens
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(OUT / file)
    bpy.ops.render.render(write_still=True)


def clear():
    for o in people:
        bpy.data.objects.remove(o)
    people.clear()


shot("6_N56.png", (0.35, -2.6, 1.0), (0, -0.85, -0.05), 50)
shot("1_絨毯.png", (2.7, 3.6, 2.2), (0, 0.05, -0.12))
shot("2_房.png", (1.75, 2.15, 0.45), (0.86, 1.14, -0.02), 60)
person(0.0)
shot("3_一人.png", (2.6, 3.9, 1.9), (0, 0, 0.22))
clear()
for x in (-0.43, 0.43):
    person(x)
shot("4_二人.png", (2.2, 4.2, 1.9), (0, 0, 0.22))
shot("5_二人_後ろ.png", (-2.2, -4.2, 2.1), (0, 0, 0.18))
