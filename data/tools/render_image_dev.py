"""Dựng cảnh 3D cho bộ ảnh phát triển của F21 (T005). Chạy BÊN TRONG Blender, không phải bằng Python của backend.

    blender -b --factory-startup -P data/tools/render_image_dev.py -- <thư mục ra> [mã cảnh ...]

Mỗi cảnh là một dòng tham số: mực nước, số người, xuồng, hư hại, ánh sáng, góc máy. Ảnh và đáp án sinh từ cùng một dòng, nên
đáp án không do người hay mô hình nhìn ảnh mà đoán. Số người thấy được kiểm lại bằng tia chiếu từ máy ảnh: một người chỉ được đếm khi
lộ ra đủ lớn trong khung hình. Không có người thật, căn nhà thật hay ảnh chụp nào.
"""

from __future__ import annotations

import json
import math
import random
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector, noise

EAVE, RIDGE = 3.0, 4.7  # cao độ mép mái và nóc mái (m)
HALF_X, HALF_Y, OVER = 3.6, 2.6, 0.55  # nửa chiều dài, nửa chiều sâu nhà; phần mái nhô ra
SLOPE = (RIDGE - EAVE) / (HALF_Y + OVER)
WATER = {"kho": None, "goi": 0.3, "hong": 0.95, "nguc": 1.35, "mai": 3.02}


@dataclass(frozen=True)
class Scene:
    code: str
    water: str  # khóa của WATER
    roof: int = 0  # người trên mái
    wade: int = 0  # người đứng dưới đất hoặc lội nước
    boat: int = -1  # -1 không có xuồng; 0.. số người trên xuồng
    damage: str = ""  # "", "mai" (tốc mái), "tuong" (sập tường)
    light: str = "ngay"  # ngay, am, chieu, dem
    cam: tuple[float, float, float] = (2.5, -13.0, 2.6)
    look: tuple[float, float, float] = (0.0, 0.0, 2.2)
    house: bool = True
    wall: str = "vang"
    top: str = "do"
    lens: float = 30.0
    road: bool = False
    second: bool = False


SCENES = [
    Scene("th-01", "mai", roof=2, cam=(3.5, -12, 6.2), look=(0, 0, 3.6), top="do"),
    Scene("th-02", "mai", roof=3, cam=(-4, -13, 5.4), look=(0, 0, 3.7), top="xanh", light="am"),
    Scene("th-03", "mai", roof=1, cam=(5, -10, 5.2), look=(0, 0, 3.6), top="ri", light="chieu"),
    Scene("th-04", "mai", roof=0, cam=(-3, -14, 6.5), look=(0, 0, 3.4), top="do", light="am"),
    Scene("th-05", "mai", roof=0, cam=(6, -13, 7.5), look=(0, 1, 3.2), top="xanh", second=True),
    Scene("th-06", "mai", roof=4, cam=(1, -14, 6.8), look=(0, 0, 3.7), top="ri"),
    Scene("th-07", "mai", roof=2, boat=1, cam=(-5, -14, 6.0), look=(0, -1.5, 3.4), top="do", light="am"),
    Scene("th-08", "mai", roof=1, cam=(2, -11, 5.4), look=(0, 0, 3.7), top="xanh", light="dem"),
    Scene("th-09", "nguc", wade=2, cam=(3.0, -10, 2.9), look=(0, -2, 1.9), wall="xanh"),
    Scene("th-10", "nguc", wade=1, cam=(-3.5, -9.5, 2.6), look=(0, -2, 1.8), wall="trang", light="am"),
    Scene("th-11", "nguc", cam=(4, -12, 3.2), look=(0, 0, 2.2), wall="vang"),
    Scene("th-12", "nguc", roof=2, cam=(-2, -13, 4.6), look=(0, 0, 3.0), wall="trang", top="do"),
    Scene("th-13", "nguc", boat=2, cam=(3, -12, 3.6), look=(0, -3, 1.8), wall="vang", top="ri", light="am"),
    Scene("th-14", "nguc", wade=3, cam=(0, -10.5, 3.0), look=(0, -2, 1.7), wall="xanh", light="chieu"),
    Scene("th-15", "hong", wade=2, cam=(-3, -10, 2.3), look=(0, -2, 1.5), wall="vang"),
    Scene("th-16", "hong", wade=1, cam=(3, -9, 2.2), look=(0.4, -2, 1.5), wall="trang", top="xanh", light="am"),
    Scene("th-17", "hong", cam=(-4, -11, 2.6), look=(0, 0, 1.9), wall="xanh", top="ri"),
    Scene("th-18", "hong", wade=4, cam=(1, -11, 2.8), look=(0, -2, 1.5), wall="vang", light="am"),
    Scene("th-19", "hong", boat=0, cam=(4, -11, 2.9), look=(0, -2, 1.5), wall="trang", top="do"),
    Scene("th-20", "hong", wade=1, boat=1, cam=(-2, -12, 3.0), look=(0, -3, 1.5), wall="vang", top="xanh"),
    Scene("th-21", "goi", wade=1, cam=(1.5, -11.0, 2.0), look=(0, -2, 1.3), wall="vang"),
    Scene("th-22", "goi", wade=3, cam=(-2.5, -10, 2.0), look=(0, -2, 1.4), wall="trang", top="ri", light="am"),
    Scene("th-23", "goi", cam=(4, -11, 2.4), look=(0, 0, 1.8), wall="xanh", top="do", light="chieu"),
    Scene("th-24", "goi", wade=2, house=False, road=True, cam=(0.6, -9, 1.9), look=(0, 4, 1.3)),
    Scene("th-25", "kho", cam=(3, -12, 2.2), look=(0, 0, 2.0), wall="vang", top="do"),
    Scene("th-26", "kho", wade=2, cam=(-3, -10, 2.0), look=(0, -2, 1.5), wall="trang", top="xanh"),
    Scene("th-27", "kho", damage="mai", cam=(3.5, -12, 3.6), look=(0, 0, 2.3), wall="xanh", top="ri", light="am"),
    Scene("th-28", "kho", damage="tuong", wade=1, cam=(-3.5, -11, 2.6), look=(0, -0.5, 1.8), wall="vang"),
    Scene("th-29", "hong", damage="mai", cam=(3, -12, 3.8), look=(0, 0, 2.2), wall="trang", top="do", light="am"),
    Scene("th-30", "nguc", damage="tuong", roof=1, cam=(-4, -12, 4.4), look=(0, 0, 2.9), wall="vang", top="ri"),
    Scene("th-31", "hong", wade=2, cam=(2, -10, 2.4), look=(0, -2, 1.5), wall="xanh", light="dem"),
    Scene("th-32", "kho", house=False, road=True, cam=(-0.8, -10, 1.8), look=(0, 5, 1.3), light="am"),
]

