# 4. Local finishing

Anything that can be done locally should not go to the video model: it is more precise, cheaper, and never changes the picture by surprise.

```python
from wap.post import finish
```

| Function | Purpose |
|---|---|
| `color_lut(frame, keyframe)` + `apply_lut` | Video models drift in colour; pull each channel back to the keyframe |
| `speed_ramp(frames, center)` | Growing radial blur on the last frames: slow motion suddenly rushes at the camera |
| `impact(frames, hit)` | Inverted flash on the contact frame, then decaying shake, so the reaction lands on the exact frame |
| `lights_on(still, depth, times, n)` | From one lit still and a depth map, lights switch on from near to far |
| `radial_zoom_blur(frame, center, amount)` | Single-frame radial blur |
| `encode(frames, out, audio=…)` | Lanczos upscale to 1664×928, bt709 tags, optional audio track |

## Shots to make locally

- Contact moments shorter than a second (R040): the keyframes before and after contact plus `impact`.
- Still empty shots (R056): sub-pixel slow push on the keyframe plus ambience.
- Phone screens and signs with readable text: generate the base with a plain screen, add the text locally.
- Lights switching on or flickering: `lights_on`.

## Fight speed

Don't make the model render high speed; limbs stretch and warp. Generate at normal speed and create speed locally with editing, frame dropping and motion blur (R053).

## Sound

Even when told not to, video models may generate shouting. Listen to every clip, judge by the mouth shapes, and remove voices that don't belong (R052).
