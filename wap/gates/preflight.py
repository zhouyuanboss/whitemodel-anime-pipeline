"""提交前检查。只读本地文件，不联网、不花钱。

检查两类东西：
1. 出片包本身：帧数 17n+5、控制视频尺寸帧率、锚点顺序、文件齐全、连线完整、没有已提交的收据。
2. 规则库里带 pattern 的规则：对提示词做正则检查（例如残留 LoRA 文件名、时间段对不上切点）。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import cv2

from .. import config, rules, workflow


def _ts(sec: float) -> str:
    return f"{sec:.2f}s"


def check_package(pkg: Path) -> dict:
    pkg = Path(pkg)
    errors: list[str] = []
    warnings: list[str] = []
    meta = json.loads((pkg / "package.json").read_text(encoding="utf-8"))
    wf = json.loads((pkg / "workflow.json").read_text(encoding="utf-8"))
    prompt = (pkg / "prompt.txt").read_text(encoding="utf-8")
    n = meta["frames"]

    if n % 17 != 5:
        errors.append(f"帧数 {n} 不是 17n+5")
    files = [meta["control"]["file"]] + [r["file"] for r in meta["refs"]] + [a["file"] for a in meta["anchors"]]
    errors += [f"缺文件 {f}" for f in files if not (pkg / f).is_file()]

    cap = cv2.VideoCapture(str(pkg / meta["control"]["file"]))
    got = (int(cap.get(cv2.CAP_PROP_FRAME_COUNT)), int(cap.get(3)), int(cap.get(4)), round(cap.get(5)))
    if got != (n, *config.VIDEO_SIZE, config.FPS):
        errors.append(f"控制视频是 {got[0]} 帧 {got[1]}x{got[2]} {got[3]}fps，应为 {n} 帧 {config.VIDEO_SIZE[0]}x{config.VIDEO_SIZE[1]} {config.FPS}fps")

    if round(wf["259"]["inputs"]["value"] * config.FPS) != n or wf["902"]["inputs"]["frame_load_cap"] != n:
        errors.append("工作流里的时长或控制视频读取帧数和包的帧数不一致")
    if any(v["class_type"] == "BlockSparseAttention" for v in wf.values()):
        errors.append("ControlNet 工作流里不能有 BlockSparseAttention")

    prev, last = "265", -1
    for a in meta["anchors"]:
        g = wf.get(a["guide"], {}).get("inputs", {})
        if g.get("positive") != [prev, 0] or g.get("frame_idx") != a["frame"]:
            errors.append(f"锚点 {a['frame']} 没有按顺序串在条件链上")
        if not last < a["frame"] < n:
            errors.append(f"锚点帧号 {a['frame']} 必须递增且小于 {n}")
        prev, last = a["guide"], a["frame"]
    if wf["920"]["inputs"]["conditioning"] != [prev, 0]:
        errors.append("最后一个锚点没有接到采样器")
    try:
        extra = workflow.dangling(wf)
        if extra:
            warnings.append(f"有没被用到的节点：{sorted(extra)}")
    except ValueError as e:
        errors.append(str(e))

    if meta["anchors"] and meta["anchors"][0]["frame"] != 0:
        warnings.append("第 0 帧没有关键帧，开头画面会由模型自由发挥")
    for cut in meta.get("cuts", []):
        if cut not in {a["frame"] for a in meta["anchors"]}:
            warnings.append(f"切点 {cut} 帧没有关键帧，切过去的画面可能不像设计")
        if _ts(cut / config.FPS) not in prompt:
            warnings.append(f"提示词里没有写到切点时间 {_ts(cut / config.FPS)}")

    hits = rules.scan_text(prompt, scopes=("h3_prompt", "all_prompts"))
    errors += [f"{h['id']} {h['title']}：{h['match']}" for h in hits if h["severity"] == "error"]
    warnings += [f"{h['id']} {h['title']}：{h['match']}" for h in hits if h["severity"] != "error"]

    todo = workflow.unfilled(wf)
    if todo:
        warnings.append(f"还没填模型文件名（提交前必须填好 workflows/models.json）：{todo}")
    if (pkg / "receipt.json").exists():
        errors.append("已有提交收据，这个包已经提交过，不能重复提交（防止重复扣费）")
    return {"passed": not errors, "frames": n, "anchors": len(meta["anchors"]), "errors": errors, "warnings": warnings}


def check_prompt(text: str, scopes=("all_prompts",)) -> list[dict]:
    return rules.scan_text(text, scopes)


_TIME = re.compile(r"\[(\d+\.\d+)s\s*-\s*(\d+\.\d+)s\]")


def prompt_segments(text: str) -> list[tuple[float, float]]:
    return [(float(a), float(b)) for a, b in _TIME.findall(text)]