WALLS = {"vang": (0.72, 0.52, 0.20), "xanh": (0.25, 0.50, 0.56), "trang": (0.70, 0.68, 0.62)}
ROOFS = {"do": (0.36, 0.075, 0.04), "xanh": (0.06, 0.19, 0.33), "ri": (0.27, 0.14, 0.075)}
SHIRTS = [(0.62, 0.05, 0.05), (0.05, 0.16, 0.50), (0.75, 0.55, 0.06), (0.08, 0.32, 0.14), (0.65, 0.65, 0.66), (0.42, 0.10, 0.36)]
LIGHTS = {  # (trời trên, trời dưới, độ sáng trời, độ sáng nắng, màu nắng, góc nắng)
    "ngay": ((0.30, 0.42, 0.58), (0.72, 0.76, 0.80), 0.95, 2.4, (1.0, 0.95, 0.86), 42),
    "am": ((0.34, 0.37, 0.41), (0.62, 0.64, 0.66), 0.95, 0.5, (0.9, 0.95, 1.0), 62),
    "chieu": ((0.20, 0.24, 0.36), (0.80, 0.52, 0.34), 0.60, 1.9, (1.0, 0.70, 0.45), 74),
    "dem": ((0.012, 0.016, 0.028), (0.035, 0.042, 0.060), 0.9, 0.0, (1.0, 1.0, 1.0), 40),
}


