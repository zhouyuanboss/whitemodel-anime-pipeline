# -*- coding: utf-8 -*-
"""示例场景：走廊里两个人偶，一个蓄力出拳，另一个抬掌接住。三个镜头，共 124 帧（17×7+5）。

blender -b --python examples/mannequin_demo/build_scene.py -- 输出.blend

镜头（Blender 帧号 1 起）：
  1–50   侧面全景：A 后退半步、举起双拳
  51–100 正面平视近景：A 拉拳蓄力（慢）
  101–124 侧面特写：出拳，第 111 帧碰到 B 的手掌

这只是演示白模怎么带节奏和机位。真实项目请在你自己的正式场景模型里做（见 rules R002、R003）。
"""
import math
import sys

import bpy
from mathutils import Vector

OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "mannequin_demo.blend"
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.frame_start, s.frame_end, s.render.fps = 1, 124, 24


def mesh(kind, name, size, loc=(0, 0, 0), parent=None, color=(0.7, 0.7, 0.7, 1)):
    if kind == "box":
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    elif kind == "ball":
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=loc, segments=24, ring_count=12)
    else:
        bpy.ops.mesh.primitive_cylinder_add(radius=1, depth=1, location=loc, vertices=16)
    o = bpy.context.object
    o.name = name
    o.scale = size
    o.color = color
    if parent:
        o.parent = parent
    return o


def empty(name, loc, parent=None):
    o = bpy.data.objects.new(name, None)
    s.collection.objects.link(o)
    o.location = loc
    o.parent = parent
    o.rotation_mode = "XYZ"
    return o


# 走廊：地面、两侧墙、天花板、几根柱子
mesh("box", "set.floor", (12, 4, 0.1), (1, 0, -0.05))
mesh("box", "set.wall_back", (12, 0.2, 3.2), (1, 1.8, 1.6))
mesh("box", "set.wall_front", (12, 0.2, 3.2), (1, -2.2, 1.6))
mesh("box", "set.ceiling", (12, 4, 0.1), (1, 0, 3.2))
for x in (-3, 0.6, 4.2):
    mesh("box", f"set.pillar{x}", (0.4, 0.4, 3.2), (x, 1.5, 1.6))
    mesh("box", f"set.lamp{x}", (0.8, 0.2, 0.05), (x, 0, 3.12), color=(1, 1, 0.8, 1))


def mannequin(p, x, facing, color):
    """p 是物体名前缀。facing=0 面向 +X，facing=π 面向 -X。返回关节。"""
    root = empty(p + "root", (x, 0, 0))
    root.rotation_euler.z = facing
    mesh("box", p + "pelvis", (0.16, 0.18, 0.12), (0, 0, 0.98), root, color)
    mesh("box", p + "torso", (0.13, 0.2, 0.28), (0, 0, 1.28), root, color)
    mesh("ball", p + "head", (0.1, 0.09, 0.12), (0, 0, 1.68), root, color)
    J = {}
    for side, y in (("L", 0.22), ("R", -0.22)):
        sh = empty(p + "sh" + side, (0, y, 1.48), root)
        mesh("cyl", p + "arm" + side, (0.045, 0.045, 0.3), (0, 0, -0.15), sh, color)
        el = empty(p + "el" + side, (0, 0, -0.3), sh)
        mesh("cyl", p + "forearm" + side, (0.04, 0.04, 0.28), (0, 0, -0.14), el, color)
        mesh("ball", p + "hand" + side, (0.05, 0.035, 0.06), (0, 0, -0.32), el, color)
        hip = empty(p + "hip" + side, (0, y * 0.45, 0.92), root)
        mesh("cyl", p + "thigh" + side, (0.06, 0.06, 0.45), (0, 0, -0.225), hip, color)
        kn = empty(p + "kn" + side, (0, 0, -0.45), hip)
        mesh("cyl", p + "shin" + side, (0.05, 0.05, 0.45), (0, 0, -0.225), kn, color)
        J.update({"sh" + side: sh, "el" + side: el, "hip" + side: hip, "kn" + side: kn})
    J["root"] = root
    return J


