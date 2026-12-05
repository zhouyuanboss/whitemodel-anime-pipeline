"""本地后期：把出片调回关键帧的颜色、放大、编码，以及几种不花钱的本地镜头效果。

这些都在本地完成，比让视频模型重新生成更可控：
- 颜色对齐：视频模型常让颜色漂移，用关键帧做目标，逐通道分位数映射拉回来。
- 突然加速：最后几帧加放射模糊，让慢镜头突然冲到镜头前。
- 撞击：接触那一帧反色闪一下，再接震动，保证"碰到的同一帧"就有反应、没有延迟。
- 编码：lanczos 放大 + 精确色彩矩阵，避免放大后发灰、偏色。
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import cv2
import numpy as np

from .. import config

u8 = lambda x: np.clip(x, 0, 255).astype(np.uint8)  # noqa: E731


def color_lut(frame: np.ndarray, target: np.ndarray, strength: float = 0.8) -> list[np.ndarray]:
    """用一帧和目标关键帧算出每个通道的查找表。strength 越小越保留原片。"""
    q = np.linspace(1, 99, 50)
    luts = []
    for c in range(3):
        x = np.maximum.accumulate(np.percentile(frame[..., c], q) + np.arange(50) * 1e-3)
        y = np.percentile(target[..., c], q)
        lut = np.interp(np.arange(256), np.r_[0, x, 256], np.r_[0, y, 255])
        lut = np.convolve(np.pad(lut, 6, "edge"), np.ones(13) / 13, "valid")  # 平滑，防止色阶断层
        luts.append(strength * lut + (1 - strength) * np.arange(256))
    return luts


def apply_lut(frame: np.ndarray, luts: list[np.ndarray], soften: float = 0.28) -> np.ndarray:
    f = np.stack([luts[c][frame[..., c]] for c in range(3)], 2).astype(np.float32)
    return u8(f * (1 - soften) + cv2.GaussianBlur(f, (0, 0), 1.0) * soften)


def radial_zoom_blur(frame: np.ndarray, center: tuple[float, float], amount: float, taps: int = 8) -> np.ndarray:
    """放射模糊。amount 0.1 左右是轻微冲刺感，0.3 以上是猛冲。center 是像素坐标。"""
    h, w = frame.shape[:2]
    cx, cy = center
    acc = np.zeros_like(frame, np.float32)
    for z in np.linspace(1.0, 1.0 + amount, taps):
        m = np.float32([[z, 0, (1 - z) * cx], [0, z, (1 - z) * cy]])
        acc += cv2.warpAffine(frame, m, (w, h), borderMode=cv2.BORDER_REPLICATE)
    return u8(acc / taps)


def speed_ramp(frames: list[np.ndarray], center, last_n: int = 7, max_amount: float = 0.32) -> list[np.ndarray]:
    """最后 last_n 帧逐帧加大放射模糊：慢镜头突然加速。"""
    out = list(frames)
    for k in range(last_n):
        i = len(frames) - last_n + k
        out[i] = radial_zoom_blur(frames[i], center, max_amount * (k + 1) / last_n)
    return out


def impact(frames: list[np.ndarray], hit: int, shake_px: float = 15, decay: float = 0.75, seed: int = 0) -> list[np.ndarray]:
    """第 hit 帧反色闪一下，之后震动逐帧衰减。"""
    rng = np.random.default_rng(seed)
    out = list(frames)
    h, w = frames[0].shape[:2]
    out[hit] = 255 - frames[hit]
    for k, i in enumerate(range(hit + 1, len(frames))):
        s = shake_px * decay ** k
        if s < 0.5:
            break
        m = np.float32([[1.03, 0, rng.normal(0, s) - 0.015 * w], [0, 1.03, rng.normal(0, s) - 0.015 * h]])
        out[i] = cv2.warpAffine(frames[i], m, (w, h), borderMode=cv2.BORDER_REPLICATE)
    return out


def lights_on(still: np.ndarray, depth: np.ndarray, times: list[tuple[int, float, float]], n: int, dark=(0.10, 0.07, 0.05)) -> list[np.ndarray]:
    """从一张亮灯画面做"灯一段段亮起"：depth 是 0–255 深度图（近白远黑），times=[(开始帧, 近, 远)] 按距离分段点亮。"""
    d = 1 - cv2.resize(depth, still.shape[1::-1]).astype(np.float32) / 255
    base = still.astype(np.float32)
    dim = base.mean(2, keepdims=True) * np.float32(dark)
    out = []
    for i in range(n):
        g = np.zeros(d.shape, np.float32)
        for start, near, far in times:
            on = 1.0 if i >= start + 3 else (0.0 if i < start else [0.5, 0.0, 0.8][i - start])  # 亮起时闪两下
            g = np.maximum(g, on * ((d >= near) & (d < far)))
        g = cv2.GaussianBlur(g, (0, 0), 25)[..., None]
        out.append(u8(base * g + dim * (1 - g)))
    return out


def encode(frames: list[np.ndarray], out: Path, size=(1664, 928), audio: Path | None = None, crf: int = 14) -> Path:
    ff = config.ffmpeg()
    if not ff:
        raise SystemExit("找不到 ffmpeg")
    h, w = frames[0].shape[:2]
    cmd = [ff, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(config.FPS), "-i", "-"]
    if audio:
        cmd += ["-i", str(audio), "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-vf", f"scale={size[0]}:{size[1]}:flags=lanczos+accurate_rnd+full_chroma_int:out_color_matrix=bt709",
            "-c:v", "libx264", "-profile:v", "high", "-crf", str(crf), "-pix_fmt", "yuv420p",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", str(out)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in frames:
        p.stdin.write(np.ascontiguousarray(f).tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit("ffmpeg 编码失败")
    return Path(out)
