# 1. Blockout and depth control video

The blockout is the core of the pipeline. It decides pacing, blocking, camera and the exact frame each action lands on. The video model only has to make it look good.

## Principles

- **One action timeline.** All characters are driven by one clock; each shot is a slice of that timeline, so actions stay continuous across cuts (R007).
- **Work inside the real scene.** One scene model per location; every camera for that location lives in it (R002, R003).
- **Real timing.** Starts and stops accelerate and decelerate. For power, go slow first and then sudden; the result happens on the contact frame (R004, R008, R009).
- **No camera moves by default.** For pressure, use an eye-level front view and get close (R011, R012).
- You may hide walls that block the camera, but preview and depth renders must use the same hide settings (R010).

## Building characters

A mannequin only needs rough proportions and joints: head, torso, upper and lower arms, hands, thighs and shins. Give all parts of one character the same name prefix (for example `A.` and `B.`); the depth renderer fuses parts by prefix into one smooth figure.

See `examples/mannequin_demo/build_scene.py`: joints are empties, parts are primitives, rotations are keyframed.

Cuts use Blender timeline markers bound to cameras, one camera per shot.

## Rendering

```bash
# Colour preview: check pacing, use as the base for keyframes
blender -b scene.blend --python whitemodel/preview_render.py -- out/preview 1-124

# Depth control video: figures fused, near = white, far = black
blender -b scene.blend --python whitemodel/depth_render.py -- out/depth 1-124 --fuse A.,B. --near 0.3 --far 15
```

- `--near/--far` set the depth range. Use 0.3–15 m for wide shots and narrow it for close-ups (for example 0.1–3 m), otherwise the image is flat grey.
- Packaging pads the length to 17n+5 frames (an H3 requirement) by repeating the last frame.
- Keep the blockout simple: clothing and props come from keyframes (R006).

## Review the blockout

Before spending money, cut the previews into a timecoded video for the director. Notes on pacing are fixed in the blockout, not in the prompt.