def key(obj, frame, rot=None, loc=None):
    if rot is not None:
        obj.rotation_euler = [math.radians(v) for v in rot]
        obj.keyframe_insert("rotation_euler", frame=frame)
    if loc is not None:
        obj.location = loc
        obj.keyframe_insert("location", frame=frame)


A = mannequin("A.", 0.0, 0.0, (0.75, 0.62, 0.35, 1))
B = mannequin("B.", 1.28, math.pi, (0.45, 0.45, 0.55, 1))

# 手臂：绕 Y 轴 -90° = 向前平举。肘部绕 Y 轴负方向弯
GUARD = dict(sh=(0, -55, 0), el=(0, -95, 0))
# A：后退半步举拳（1–50）→ 慢慢拉拳（51–100）→ 冲拳（101–110），111 接触
key(A["root"], 1, loc=(0.1, 0, 0))
key(A["root"], 30, loc=(-0.1, 0, 0))
key(A["root"], 100, loc=(-0.15, 0, 0))
key(A["root"], 111, loc=(0.12, 0, 0))
for side in "LR":
    key(A["sh" + side], 1, rot=(0, -5, 0))
    key(A["el" + side], 1, rot=(0, -10, 0))
    key(A["sh" + side], 40, rot=GUARD["sh"])
    key(A["el" + side], 40, rot=GUARD["el"])
key(A["sh" + "L"], 60, rot=GUARD["sh"])
key(A["el" + "L"], 60, rot=GUARD["el"])
key(A["sh" + "L"], 100, rot=(0, 35, 0))      # 拉到身后，越来越慢
key(A["el" + "L"], 100, rot=(0, -120, 0))
key(A["sh" + "L"], 111, rot=(0, -90, 0))     # 11 帧冲出去
key(A["el" + "L"], 111, rot=(0, -2, 0))
key(A["sh" + "L"], 124, rot=(0, -90, 0))
key(A["el" + "L"], 124, rot=(0, -2, 0))
for side, sign in (("L", 1), ("R", -1)):     # 后退时腿有一点前后
    key(A["hip" + side], 1, rot=(0, 0, 0))
    key(A["hip" + side], 15, rot=(0, 12 * sign, 0))
    key(A["hip" + side], 30, rot=(0, 0, 0))
    key(A["hip" + side], 105, rot=(0, -18 * sign, 0))
    key(A["kn" + side], 105, rot=(0, 15, 0))
# B：一直不动，第 109–110 帧两帧内抬起左掌，掌心对着 A
key(B["shL"], 1, rot=(0, -4, 0))
key(B["elL"], 1, rot=(0, -6, 0))
key(B["shL"], 108, rot=(0, -4, 0))
key(B["elL"], 108, rot=(0, -6, 0))
key(B["shL"], 110, rot=(0, -70, 0))
key(B["elL"], 110, rot=(0, -30, 0))
key(B["shL"], 124, rot=(0, -70, 0))
key(B["elL"], 124, rot=(0, -30, 0))
for fc in (o.animation_data.action.fcurves for o in s.objects if o.animation_data and o.animation_data.action):
    for c in fc:
        for k in c.keyframe_points:
            k.interpolation = "BEZIER"


def camera(name, loc, target, lens):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_start = 0.03
    c = bpy.data.objects.new(name, cd)
    s.collection.objects.link(c)
    c.location = loc
    c.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return c


wide = camera("cam.wide", (0.6, -2.0, 1.2), (0.6, 0, 1.05), 18)
front = camera("cam.front", (1.05, 0.22, 1.6), (-0.1, 0.12, 1.42), 26)   # 和 A 的眼睛同高，正面
close = camera("cam.close", (0.7, -0.8, 1.47), (0.7, 0, 1.47), 38)
for f, c in ((1, wide), (51, front), (101, close)):
    m = s.timeline_markers.new(c.name, frame=f)
    m.camera = c
s.camera = wide
s.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("SCENE_SAVED", OUT)
