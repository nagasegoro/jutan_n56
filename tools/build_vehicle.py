"""yft を作る(Blender + Sollumz)。blender -b -P tools/build_vehicle.py -- <出力フォルダ>
乗り物の本体。骨組みはバイク(2 人のり)。見た目は布の中に隠れる点だけで、絨毯は build_cloth.py の布を重ねる。車輪も見えない(6 mm の点)。原点 = 絨毯の中心の表面。"""
import importlib
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector


OUT = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
NAME = "jutan_n56"
GROUND, R, W, AXLE = -0.36, 0.23, 0.16, 0.75
SEAT_Y, SEAT_Z, SIDE = -0.12, 0.10, 0.43
SZ = next(k for k in bpy.context.preferences.addons.keys() if k.endswith("sollumz"))
mod = lambda p: importlib.import_module(SZ + "." + p)  # noqa: E731
SollumType, LODLevel = mod("sollumz_properties").SollumType, mod("lods").LODLevel
DETAIL = (LODLevel.HIGH, LODLevel.MEDIUM, LODLevel.LOW, LODLevel.VERYLOW)
bh, dh, colmats = mod("tools.blenderhelper"), mod("tools.drawablehelper"), mod("ybn.collision_materials")
shader_mod, mat_mod = mod("ydr.shader_materials"), mod("ydr.operators.materials")
try:
    create_disc = mod("tools.boundhelper").create_disc
except (ImportError, AttributeError):
    create_disc = mod("tools.meshhelper").create_disc
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)


def material(key, shader, tex):
    m = shader_mod.create_shader(shader)
    m.name = f"{NAME}_{key}"
    for n in m.node_tree.nodes:
        if hasattr(n, "texture_properties"):
            n.texture_properties.embedded = False
    for sampler, t in tex.items():
        img = bpy.data.images.get(t) or bpy.data.images.new(t, 4, 4)
        img.filepath = f"{t}.dds"
        m.node_tree.nodes[sampler].image = img
    return m


PLAIN = material("plain", "vehicle_interior2.sps", {"DiffuseSampler": "jutan_t", "SpecSampler": "jutan_s"})
TIRE = material("tire", "vehicle_tire.sps", {"DiffuseSampler": "jutan_s", "DirtSampler": "jutan_s", "BumpSampler": "blank_normal", "SpecSampler": "jutan_s"})
CM = {n: colmats.create_collision_material_from_index({m.name: i for i, m in enumerate(colmats.collisionmats)}[n]) for n in ("CAR_METAL", "DEFAULT")}


def box(name, x0, x1, y0, y1, z0, z1, mat):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)) @ Matrix.Diagonal((x1 - x0, y1 - y0, z1 - z0, 1)))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    return me


def ready(me, *mats):
    """三角形にして、材質・UV 3 つ・頂点の色(白)を付ける"""
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap 0")
    uv = [tuple(d.uv) for d in me.uv_layers[0].data]
    for k in (1, 2):
        for d, v in zip(me.uv_layers.new(name=f"UVMap {k}").data, uv):
            d.uv = v
    for d in me.color_attributes.new(name="Color 1", type="BYTE_COLOR", domain="CORNER").data:
        d.color = (1, 1, 1, 1)
    return me


BONES = [("chassis", None, (0, 0, 0), True), ("bodyshell", "chassis", (0, 0, 0), False),
         ("seat_f", "chassis", (0, SEAT_Y, SEAT_Z), False), ("seat_r", "chassis", (SIDE, SEAT_Y, SEAT_Z), False),
         ("engine", "chassis", (0, 0, 0), False), ("petroltank", "chassis", (0, 0, -0.02), False),
         ("handlebars", "chassis", (0, 0.45, 0.20), False),
         ("forks_u", "chassis", (0, AXLE, 0), False), ("forks_l", "forks_u", (0, AXLE, 0), False), ("wheel_lf", "forks_l", (0, AXLE, GROUND + R), True),
         ("swingarm", "chassis", (0, -AXLE + 0.3, -0.05), False), ("wheel_lr", "swingarm", (0, -AXLE, GROUND + R), True),
         ("chassis_dummy", "chassis", (0, 0, 0), True)]
