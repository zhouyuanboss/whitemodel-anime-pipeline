# -*- coding: utf-8 -*-
"""白模彩色预览（Workbench，很快）。用来看节奏、给关键帧当底图。

blender -b 场景.blend --python whitemodel/preview_render.py -- 输出目录 起-止 [--size 1344x768] [--hide 前缀,...]
隐藏设置必须和 depth_render.py 一致（rules R010）。
"""
import os
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
OUT, RANGE = os.path.abspath(argv[0]), argv[1]
opt = {argv[i][2:]: argv[i + 1] for i in range(2, len(argv) - 1, 2) if argv[i].startswith("--")}
W, H = map(int, opt.get("size", "1344x768").split("x"))
os.makedirs(OUT, exist_ok=True)
s = bpy.context.scene
for o in s.objects:
    if any(o.name.startswith(p) for p in opt.get("hide", "").split(",") if p):
        o.hide_render = True
s.render.engine = "BLENDER_WORKBENCH"
s.display.shading.light = "STUDIO"
s.display.shading.color_type = "OBJECT"
s.display.shading.show_shadows = True
s.display.shading.show_cavity = True
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = W, H, 100
s.render.image_settings.file_format = "JPEG"
a, b = (RANGE.split("-") + [RANGE])[:2]
for f in range(int(a), int(b) + 1):
    s.frame_set(f)
    s.render.filepath = os.path.join(OUT, f"{f:04d}.jpg")
    bpy.ops.render.render(write_still=True)
print("PREVIEW_DONE")
