"""出片后检查：图片炸噪、视频基本参数、黑帧、切点、锚点帧和关键帧是否对得上，并生成联系表供人看。"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import cv2
import numpy as np

from .. import config


def inspect_image(path: Path) -> dict:
    im = cv2.imread(str(path))
    if im is None:
        return {"passed": False, "errors": [f"读不到 {path}"]}
    small = cv2.resize(im, (1536, 864), interpolation=cv2.INTER_AREA).astype(np.float32)
    res = np.abs(small - cv2.medianBlur(small.astype(np.uint8), 3).astype(np.float32))
    mean, p90 = float(res.mean()), float(np.percentile(res, 90))
    errors = []
    # 经验阈值：干净的手绘图 mean 约 0.4–1.4，炸噪图 mean > 2 或 p90 > 5.5
    if mean >= 2.0 or p90 >= 5.5:
        errors.append(f"疑似高频噪点炸图（mean={mean:.2f}, p90={p90:.1f}），换种子单张重跑")
    return {"passed": not errors, "size": [im.shape[1], im.shape[0]], "noise": {"mean": round(mean, 3), "p90": round(p90, 2)}, "errors": errors}


def _sim(a: np.ndarray, b: np.ndarray) -> float:
    """低频灰度相关系数：看构图和背景大块是否一致，不看细节。"""
    g = lambda x: cv2.GaussianBlur(cv2.cvtColor(cv2.resize(x, (192, 108), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 2)  # noqa: E731
    x, y = g(a).ravel(), g(b).ravel()
    x, y = x - x.mean(), y - y.mean()
    return float((x @ y) / (np.linalg.norm(x) * np.linalg.norm(y) + 1e-6))


def inspect_video(path: Path, package: Path | None = None, sheet_every: float = 0.5) -> dict:
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        return {"passed": False, "errors": [f"打不开 {path}"]}
    frames = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        frames.append(f)
    fps = cap.get(cv2.CAP_PROP_FPS) or config.FPS
    errors, warnings = [], []
    if not frames:
        return {"passed": False, "errors": ["视频没有帧"]}

    grays = [cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (160, 90)).astype(np.float32) for f in frames]
    black = [i for i, g in enumerate(grays) if g.mean() < 3.5]
    cuts = [i for i in range(1, len(grays)) if np.abs(grays[i] - grays[i - 1]).mean() > 30]
    if black:
        warnings.append(f"{len(black)} 个黑帧，从第 {black[0]} 帧开始")

    anchors = []
    if package:
        meta = json.loads((Path(package) / "package.json").read_text(encoding="utf-8"))
        if len(frames) < meta["frames"]:
            errors.append(f"只有 {len(frames)} 帧，包里是 {meta['frames']} 帧")
        for a in meta["anchors"]:
            i = min(a["frame"], len(frames) - 1)
            s = _sim(frames[i], cv2.imread(str(Path(package) / a["file"])))
            anchors.append({"frame": a["frame"], "similarity": round(s, 3)})
            if s < 0.6:
                warnings.append(f"第 {a['frame']} 帧和关键帧差得多（相关 {s:.2f}），检查背景是否化掉、人物是否走样")
        for c in meta.get("cuts", []):
            if not any(abs(c - x) <= 2 for x in cuts):
                warnings.append(f"设计切点 {c} 附近没检测到硬切")

    audio = _audio(path)
    sheet = _sheet(frames, fps, Path(path).with_name(Path(path).stem + "_qa.jpg"), sheet_every)
    return {"passed": not errors, "frames": len(frames), "fps": round(fps, 3), "size": [frames[0].shape[1], frames[0].shape[0]],
            "cuts": cuts, "anchors": anchors, "audio": audio, "sheet": str(sheet), "errors": errors, "warnings": warnings}


def _audio(path: Path) -> dict:
    ff = config.ffmpeg()
    if not ff:
        return {"checked": False}
    p = subprocess.run([ff, "-i", str(path), "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    info = {"present": "Audio:" in p.stderr}
    for line in p.stderr.splitlines():
        for k in ("mean_volume", "max_volume"):
            if k + ":" in line:
                info[k] = line.split(k + ":")[-1].strip()
    return info


def _sheet(frames, fps, out: Path, every: float) -> Path:
    step = max(1, round(fps * every))
    tiles = []
    for i in range(0, len(frames), step):
        t = cv2.resize(frames[i], (320, 180), interpolation=cv2.INTER_AREA)
        cv2.putText(t, f"{i / fps:05.2f}s #{i}", (6, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)
        tiles.append(t)
    tiles += [np.zeros_like(tiles[0])] * (-len(tiles) % 6)
    cv2.imwrite(str(out), np.vstack([np.hstack(tiles[j:j + 6]) for j in range(0, len(tiles), 6)]), [cv2.IMWRITE_JPEG_QUALITY, 90])
    return out