def material(name, color, rough=0.8, metal=0.0, bump=0.0, scale=6.0, vary=0.25, wave=None):
    """Chất liệu có vết loang và độ gồ; ``wave`` = số múi mỗi mét của mái tôn."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    coord = nt.nodes.new("ShaderNodeNewGeometry")
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = scale
    tex.inputs["Detail"].default_value = 8
    nt.links.new(coord.outputs["Position"], tex.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.32, 0.68
    ramp.color_ramp.elements[0].color = (*[c * (1 - vary) for c in color], 1)
    ramp.color_ramp.elements[1].color = (*[min(1, c * (1 + vary)) for c in color], 1)
    nt.links.new(tex.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    if bump or wave:
        node = nt.nodes.new("ShaderNodeBump")
        node.inputs["Strength"].default_value = 0.9 if wave else bump
        node.inputs["Distance"].default_value = 0.04
        source = tex.outputs["Fac"]
        if wave:
            wav = nt.nodes.new("ShaderNodeTexWave")
            wav.bands_direction = "X"
            wav.inputs["Scale"].default_value = wave
            nt.links.new(coord.outputs["Position"], wav.inputs["Vector"])
            source = wav.outputs["Fac"]
        nt.links.new(source, node.inputs["Height"])
        nt.links.new(node.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def mesh(name, verts, faces, mat=None, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata([tuple(v) for v in verts], [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    if mat:
        data.materials.append(mat)
    if smooth:
        data.polygons.foreach_set("use_smooth", [True] * len(data.polygons))
    return obj


def box(name, lo, hi, mat):
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    v = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return mesh(name, v, f, mat)


def rod(a, b, radius, mat, sides=10, name="que"):
    a, b = Vector(a), Vector(b)
    turn = (b - a).to_track_quat("Z", "Y").to_matrix()
    ring = [turn @ Vector((math.cos(t), math.sin(t), 0)) * radius for t in (2 * math.pi * k / sides for k in range(sides))]
    v = [a + r for r in ring] + [b + r for r in ring]
    f = [(k, (k + 1) % sides, sides + (k + 1) % sides, sides + k) for k in range(sides)]
    return mesh(name, v, [*f, tuple(range(sides))[::-1], tuple(range(sides, 2 * sides))], mat, True)


STAND = {
    "pelvis": (0, 0, 0.93), "chest": (0, 0, 1.24), "neck": (0, 0, 1.42), "head": (0, -0.01, 1.58),
    "hipL": (0.10, 0, 0.86), "kneeL": (0.11, -0.02, 0.47), "footL": (0.12, 0.01, 0.06), "toeL": (0.13, -0.15, 0.03),
    "hipR": (-0.10, 0, 0.86), "kneeR": (-0.11, -0.03, 0.47), "footR": (-0.12, 0.01, 0.06), "toeR": (-0.13, -0.15, 0.03),
    "shL": (0.19, 0, 1.36), "elL": (0.27, -0.02, 1.08), "haL": (0.27, -0.10, 0.84),
    "shR": (-0.19, 0, 1.36), "elR": (-0.27, -0.02, 1.08), "haR": (-0.27, -0.10, 0.84),
}  # fmt: skip
SIT = {
    "pelvis": (0, 0, 0.12), "chest": (0, -0.03, 0.44), "neck": (0, -0.05, 0.62), "head": (0, -0.07, 0.78),
    "hipL": (0.10, -0.02, 0.11), "kneeL": (0.15, -0.40, 0.26), "footL": (0.14, -0.66, -0.30), "toeL": (0.14, -0.82, -0.36),
    "hipR": (-0.10, -0.02, 0.11), "kneeR": (-0.15, -0.40, 0.26), "footR": (-0.14, -0.66, -0.30), "toeR": (-0.14, -0.82, -0.36),
    "shL": (0.19, -0.04, 0.56), "elL": (0.25, -0.20, 0.36), "haL": (0.15, -0.40, 0.34),
    "shR": (-0.19, -0.04, 0.56), "elR": (-0.25, -0.20, 0.36), "haR": (-0.15, -0.40, 0.34),
}  # fmt: skip
AFLOAT = SIT | {k: (x, y, 0.02 if k[:4] == "foot" else -0.02) for k, (x, y, _) in SIT.items() if k[:3] in ("foo", "toe")}
BONES = [("pelvis", "chest"), ("chest", "neck"), ("neck", "head")] + [
    pair for s in "LR" for pair in (
        ("pelvis", "hip" + s), ("hip" + s, "knee" + s), ("knee" + s, "foot" + s), ("foot" + s, "toe" + s),
        ("chest", "sh" + s), ("sh" + s, "el" + s), ("el" + s, "ha" + s))
]  # fmt: skip
WIDTH = {"pelvis": 0.145, "chest": 0.165, "neck": 0.055, "head": 0.105, "hip": 0.085, "knee": 0.060, "foot": 0.045,
         "toe": 0.035, "sh": 0.068, "el": 0.043, "ha": 0.040}  # fmt: skip


def person(at, pose, rnd, mats, facing=0.0, size=1.0, wave=False):
    """Một hình người: khung xương bọc da, áo, quần, tóc; đôi khi đội nón lá hoặc giơ tay vẫy."""
    joints = {k: Vector(v) for k, v in pose.items()}
    if wave:
        neck = joints["neck"]
        joints["elR"], joints["haR"] = neck + Vector((-0.32, -0.02, 0.10)), neck + Vector((-0.30, -0.04, 0.42))
    names = list(joints)
    data = bpy.data.meshes.new("nguoi")
    data.from_pydata([tuple(joints[n]) for n in names], [(names.index(a), names.index(b)) for a, b in BONES], [])
    rig = bpy.data.objects.new("nguoi-khung", data)
    bpy.context.collection.objects.link(rig)
    rig.modifiers.new("da", "SKIN")
    for i, n in enumerate(names):
        r = WIDTH[n.rstrip("LR")]
        skin = data.skin_vertices[0].data[i]
        skin.radius = (r, r * 0.72 if n in ("pelvis", "chest") else r)
        skin.use_root = n == "pelvis"
    sub = rig.modifiers.new("min", "SUBSURF")
    sub.levels = sub.render_levels = 2
    dg = bpy.context.evaluated_depsgraph_get()
    body = bpy.data.meshes.new_from_object(rig.evaluated_get(dg))
    bpy.data.objects.remove(rig)
    shirt, trousers = rnd.choice(mats["ao"]), rnd.choice(mats["quan"])
    body.materials.clear()
    for m in (mats["da"], shirt, trousers):
        body.materials.append(m)
    waist = joints["pelvis"].z + 0.03
    for poly in body.polygons:
        c, best = poly.center, (9.0, 0)
        for a, b in BONES:  # khúc xương gần nhất quyết định đó là áo, quần hay da
            p, q = joints[a], joints[b]
            u = max(0.0, min(1.0, (c - p).dot(q - p) / max(1e-9, (q - p).length_squared)))
            gap = (c - (p + u * (q - p))).length - WIDTH[a.rstrip("LR")] * (1 - u) - WIDTH[b.rstrip("LR")] * u
            part = b.rstrip("LR")
            if part in ("hip", "knee") or (part == "foot" and u < 0.55):
                kind = 2
            elif part in ("chest", "sh") or (part == "el" and u < 0.6):
                kind = 1 if part != "chest" or c.z > waist else 2
            else:
                kind = 0
            best = min(best, (gap, kind))
        poly.material_index, poly.use_smooth = best[1], True
    obj = bpy.data.objects.new("nguoi", body)
    parts = [obj]
    bpy.context.collection.objects.link(obj)
    head = joints["head"]
    if rnd.random() < 0.4:  # nón lá
        k = 24
        ring = [(0.24 * math.cos(2 * math.pi * i / k), 0.24 * math.sin(2 * math.pi * i / k), 0) for i in range(k)]
        hat = mesh("nguoi-non", [*ring, (0, 0, 0.17)], [(i, (i + 1) % k, k) for i in range(k)], mats["non"], True)
        hat.location = head + Vector((0, 0.01, 0.055))
    else:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.118, segments=20, ring_count=12)
        hat = bpy.context.object
        hat.name = "nguoi-toc"
        hat.scale, hat.location = (0.98, 0.92, 0.80), head + Vector((0, 0.045, 0.055))
        hat.data.materials.append(mats["toc"])
        hat.data.polygons.foreach_set("use_smooth", [True] * len(hat.data.polygons))
    parts.append(hat)
    place = Matrix.Translation(at) @ Matrix.Rotation(facing, 4, "Z") @ Matrix.Scale(size, 4)
    bpy.context.view_layer.update()
    for p in parts:
        p.matrix_world = place @ p.matrix_world
    return parts


def roof(mat, torn=False, z=0.0, at=(0.0, 0.0)):
    ax, ay = at
    hx, hy = HALF_X + OVER, HALF_Y + OVER
    steps = 12
    for side in (-1, 1):
        for i in range(steps):
            if torn and ((side == -1 and i in (2, 3, 4, 5, 6)) or (side == 1 and i in (4, 5))):
                continue
            x0, x1 = -hx + 2 * hx * i / steps, -hx + 2 * hx * (i + 1) / steps
            v = [
                (ax + x0, ay + side * hy, z + EAVE),
                (ax + x1, ay + side * hy, z + EAVE),
                (ax + x1, ay, z + RIDGE),
                (ax + x0, ay, z + RIDGE),
            ]
            low = [(x, y, h - 0.05) for x, y, h in v]
            mesh("mai", v + low, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (2, 6, 7, 3)], mat)
    rod((ax - hx, ay, z + RIDGE + 0.02), (ax + hx, ay, z + RIDGE + 0.02), 0.09, mat)


def house(s, mats, at=(0.0, 0.0)):
    ax, ay = at
    wall, trim = mats["tuong"], mats["vien"]
    y0, t = ay - HALF_Y, 0.15
    gone = s.damage == "tuong" and at == (0.0, 0.0)
    cuts = [(-3.6, -2.9), (-1.5, -0.55), (0.55, 1.5), (2.9, 3.6)]  # mảng tường giữa các cửa
    for k, (x0, x1) in enumerate(cuts):
        top = 0.8 if gone and k >= 2 else EAVE
        box("tuong", (ax + x0, y0, 0), (ax + x1, y0 + t, top), wall)
    if not gone:
        for x0, x1 in ((-2.9, -1.5), (1.5, 2.9)):  # dưới và trên cửa sổ
            box("tuong", (ax + x0, y0, 0), (ax + x1, y0 + t, 0.95), wall)
            box("tuong", (ax + x0, y0, 2.2), (ax + x1, y0 + t, EAVE), wall)
            box("kinh", (ax + x0, y0 + 0.06, 0.95), (ax + x1, y0 + 0.10, 2.2), mats["toi"])
            for x in (x0, (x0 + x1) / 2, x1):
                box("khung", (ax + x - 0.04, y0 - 0.03, 0.95), (ax + x + 0.04, y0 + 0.05, 2.2), trim)
            for h in (0.95, 1.6, 2.2):
                box("khung", (ax + x0, y0 - 0.03, h - 0.04), (ax + x1, y0 + 0.05, h + 0.04), trim)
        box("tuong", (ax - 0.55, y0, 2.15), (ax + 0.55, y0 + t, EAVE), wall)
    else:
        box("tuong", (ax - 2.9, y0, 0), (ax - 1.5, y0 + t, EAVE), wall)
    box("cua", (ax - 0.55, y0 + 0.05, 0), (ax + 0.55, y0 + 0.10, 2.15), mats["cua"])
    box("tuong", (ax - HALF_X, ay + HALF_Y - t, 0), (ax + HALF_X, ay + HALF_Y, EAVE), wall)
    for x in (-HALF_X, HALF_X - t):
        box("tuong", (ax + x, ay - HALF_Y, 0), (ax + x + t, ay + HALF_Y, EAVE if not (gone and x > 0) else 1.1), wall)
        if not (gone and x > 0):
            v = [
                (ax + x + d, ay + y, z)
                for d in (0, t)
                for y, z in ((-HALF_Y, EAVE), (HALF_Y, EAVE), (0, EAVE + HALF_Y * SLOPE + 0.25))
            ]
            mesh("hoi", v, [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], wall)
    box("them", (ax - HALF_X - 0.3, y0 - 1.2, 0), (ax + HALF_X + 0.3, y0, 0.14), mats["betong"])
    for x in (-3.3, -1.1, 1.1, 3.3):
        rod((ax + x, y0 - 0.45, 0), (ax + x, y0 - 0.45, EAVE), 0.08, trim)
    roof(mats["mai"], torn=s.damage == "mai" and at == (0.0, 0.0), at=at)
    if s.damage and at == (0.0, 0.0):
        rnd = random.Random(s.code)
        for _ in range(46):  # gạch vỡ, tấm tôn, cột gãy
            x, y = rnd.uniform(0, 4.4), y0 - rnd.uniform(0.1, 2.6)
            d = rnd.uniform(0.10, 0.36)
            b = box("gach", (-d, -d * 0.6, -d * 0.4), (d, d * 0.6, d * 0.4), rnd.choice([wall, mats["gach"]]))
            b.location, b.rotation_euler = (x, y, d * 0.5 + rnd.uniform(0, 0.5)), [rnd.uniform(-1, 1) for _ in range(3)]
        for _ in range(4):
            v = [(-0.9, -0.5, 0), (0.9, -0.5, 0), (0.9, 0.5, 0.05), (-0.9, 0.5, 0.05)]
            sheet = mesh("tam-ton", v, [(0, 1, 2, 3)], mats["mai"])
            sheet.location = (rnd.uniform(-0.5, 4), y0 - rnd.uniform(0.6, 2.8), rnd.uniform(0.5, 1.2))
            sheet.rotation_euler = [rnd.uniform(-0.7, 0.7) for _ in range(3)]
        for _ in range(6):
            a = Vector((rnd.uniform(-1, 3.6), y0 - rnd.uniform(0, 1.8), rnd.uniform(0, 0.4)))
            rod(a, a + Vector((rnd.uniform(-1.5, 1.5), rnd.uniform(-0.6, 0.6), rnd.uniform(0.6, 1.9))), 0.055, mats["go"])


def boat(at, mats, turn):
    """Xuồng dài 4,2 m: thân cong, lòng rỗng."""
    n, half = 16, 2.1
    outer, inner = [], []
    for i in range(n + 1):
        u = -1 + 2 * i / n
        w, rise = 0.62 * (1 - abs(u) ** 2.6) + 0.03, 0.30 * abs(u) ** 2.4
        outer += [
            (u * half, -w, 0.42 + rise),
            (u * half, -w * 0.62, 0.02 + rise * 0.8),
            (u * half, w * 0.62, 0.02 + rise * 0.8),
            (u * half, w, 0.42 + rise),
        ]
        inner += [
            (u * half * 0.97, -w * 0.9, 0.42 + rise),
            (u * half * 0.97, -w * 0.55, 0.09 + rise * 0.8),
            (u * half * 0.97, w * 0.55, 0.09 + rise * 0.8),
            (u * half * 0.97, w * 0.9, 0.42 + rise),
        ]
    f = []
    for i in range(n):
        for k in range(3):
            a = 4 * i + k
            f.append((a, a + 1, a + 5, a + 4))
            b = a + len(outer)
            f.append((b, b + 4, b + 5, b + 1))
        for k in (0, 3):
            a, b = 4 * i + k, 4 * i + k + len(outer)
            f.append((a, a + 4, b + 4, b))
    obj = mesh("xuong", outer + inner, f, mats["xuong"], True)
    obj.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(turn, 4, "Z")
    return obj


def plants(rnd, mats, water):
    """Cây chuối, cột điện, hàng cây và đồi phía sau, để cảnh có chiều sâu."""
    for x, y in ((-6.4, 1.5), (-7.2, -1.0), (6.6, 2.2), (7.6, -0.4), (-5.6, 4.0)):
        h = rnd.uniform(2.6, 4.0)
        rod((x, y, 0), (x + 0.15, y, h), 0.13, mats["than"])
        for k in range(8):
            a, length = 2 * math.pi * k / 8 + rnd.uniform(-0.3, 0.3), rnd.uniform(1.3, 2.0)
            v, f = [], []
            for i in range(7):
                u = i / 6
                px, pz = length * u, h + 0.75 * math.sin(u * 2.4) - 0.9 * u * u
                w = 0.26 * math.sin(math.pi * min(1, u * 0.92 + 0.06))
                for sgn in (-1, 1):
                    v.append(
                        (
                            x + 0.15 + px * math.cos(a) - sgn * w * math.sin(a),
                            y + px * math.sin(a) + sgn * w * math.cos(a),
                            pz - 0.05 * abs(sgn),
                        )
                    )
                if i:
                    f.append((2 * i - 2, 2 * i - 1, 2 * i + 1, 2 * i))
            mesh("la", v, f, mats["la"], True)
    for x in (-9.5, 10.5):
        rod((x, 7, 0), (x, 7, 8.2), 0.14, mats["betong"])
        rod((x - 0.8, 7, 7.6), (x + 0.8, 7, 7.6), 0.06, mats["go"])
    rod((-30, 7, 7.5), (30, 7, 7.5), 0.015, mats["toi"])
    for _ in range(46):
        x, y, r = rnd.uniform(-34, 34), rnd.uniform(13, 30), rnd.uniform(1.6, 3.4)
        bpy.ops.mesh.primitive_ico_sphere_add(radius=r, subdivisions=4, location=(x, y, r * 0.9 + rnd.uniform(0, 1.6)))
        tree = bpy.context.object
        for v in tree.data.vertices:
            v.co *= (
                1 + 0.34 * noise.noise(v.co * 1.7 / r + Vector((x, y, 0))) + 0.12 * noise.noise(v.co * 5.0 + Vector((y, x, 0)))
            )
        tree.data.materials.append(mats["tan"])
        tree.data.polygons.foreach_set("use_smooth", [True] * len(tree.data.polygons))
    v, f, nx, ny = [], [], 60, 12
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, y = -130 + 260 * i / nx, 55 + 70 * j / ny
            z = (j / ny) ** 0.8 * (15 + 13 * noise.noise(Vector((x * 0.03, y * 0.03, 3.0)))) - 1
            v.append((x, y, z))
            if i and j:
                k = j * (nx + 1) + i
                f.append((k - nx - 2, k - nx - 1, k, k - 1))
    mesh("doi", v, f, mats["doi"], True)


def build(s: Scene) -> dict:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rnd = random.Random(s.code)
    level = WATER[s.water]
    mats = {
        "tuong": material("tuong", WALLS[s.wall], 0.9, bump=0.15, scale=2.2, vary=0.30),
        "mai": material("mai", ROOFS[s.top], 0.5, metal=0.35, scale=1.2, vary=0.35, wave=2.6),
        "vien": material("vien", (0.55, 0.53, 0.48), 0.8),
        "cua": material("cua", (0.16, 0.075, 0.03), 0.6, scale=9),
        "toi": material("toi", (0.015, 0.018, 0.02), 0.15),
        "betong": material("betong", (0.30, 0.29, 0.27), 0.95, bump=0.2),
        "gach": material("gach", (0.38, 0.12, 0.06), 0.95, bump=0.3),
        "go": material("go", (0.20, 0.12, 0.06), 0.9),
        "dat": material("dat", (0.19, 0.14, 0.085), 1.0, bump=0.9, scale=1.3, vary=0.45),
        "than": material("than", (0.20, 0.22, 0.10), 0.9),
        "la": material("la", (0.09, 0.24, 0.035), 0.55, scale=3, vary=0.35),
        "tan": material("tan", (0.045, 0.115, 0.030), 0.95, bump=0.9, scale=3.5, vary=0.55),
        "doi": material("doi", (0.085, 0.14, 0.095), 1.0, scale=0.12, vary=0.35),
        "xuong": material("xuong", rnd.choice([(0.05, 0.20, 0.40), (0.28, 0.15, 0.06), (0.10, 0.32, 0.20)]), 0.5, scale=3),
        "da": material("da", (0.46, 0.26, 0.16), 0.6, vary=0.06),
        "toc": material("toc", (0.012, 0.010, 0.010), 0.5),
        "non": material("non", (0.62, 0.50, 0.28), 0.8, scale=20),
        "ao": [material(f"ao{i}", c, 0.85, scale=8, vary=0.12) for i, c in enumerate(SHIRTS)],
        "quan": [material(f"quan{i}", c, 0.9, scale=8, vary=0.12) for i, c in enumerate([(0.03, 0.035, 0.06), (0.10, 0.09, 0.08), (0.05, 0.08, 0.16)])],
        "nhua": material("nhua", (0.055, 0.055, 0.058), 0.9, bump=0.3, scale=5),
        "vach": material("vach", (0.72, 0.72, 0.70), 0.8),
    }  # fmt: skip
    v, f, n, span = [], [], 90, 70.0
    for j in range(n + 1):
        for i in range(n + 1):
            x, y = -span / 2 + span * i / n, -22 + span * j / n
            v.append((x, y, 0.05 * noise.noise(Vector((x * 0.5, y * 0.5, 0))) - 0.02))
            if i and j:
                k = j * (n + 1) + i
                f.append((k - n - 2, k - n - 1, k, k - 1))
    mesh("dat", v, f, mats["dat"], True)
    if s.road:
        box("duong", (-2.6, -25, -0.1), (2.6, 46, 0.07), mats["nhua"])
        for k in range(18):
            box("vach", (-0.07, -24 + k * 4, 0.06), (0.07, -22 + k * 4, 0.085), mats["vach"])
    plants(rnd, mats, level)
    if s.house:
        house(s, mats)
    if s.second:
        house(s, mats, at=(9.5, 7.0))
    if level is not None:
        wet = material("nuoc", (0.235, 0.155, 0.080), 0.10, bump=0.22, scale=1.6, vary=0.12)
        sheet = mesh("nuoc", [(-70, -26, level), (70, -26, level), (70, 56, level), (-70, 56, level)], [(0, 1, 2, 3)], wet)
        sheet.data.update()
    people: list[tuple[list, bool]] = []
    spots = rnd.sample([-2.6, -1.5, -0.4, 0.7, 1.8, 2.8], s.roof)
    for k, x in enumerate(sorted(spots)):
        y = -rnd.uniform(0.35, 1.25)
        z = RIDGE + y * SLOPE
        people.append(
            (
                person((x, y, z), SIT, rnd, mats, rnd.uniform(-0.5, 0.5), rnd.choice([1, 1, 0.94]), wave=k == 0 and s.roof > 1),
                True,
            )
        )
    lanes = rnd.sample([-2.1, -1.0, 0.1, 1.2, 2.3], s.wade)
    for k, x in enumerate(sorted(lanes)):
        y = -rnd.uniform(4.1, 5.4) if not s.road else rnd.uniform(-1, 3)
        people.append(
            (
                person(
                    (x, y, 0.02),
                    STAND,
                    rnd,
                    mats,
                    rnd.uniform(-0.6, 0.6),
                    rnd.choice([1, 1.03, 0.97]),
                    wave=k == 0 and s.wade > 1,
                ),
                False,
            )
        )
    if s.boat >= 0:
        base = (level or 0.0) - 0.16
        at, turn = Vector((1.2, -5.4, base)), rnd.uniform(-0.35, 0.35)
        boat(at, mats, turn)
        for k in range(s.boat):
            seat = at + Matrix.Rotation(turn, 3, "Z") @ Vector((-0.9 + 1.5 * k, 0.05, 0.30))
            people.append((person(seat, AFLOAT, rnd, mats, turn + math.pi / 2 + rnd.uniform(-0.1, 0.1)), False))

    top, low, power, sun_power, sun_color, tilt = LIGHTS[s.light]
    world = bpy.data.worlds.new("troi")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = next(nd for nd in nt.nodes if nd.type == "BACKGROUND")
    bg.inputs["Strength"].default_value = power
    coord, sep, ramp = (
        nt.nodes.new("ShaderNodeTexCoord"),
        nt.nodes.new("ShaderNodeSeparateXYZ"),
        nt.nodes.new("ShaderNodeValToRGB"),
    )
    cloud, mix = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMath")
    cloud.inputs["Scale"].default_value, cloud.inputs["Detail"].default_value = 2.6, 9
    mix.operation = "MULTIPLY_ADD"
    mix.inputs[1].default_value = 0.55
    nt.links.new(coord.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(coord.outputs["Generated"], cloud.inputs["Vector"])
    nt.links.new(cloud.outputs["Fac"], mix.inputs[0])
    nt.links.new(sep.outputs["Z"], mix.inputs[2])
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.22, 0.72
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*low, 1), (*top, 1)
    nt.links.new(mix.outputs["Value"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    sun = bpy.data.objects.new("nang", bpy.data.lights.new("nang", "SUN"))
    sun.data.energy, sun.data.color, sun.data.angle = sun_power, sun_color, 0.03 if s.light != "am" else 0.6
    sun.rotation_euler = (math.radians(tilt), 0, math.radians(rnd.uniform(-50, 50)))
    bpy.context.collection.objects.link(sun)

    cam = bpy.data.objects.new("may", bpy.data.cameras.new("may"))
    cam.data.lens = s.lens
    bpy.context.collection.objects.link(cam)
    cam.location = s.cam
    aim = Vector(s.look) - Vector(s.cam)
    cam.rotation_euler = aim.to_track_quat("-Z", "Y").to_euler()
    cam.rotation_euler.rotate_axis("Z", math.radians(rnd.uniform(-2.5, 2.5)))  # cầm điện thoại không thẳng
    scene = bpy.context.scene
    scene.camera = cam
    if s.light == "dem":  # đèn pin của người chụp
        lamp = bpy.data.objects.new("den", bpy.data.lights.new("den", "SPOT"))
        lamp.data.energy, lamp.data.spot_size, lamp.data.spot_blend = 2600, math.radians(52), 0.6
        lamp.location = Vector(s.cam) + Vector((0.2, 0, 0.15))
        lamp.rotation_euler = cam.rotation_euler
        bpy.context.collection.objects.link(lamp)
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1280, 960, 100
    bpy.context.view_layer.update()

    dg = bpy.context.evaluated_depsgraph_get()
    seen, on_roof, shares = 0, 0, []
    for parts, up in people:
        mine, total, free, ys = {p.name for p in parts}, 0, 0, []
        for p in parts:
            step = max(1, len(p.data.vertices) // 120)
            for vert in list(p.data.vertices)[::step]:
                w = p.matrix_world @ vert.co
                total += 1
                uv = world_to_camera_view(scene, cam, w)
                if not (0 <= uv.x <= 1 and 0 <= uv.y <= 1 and uv.z > 0):
                    continue
                hit, _, _, _, obj, _ = scene.ray_cast(dg, cam.location, (w - cam.location).normalized())
                if hit and obj.name in mine:
                    free += 1
                    ys.append(uv.y)
        tall = (max(ys) - min(ys)) if ys else 0
        visible = free / total >= 0.15 and tall >= 0.03
        shares.append([round(free / total, 2), round(tall, 3)])
        seen += visible
        on_roof += visible and up
    return {"planned": len(people), "people_visible": seen, "on_roof": on_roof, "shares": shares, **asdict(s)}


def render(path: Path) -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            for d in prefs.devices:
                d.use = d.type == kind
            scene.cycles.device = "GPU"
            break
        except TypeError:
            continue
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.seed = 64, True, 7
    scene.view_settings.view_transform = "AgX"
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def main() -> None:
    args = sys.argv[sys.argv.index("--") + 1 :]
    out, only = Path(args[0]), set(args[1:])
    out.mkdir(parents=True, exist_ok=True)
    for s in SCENES:
        if only and s.code not in only:
            continue
        truth = build(s)
        render(out / f"{s.code}.png")
        (out / f"{s.code}.json").write_text(json.dumps(truth, ensure_ascii=False, indent=1), encoding="utf-8")
        print("XONG", s.code, truth["planned"], truth["people_visible"], truth["on_roof"], truth["shares"], flush=True)


main()
