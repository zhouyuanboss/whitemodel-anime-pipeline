# Example: two mannequins, one punch

[中文](README.md) · **English** · [한국어](README.ko.md)

This example runs the first half of the pipeline without any model: build the scene → preview → depth control video → package → check.
The keyframes here are just blockout previews used as placeholders. In a real project, replace them with keyframes drawn from the blockout (see docs/en/02_keyframes.md).

```bash
cd examples/mannequin_demo
blender -b --python build_scene.py -- out/demo.blend
blender -b out/demo.blend --python ../../whitemodel/preview_render.py -- out/preview 1-124
blender -b out/demo.blend --python ../../whitemodel/depth_render.py -- out/depth 1-124 --fuse A.,B. --near 0.2 --far 6
cd ../..
python -m wap pack examples/mannequin_demo/shot.json
python -m wap check examples/mannequin_demo/packages/demo_punch
```

`check` warns that model file names are not filled in yet; that is expected. To actually generate, fill in `workflows/models.json` and `.env`, then run
`python -m wap submit <package> --confirm` (paid, once per package).
