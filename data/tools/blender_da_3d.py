"""Ba mẫu gờ và tảng đá cho sườn núi của màn 3D cả nước -> web/public/geo3d/vat-lieu/tang-da.bin. Tự dựng bằng mã, không lấy mô hình của ai.

  blender -b --factory-startup -P data/tools/blender_da_3d.py -- <tệp ra> [ảnh xem trước.png]

Đá vôi: khối góc cạnh, rãnh nước chảy dọc, ngấn ngang, mặt sau phẳng để cắm vào vách. Mỗi mẫu: [số đỉnh, số chỉ số, đỉnh i16 x 8 (vị trí x3, pháp tuyến x3,
độ khuất trời, 0), chỉ số u16, đệm tròn 4 byte]. Vị trí chia 30000, nằm trong khối -1..1: x quay ra ngoài vách, y ngang, z lên.
"""
import struct
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector, noise

ARGS = sys.argv[sys.argv.index("--") + 1 :]
TRIS = 340
# hạt giống, dẹt ra ngoài (x), rộng (y), số lần cắt mặt phẳng
KINDS = [(3, 0.75, 0.95, 9), (17, 0.95, 0.8, 11), (29, 0.8, 1.0, 14)]


def use_gpu(sc):
    sc.render.engine = "CYCLES"
    pr = bpy.context.preferences.addons["cycles"].preferences
    pr.compute_device_type = "OPTIX"
    pr.get_devices()
    for d in pr.devices:
        d.use = d.type == "OPTIX"
    used = [d.name for d in pr.devices if d.use]
    if not used:
        sys.exit("Không thấy GPU OPTIX, dừng để không rơi về CPU.")
    sc.cycles.device = "GPU"
    print("Thiết bị dựng:", used)


def rock(seed, deep, wide, cuts):
    rng = np.random.default_rng(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=6, radius=1)
    # Cắt bằng nhiều mặt phẳng nghiêng ít: khối đá nứt thành mặt lớn, không tròn như viên cuội.
    planes = []
    for _ in range(cuts):
        a, tilt = rng.uniform(0, 2 * np.pi), rng.uniform(-0.35, 0.5)
        planes.append((Vector((np.cos(a), np.sin(a), tilt)).normalized(), rng.uniform(0.55, 0.85)))
    planes.append((Vector((0.2, 0.1, 1)).normalized(), 0.82))
    off = Vector(rng.uniform(-50, 50, 3))
    for v in bm.verts:
        p = v.co.copy()
        for n, d in planes:
            over = p.dot(n) - d
            if over > 0:
                p -= n * over * 0.94
        out = Vector((p.x, p.y, 0)).normalized() if abs(p.x) + abs(p.y) > 1e-4 else Vector((0, 0, 1))
        flute = noise.noise(Vector((p.x * 3.2, p.y * 3.2, p.z * 0.5)) + off)
        near = noise.voronoi(Vector((p.x * 1.5, p.y * 1.5, p.z * 0.7)) + off)[0]
        crack = min(near[1] - near[0], 0.35) / 0.35
        ledge = noise.noise(Vector((p.x * 0.6, p.y * 0.6, p.z * 3.4)) + off)
        p += out * (flute * 0.05 + (crack - 1) * 0.10 + ledge * 0.07)
        p += p.normalized() * noise.fractal(p * 2.2 + off, 1.0, 2.0, 2) * 0.03
        v.co = Vector((p.x * deep, p.y * wide, p.z))
    me = bpy.data.meshes.new(f"da{seed}")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(me.name, me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    m = ob.modifiers.new("gon", "DECIMATE")
    m.ratio = TRIS / len(me.polygons)
    bpy.ops.object.modifier_apply(modifier="gon")
    # Cạnh gắt trên 44 độ giữ sắc, còn lại vuốt mịn.
    bpy.ops.object.shade_smooth_by_angle(angle=np.radians(44))
    me = ob.data
    if me.validate():
        print('đã sửa lưới hỏng')
    top = max(max(abs(c) for c in v.co) for v in me.vertices)
    for v in me.vertices:
        v.co /= top
    me.color_attributes.new("ao", "FLOAT_COLOR", "CORNER")
    return ob


def bake_ao(sc, ob):
    mat = bpy.data.materials.new("da")
    mat.use_nodes = True
    ob.data.materials.append(mat)
    ob.data.color_attributes.active_color = ob.data.color_attributes["ao"]
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type="AO", target="VERTEX_COLORS")


def pack(ob):
    me = ob.data
    ao = me.color_attributes["ao"].data
    # Trung bình độ khuất theo đỉnh; tách đỉnh ở nơi pháp tuyến khác nhau.
    total, count = np.zeros(len(me.vertices)), np.zeros(len(me.vertices))
    for lp in me.loops:
        total[lp.vertex_index] += ao[lp.index].color[0]
        count[lp.vertex_index] += 1
    dim = total / np.maximum(count, 1)
    seen, verts, index = {}, [], []
    me.calc_loop_triangles()
    for tri in me.loop_triangles:
        for li in tri.loops:
            v, n = me.loops[li].vertex_index, me.corner_normals[li].vector
            key = (v, *(round(c * 60) for c in n))
            if key not in seen:
                seen[key] = len(verts)
                verts.append([*(round(c * 30000) for c in me.vertices[v].co), *(round(c * 32767) for c in n), round(min(dim[v], 1) * 32767), 0])
            index.append(seen[key])
    b = struct.pack("<II", len(verts), len(index)) + np.array(verts, "<i2").tobytes() + np.array(index, "<u2").tobytes()
    print(f"{ob.name}: {len(verts)} đỉnh, {len(index) // 3} tam giác, độ khuất {dim.min():.2f}-{dim.max():.2f}")
    return b + b"\0" * (-len(b) % 4)


def preview(sc, obs, path):
    for i, ob in enumerate(obs):
        ob.location = (0, (i - 1) * 2.3, 0)
        ob.rotation_euler = (0, 0, 0.5 * i)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    sc.collection.objects.link(cam)
    cam.location = (8, 0, 2.2)
    cam.rotation_euler = (Vector((0, 0, 0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sun = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN"))
    sun.data.energy = 3
    sun.rotation_euler = (0.7, 0.5, 0)
    sc.collection.objects.link(sun)
    sc.camera, sc.cycles.samples = cam, 48
    sc.render.resolution_x, sc.render.resolution_y, sc.render.filepath = 1200, 480, path
    bpy.ops.render.render(write_still=True)


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
bpy.ops.preferences.addon_enable(module="cycles")
use_gpu(scene)
scene.cycles.samples = 64
scene.world = bpy.data.worlds.new("w")
rocks = [rock(*k) for k in KINDS]
data = b""
for r in rocks:
    for o in rocks:
        o.hide_render = o is not r
    bake_ao(scene, r)
    data += pack(r)
with open(ARGS[0], "wb") as f:
    f.write(data)
print("ghi", ARGS[0], len(data), "byte")
if len(ARGS) > 1:
    for o in rocks:
        o.hide_render = False
    preview(scene, rocks, ARGS[1])
