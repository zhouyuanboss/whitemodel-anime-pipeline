"""把一段镜头打成可提交的出片包：控制视频 + 关键帧锚点 + 参考图 + 提示词 + 工作流。

镜头描述文件（JSON）示例见 examples/mannequin_demo/shot.json。
"""
from __future__ import annotations

import glob
import json
import shutil
import subprocess
from pathlib import Path

import cv2
import numpy as np

from . import config, workflow


def _frames(src: Path) -> list[np.ndarray]:
    if src.is_dir():
        files = sorted(glob.glob(str(src / "*.png")) + glob.glob(str(src / "*.jpg")))
        return [cv2.imread(f) for f in files]
    cap = cv2.VideoCapture(str(src))
    out = []
    while True:
        ok, fr = cap.read()
        if not ok:
            return out
        out.append(fr)


def encode(frames: list[np.ndarray], path: Path, size=config.VIDEO_SIZE, crf: int = 12) -> int:
    ff = config.ffmpeg()
    if not ff:
        raise SystemExit("找不到 ffmpeg：安装后加入 PATH，或在 .env 里设置 WAP_FFMPEG。")
    w, h = size
    p = subprocess.Popen([ff, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}",
                          "-r", str(config.FPS), "-i", "-", "-c:v", "libx264", "-crf", str(crf),
                          "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(path)], stdin=subprocess.PIPE)
    for f in frames:
        p.stdin.write(cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA).tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit("ffmpeg 编码失败")
    return len(frames)


def round_frames(n: int) -> int:
    """向上取到最近的 17n+5。"""
    return n + (5 - n % 17) % 17


def build(spec_path: Path, out_root: Path | None = None) -> Path:
    spec_path = Path(spec_path)
    base = spec_path.parent
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    rel = lambda p: (base / p) if not Path(p).is_absolute() else Path(p)  # noqa: E731

    ctrl = _frames(rel(spec["control"]))
    n = spec.get("frames") or round_frames(len(ctrl))
    if n % 17 != 5:
        raise SystemExit(f"frames 必须是 17n+5，当前 {n}；可以用 {round_frames(n)}")
    if len(ctrl) > n:
        raise SystemExit(f"控制视频有 {len(ctrl)} 帧，超过包的 {n} 帧")
    ctrl += [ctrl[-1]] * (n - len(ctrl))  # 尾部用最后一帧补齐

    pkg = (out_root or base / "packages") / spec["name"]
    (pkg / "inputs").mkdir(parents=True, exist_ok=True)
    encode(ctrl, pkg / "inputs" / "control.mp4")

    refs, ref_meta = [], []
    for j, r in enumerate(spec["refs"]):
        dst = pkg / "inputs" / f"ref{j + 1}.png"
        shutil.copyfile(rel(r), dst)
        refs.append(f"__LOCAL_{51 + j}__")
        ref_meta.append({"node": str(51 + j), "file": f"inputs/ref{j + 1}.png"})

    anchors, anchor_meta = [], []
    for j, a in enumerate(spec["anchors"]):
        img = cv2.imread(str(rel(a["image"])))
        if img is None:
            raise SystemExit(f"读不到关键帧 {a['image']}")
        name = f"kf{j:02d}_{a['frame']:03d}.png"
        cv2.imwrite(str(pkg / "inputs" / name), cv2.resize(img, config.VIDEO_SIZE, interpolation=cv2.INTER_AREA))
        node = str(2000 + j * 10)
        anchors.append((int(a["frame"]), f"__LOCAL_{node}__"))
        anchor_meta.append({"frame": int(a["frame"]), "node": node, "guide": str(2001 + j * 10), "file": f"inputs/{name}"})

    prompt = rel(spec["prompt_file"]).read_text(encoding="utf-8")
    wf = workflow.h3_whitemodel(prompt, n, int(spec.get("seed", 1)), anchors, refs, control="__LOCAL_902__",
                                control_strength=spec.get("control_strength", 1.0), control_end=spec.get("control_end", 0.6))
    wf = workflow.fill_models(wf, strict=False)
    workflow.save(wf, pkg / "workflow.json")
    (pkg / "prompt.txt").write_text(prompt, encoding="utf-8")
    meta = {
        "name": spec["name"], "frames": n, "size": list(config.VIDEO_SIZE), "fps": config.FPS,
        "control": {"node": "902", "file": "inputs/control.mp4"},
        "refs": ref_meta, "anchors": anchor_meta,
        "cuts": spec.get("cuts", []),
        "estimate_points": spec.get("estimate_points"),
    }
    (pkg / "package.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    return pkg