POS = {n: Vector(q) for n, _, q, _ in BONES}
arm = bpy.data.armatures.new(f"{NAME}.skel")
frag = bh.create_blender_object(SollumType.FRAGMENT, NAME, arm)
bpy.context.view_layer.objects.active = frag
bpy.ops.object.mode_set(mode="EDIT")
for n, parent, pos, _ in BONES:
    b = arm.edit_bones.new(n)
    b.head, b.tail, b.roll = pos, (pos[0], pos[1] + 0.05, pos[2]), 0
    if parent:
        b.parent = arm.edit_bones[parent]
bpy.ops.object.mode_set(mode="OBJECT")
for n, _, _, phys in BONES:
    arm.bones[n].sollumz_use_physics = phys
    dh.set_recommended_bone_properties(arm.bones[n])
for n in ("forks_u", "forks_l"):
    flags = arm.bones[n].bone_properties.flags
    for f in {"TransX", "TransY", "TransZ", "ScaleX", "ScaleY", "ScaleZ"} - {f.name for f in flags}:
        flags.add().name = f
draw = bh.create_empty_object(SollumType.DRAWABLE, f"{NAME}.mesh")
comp = bh.create_empty_object(SollumType.BOUND_COMPOSITE, f"{NAME}.col")
draw.parent = comp.parent = frag


def add_model(name, lods, bone, wheel=False):
    me = lods[LODLevel.HIGH]
    ob = bh.create_blender_object(SollumType.DRAWABLE_MODEL, name, me)
    for lv, m in lods.items():
        ob.sz_lods.get_lod(lv).mesh = m
    ob.parent = draw
    for m in me.materials:
        mat_mod.post_create_shader_update_object(ob, m)
    if wheel:
        ob.sollumz_is_physics_child_mesh = True
        bh.add_child_of_bone_constraint(ob, frag, bone)
    else:
        for lv in lods:
            ob.sz_lods.active_lod_level = lv
            ob.vertex_groups.clear()
            ob.vertex_groups.new(name=bone).add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")
        bh.add_armature_modifier(ob, frag)
    ob.sz_lods.active_lod_level = LODLevel.HIGH


core = ready(box("core", -0.004, 0.004, -0.004, 0.004, -0.015, -0.007, PLAIN))
add_model("core", {lv: core for lv in DETAIL}, "chassis")
for w in ("wheel_lf", "wheel_lr"):
    dot = ready(box(f"{w}.child", -0.003, 0.003, -0.003, 0.003, -0.003, 0.003, TIRE))
    add_model(f"{w}.child", {lv: dot for lv in DETAIL}, w, True)


def bound(bone, me, mass, kind):
    ob = bh.create_blender_object(kind, bone + ".col", me)
    ob.parent = comp
    bh.add_child_of_bone_constraint(ob, frag, bone)
    ob.child_properties.mass = mass
    return ob


bound("chassis", box("chassis.col", -0.90, 0.90, -1.18, 1.18, -0.10, 0.0, CM["CAR_METAL"]), 160.0, SollumType.BOUND_GEOMETRY)
bound("chassis_dummy", box("chassis_dummy.col", -0.90, 0.90, -1.18, 1.18, -0.10, 0.10, CM["CAR_METAL"]), 380.0, SollumType.BOUND_BOX)
for w in ("wheel_lf", "wheel_lr"):
    me = bpy.data.meshes.new(w + ".col")
    me.materials.append(CM["DEFAULT"])
    create_disc(bound(w, me, 14.0, SollumType.BOUND_DISC).data, radius=R, length=W)

es = bpy.context.preferences.addons[SZ].preferences.export_settings
es.target_versions, es.target_formats, es.limit_to_selected, es.exclude_skeleton = {"GEN8"}, {"CWXML"}, True, False
bpy.ops.object.select_all(action="DESELECT")
frag.select_set(True)
bpy.context.view_layer.objects.active = frag
print("EXPORT", bpy.ops.sollumz.export_assets(directory=str(OUT)))
