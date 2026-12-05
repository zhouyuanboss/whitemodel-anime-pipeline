# 3. Shot packages and generation

## Shot description

One generated video (which may contain several hard cuts) is described by a JSON file:

```json
{
  "name": "demo_punch",
  "frames": 124,
  "control": "out/depth",
  "refs": ["refs/character.png"],
  "anchors": [
    {"frame": 0,   "image": "kf/a0.png"},
    {"frame": 50,  "image": "kf/b0.png"},
    {"frame": 100, "image": "kf/c0.png"}
  ],
  "cuts": [50, 100],
  "prompt_file": "prompt.txt",
  "seed": 1,
  "estimate_points": [41, 47]
}
```

- `frames` must be 17n+5 (5, 22, 39 … 124 … 209). If omitted, it is rounded up from the control video length.
- `anchors` are keyframe anchors. Put one at every cut (R036). Avoid extra anchors inside a shot; if you need one, derive it from the same image (R016).
- `refs`: 1–2 design images, appearance only.
- `cuts` are used to check that prompt time ranges and anchors line up.

## Prompt

Split by shot with time ranges like `[0.00s - 2.08s]` that match the cut frames (R045). Key points:

- Describe only what is visible in the frame (R042).
- With no dialogue, write `No one speaks.` and never describe off-screen speech (R043).
- Use screen left/right (R046); write fights beat by beat with cause and effect (R047); give every effect and sound a visible source (R048).
- No LoRA file names in prompts (R044 is checked automatically).

## Package, check, submit

```bash
python -m wap pack   shot.json
python -m wap check  packages/demo_punch
python -m wap submit packages/demo_punch            # checks only
python -m wap submit packages/demo_punch --confirm  # paid submission
python -m wap wait   packages/demo_punch
```

Safety design:

- Without `--confirm` nothing is uploaded or submitted.
- `receipt.json` is created exclusively before submission; while it exists, any further submission is refused.
- Failures are reported, never retried automatically; a person decides what to do next.
- Downloads are accepted only from RunningHub domains.

For RunningHub, save a workflow with MiniMax H3, Fun ControlNet and the other nodes installed, and put its ID into `WAP_RUNNINGHUB_WORKFLOW_ID` in `.env`. You can also run `workflow.json` on your own ComfyUI.

## Cost reference

In our tests, 1344×768 at 12 steps cost about 0.33–0.38 points per frame. Estimate before submitting and show it to the director together with the keyframes and blockout comparison (R041).

## Post-generation QA

```bash
python -m wap qa packages/demo_punch/demo_punch_h3.mp4 --package packages/demo_punch
```

Reports black frames, detected cuts, similarity between each anchor frame and its keyframe (low values mean a melted background or a drifting character), audio, and writes a contact sheet with one tile every 0.5 s. You still need to check faces, hands, props, text and unwanted voices frame by frame (R051, R052).
