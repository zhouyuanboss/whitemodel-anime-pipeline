# 2. Keyframes

Keyframes lock how things look: faces, clothing, props, set details. Every shot needs one at its start, pinned to the matching frame of the video.

## Drawing keyframes from the blockout

Use the blockout preview frame as the first input and keep camera, perspective, positions, sizes and poses exactly (R014). The second image supplies the character design (face and clothes only), the third the material reference. Say in the prompt what each image supplies, or the model copies the reference composition (R026).

Image editing on a local ComfyUI:

```python
from wap import comfy
comfy.edit(["blockout.png", "character.png"], "Turn the grey blockout in image 1 into an animation keyframe, keep its camera and poses exactly ...", "kf_a0.png", seed=1)
```

## First and last keyframes of a shot must be derived

This is the easiest trap. If the first and last keyframes of one shot are drawn separately, their background details differ, and the video model melts the whole background into another one within a few frames (R015, R016).

Draw one, then derive the other, changing only what moves:

```python
from wap.keyframe import derive
derive("kf_a1.png", "kf_a0.png", "Change only the man's head: he looks down at his hands, breathing hard.")
```

`derive` lets the model repaint the whole image but pastes back only the area that really changed, so the background stays pixel-identical.

## Local fixes

When a hand, face or small prop is wrong, don't redraw the whole frame (R024):

```python
from wap.keyframe import local_fix
local_fix("kf.png", (0.40, 0.55, 0.30), "Change the fingers of the left hand to ...", "kf_fixed.png")
```

`box=(left, top, width)` as fractions 0–1. A 16:9 region is cropped, enlarged, redrawn and pasted back.

For shapes the model refuses to draw (broken fingers, twisted limbs, unusual gestures), first paint colour blocks for each finger's direction on the image, then let the model refine that sketch (R022).

## Self-check before showing the director

- Faces: crop to the same head height as the approved design and compare side by side, again after every repaint (R017).
- Hands: which hand, palm or back, where the thumb is; zoom in and count fingers (R019).
- Set objects on both sides of a cut match (R018).
- Injuries, props and positions carry over between shots (R023).
- Overlay with the blockout to check positions (R027).
- Add text locally at the end, or blur it into colour blocks (R025).

`wap.keyframe.side_by_side` builds comparison sheets quickly.
