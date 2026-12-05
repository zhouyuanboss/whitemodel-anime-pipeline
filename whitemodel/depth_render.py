# -*- coding: utf-8 -*-
"""白模 → 深度控制视频的逐帧深度图。

blender -b 场景.blend --python whitemodel/depth_render.py -- 输出目录 起-止[,起-止] [选项]

选项：
  --fuse A.,B.        要融合成光滑人形的人物（物体名前缀，逗号分隔）
  --near 0.3 --far 15 深度映射范围（米），近白远黑；特写时收窄，比如 0.1 / 3
  --size 1344x768     输出尺寸，和 H3 控制视频一致
  --hide 名字前缀,...  渲染时隐藏的物体（例如挡镜头的近墙）。彩色预览也要用同样的设置

为什么要融合：白模的圆球关节、方块身体会被视频模型当成真实形状照着画。
把每个人物的部件体素化合并、再平滑，得到一个连续光滑的人形，只保留轮廓和动作。
"""
import os
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
OUT, RANGES = os.path.abspath(argv[0]), argv[1]
opt = {argv[i][2:]: argv[i + 1] for i in range(2, len(argv) - 1, 2) if argv[i].startswith("--")}
FUSE = [p for p in opt.get("fuse", "").split(",") if p]
HIDE = [p for p in opt.get("hide", "").split(",") if p]
NEAR, FAR = float(opt.get("near", 0.3)), float(opt.get("far", 15))
W, H = map(int, opt.get("size", "1344x768").split("x"))
THICKEN = float(opt.get("thicken", 1.25))  # 四肢加粗（只加粗细不改长短），避免细胳膊在深度图里断掉

os.makedirs(OUT, exist_ok=True)
frames = []
for part in RANGES.split(","):
    a, b = (part.split("-") + [part])[:2]
    frames += range(int(a), int(b) + 1)

s = bpy.context.scene
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = W, H, 100

for o in s.objects:
    if any(o.name.startswith(p) for p in HIDE):
        o.hide_render = True

for prefix in FUSE:
    parts = [o for o in s.objects if o.name.startswith(prefix) and o.type == "MESH" and not o.hide_render]
    if not parts:
        print("没有找到人物部件：", prefix)
        continue
    col = bpy.data.collections.new("fuse_" + prefix)
    for o in parts:
        if any(k in o.name for k in ("arm", "leg", "forearm", "shin", "thigh")):
            o.delta_scale = [THICKEN, THICKEN, 1.0]
        col.objects.link(o)
        o.hide_render = True
    g = bpy.data.node_groups.new("fuse_" + prefix, "GeometryNodeTree")
    g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = g.nodes, g.links
    ci = N.new("GeometryNodeCollectionInfo")
    ci.inputs["Collection"].default_value = col
    ci.transform_space = "RELATIVE"
    rz = N.new("GeometryNodeRealizeInstances")
    mv = N.new("GeometryNodeMeshToVolume")
    mv.resolution_mode = "VOXEL_SIZE"
    mv.inputs["Voxel Size"].default_value = 0.012
    mv.inputs["Interior Band Width"].default_value = 0.05
    vm = N.new("GeometryNodeVolumeToMesh")
    vm.resolution_mode = "VOXEL_SIZE"
    vm.inputs["Voxel Size"].default_value = 0.014
    vm.inputs["Threshold"].default_value = 0.1
    pos = N.new("GeometryNodeInputPosition")
    blur = N.new("GeometryNodeBlurAttribute")
    blur.data_type = "FLOAT_VECTOR"
    blur.inputs["Iterations"].default_value = 5
    sp = N.new("GeometryNodeSetPosition")
    smooth = N.new("GeometryNodeSetShadeSmooth")
    out = N.new("NodeGroupOutput")
    L.new(ci.outputs[0], rz.inputs[0])
    L.new(rz.outputs[0], mv.inputs["Mesh"])
    L.new(mv.outputs[0], vm.inputs["Volume"])
    L.new(vm.outputs[0], sp.inputs["Geometry"])
    L.new(pos.outputs[0], [i for i in blur.inputs if i.name == "Value" and i.enabled][0])
    L.new([i for i in blur.outputs if i.enabled][0], sp.inputs["Position"])
    L.new(sp.outputs[0], smooth.inputs[0])
    L.new(smooth.outputs[0], out.inputs[0])
    me = bpy.data.meshes.new("fused_" + prefix)
    ob = bpy.data.objects.new("fused_" + prefix, me)
    s.collection.objects.link(ob)
    ob.modifiers.new("fuse", "NODES").node_group = g
    print("融合", prefix, len(parts), "个部件")

# 合成：Z 深度映射到 近白远黑
s.use_nodes = True
nt = s.node_tree
nt.nodes.clear()
bpy.context.view_layer.use_pass_z = True
rl = nt.nodes.new("CompositorNodeRLayers")
mr = nt.nodes.new("CompositorNodeMapRange")
mr.use_clamp = True
mr.inputs[1].default_value, mr.inputs[2].default_value = NEAR, FAR
mr.inputs[3].default_value, mr.inputs[4].default_value = 1.0, 0.0
comp = nt.nodes.new("CompositorNodeComposite")
nt.links.new(rl.outputs["Depth"], mr.inputs[0])
nt.links.new(mr.outputs[0], comp.inputs[0])
s.view_settings.view_transform = "Raw"
s.view_settings.look = "None"
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "BW"
s.render.image_settings.color_depth = "8"

for f in frames:
    s.frame_set(f)
    s.render.filepath = os.path.join(OUT, f"{f:04d}.png")
    bpy.ops.render.render(write_still=True)
print("DEPTH_DONE", len(frames))
