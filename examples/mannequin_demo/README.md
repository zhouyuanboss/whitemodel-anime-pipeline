# 示例：两个人偶的一拳

**中文** · [English](README.en.md) · [한국어](README.ko.md)

这个示例不需要任何模型，就能把流程的前半段跑通：建场景 → 预览 → 深度控制视频 → 打包 → 检查。
关键帧这里直接用白模预览图占位；真实项目里要换成按白模画出来的关键帧（见 docs/02_关键帧.md）。

```bash
cd examples/mannequin_demo
blender -b --python build_scene.py -- out/demo.blend
blender -b out/demo.blend --python ../../whitemodel/preview_render.py -- out/preview 1-124
blender -b out/demo.blend --python ../../whitemodel/depth_render.py -- out/depth 1-124 --fuse A.,B. --near 0.2 --far 6
cd ../..
python -m wap pack examples/mannequin_demo/shot.json
python -m wap check examples/mannequin_demo/packages/demo_punch
```

`check` 会提示还没填模型文件名，这是正常的。要真正出片，填好 `workflows/models.json` 和 `.env`，再运行
`python -m wap submit <包> --confirm`（付费，每个包只能提交一次）。
