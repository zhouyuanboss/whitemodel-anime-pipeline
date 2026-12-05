# whitemodel-anime-pipeline

[中文](README.md) · **English** · [한국어](README.ko.md)

**Direct AI animation with a 3D white-box (blockout) animation: pacing, camera and action.**

AI video models draw well but direct poorly. Given only a first frame or a few keyframes, the model decides on its own how people move, when they stop and how the camera behaves. The result is often slow pacing, actions that don't connect across cuts, and backgrounds that change halfway through a shot.

This pipeline gives directing back to people. Every shot is first animated frame by frame as a simple blockout in Blender. The blockout is rendered as a depth video that controls the video model frame by frame, while keyframes drawn from the same blockout frames lock the look of each shot.

```
Blockout (Blender) ──► depth control video ─┐
       │                                     ├─► shot package ─► checks ─► generate ─► QA ─► local finishing
       └─► preview ─► keyframes (same camera) ┘
                                    ▲
         Rule set: every director note becomes a rule that is checked automatically next time
```

## What it does

| Step | What happens | Paid? |
|---|---|---|
| Blockout | Pose mannequins inside your scene model, animate them, set cameras. One continuous action timeline drives every shot | No |
| Depth control video | Mannequins are fused into smooth figures, depth is rendered per frame, length is padded to 17n+5 frames | No |
| Keyframes | Drawn from the same blockout frame. First and last keyframes of a shot are derived from one image so the background stays pixel-identical. Local edits paste back only the changed area | Local ComfyUI, no |
| Shot package | Control video + one keyframe anchor per cut + reference images + timed prompt, assembled into a MiniMax H3 workflow | No |
| Pre-submit checks | Frame count, size, anchor order, wiring, prompt rules, duplicate-submission guard | No |
| Generation | Runs on RunningHub. Each package can be submitted only once; failures are never retried automatically | **Yes** |
| QA | Black frames, cuts, keyframe vs. anchor-frame similarity, audio, contact sheet | No |
| Local finishing | Colour matching to keyframes, speed ramp, impact flash and shake, lights switching on, high-quality encoding | No |
| Rule evolution | Each director note becomes a rule that the checks report next time | No |

## Quick start

You need Python 3.10+, Blender 4.2+ and ffmpeg. Keyframe editing needs a local ComfyUI; video generation needs a RunningHub account (optional).

```bash
git clone https://github.com/zhouyuanboss/whitemodel-anime-pipeline
cd whitemodel-anime-pipeline
pip install -r requirements.txt
cp .env.example .env                                   # fill in as needed
cp workflows/models.example.json workflows/models.json # your own model file names
```

Start with the example that needs no models at all: [examples/mannequin_demo](examples/mannequin_demo/README.en.md).

## Commands

```bash
python -m wap pack   <shot.json>          # build a shot package
python -m wap check  <package>            # pre-submit checks
python -m wap submit <package>            # checks only, nothing is uploaded
python -m wap submit <package> --confirm  # real submission (paid, once per package)
python -m wap wait   <package>            # wait and download
python -m wap qa     <video or image> [--package <package>]
python -m wap learn  --title ... --scope ... --reason ... --fix ... [--pattern REGEX]
```

## Documentation

1. [Blockout and depth control video](docs/en/01_blockout.md)
2. [Keyframes](docs/en/02_keyframes.md)
3. [Shot packages and generation](docs/en/03_generation.md)
4. [Local finishing](docs/en/04_finishing.md)
5. [Rule evolution](docs/en/05_rules.md)
6. [Rule list](docs/rules.md) (Chinese; the rule text is generated from `rules/rules.json`)

Command output and messages are in Chinese.

## What is not included

This repository contains only the process and the code. It ships no model weights, LoRAs, character designs or production material. Model names in the workflows are placeholders; get each model from its official source and follow its licence. See [THIRD_PARTY.md](THIRD_PARTY.md).

## Licence

Apache License 2.0, see [LICENSE](LICENSE).
