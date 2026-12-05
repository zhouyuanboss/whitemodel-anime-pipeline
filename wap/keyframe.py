"""关键帧工具。

最重要的一条经验：同一个镜头里机位不动的首尾两张关键帧，必须从同一张图"派生"——只改变化的部分，背景逐像素保持一致。
如果首尾两张分别重画，视频模型会在中途把背景"化"成另一套。
"""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from . import comfy

u8 = lambda x: np.clip(x, 0, 255).astype(np.uint8)  # noqa: E731
KEEP = "严格保持画面的机位、构图、背景每一处细节、衣服、灯光和画风完全不变。"


def derive(src: Path, out: Path, change: str, seed: int = 1, lora: float = 0.5, threshold: float = 32) -> Path:
    """从 src 派生一张只改 change 所说内容的关键帧：模型整张改，但只把真正变了的区域贴回原图。"""
    raw = Path(out).with_name(Path(out).stem + "_raw.png")
    comfy.edit([src], KEEP + change + "没有文字，没有水印。", raw, seed, lora)
    base = cv2.imread(str(src)).astype(np.float32)
    new = cv2.resize(cv2.imread(str(raw)), base.shape[1::-1], interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
    new -= np.median((new - base).reshape(-1, 3)[::50], 0)  # 抵消整体色偏
    diff = cv2.GaussianBlur(np.abs(new - base).sum(2), (0, 0), 6)
    m = cv2.morphologyEx((diff > threshold).astype(np.uint8), cv2.MORPH_OPEN, np.ones((13, 13)))
    m = cv2.dilate(cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((61, 61))), np.ones((35, 35)))
    m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 10)[..., None]
    cv2.imwrite(str(out), u8(base * (1 - m) + new * m))
    return Path(out)


def local_fix(img: Path, box: tuple[float, float, float], instruction: str, out: Path, seed: int = 1,
              lora: float = 0.45, ref: Path | None = None, threshold: float = 26) -> Path:
    """裁一块 16:9 区域放大重画再贴回。box=(左, 上, 宽)，都是 0–1 的比例。适合修手、脸、小道具。"""
    z = cv2.imread(str(img)).astype(np.float32)
    H, W = z.shape[:2]
    w = int(box[2] * W)
    h = w * 9 // 16
    x, y = min(int(box[0] * W), W - w), min(int(box[1] * H), H - h)
    crop = z[y:y + h, x:x + w]
    tmp_in = Path(out).with_name(Path(out).stem + "_crop.png")
    tmp_out = Path(out).with_name(Path(out).stem + "_crop_out.png")
    cv2.imwrite(str(tmp_in), cv2.resize(u8(crop), (1536, 864), interpolation=cv2.INTER_CUBIC))
    comfy.edit([tmp_in] + ([ref] if ref else []), "严格保持画面的构图、人物、姿势、背景、灯光和画风完全不变。只改：" + instruction, tmp_out, seed, lora)
    new = cv2.resize(cv2.imread(str(tmp_out)), (w, h), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
    d = np.abs(cv2.GaussianBlur(new, (0, 0), 3) - cv2.GaussianBlur(crop, (0, 0), 3)).sum(2)
    new -= np.median((new - crop)[d < threshold], 0)
    m = cv2.dilate((d > threshold).astype(np.uint8), np.ones((15, 15))).astype(np.float32)
    b = 30  # 只在裁切框内部生效，边缘不动
    m[:b if y else 0] = 0
    m[h - b if y + h < H else h:] = 0
    m[:, :b if x else 0] = 0
    m[:, w - b if x + w < W else w:] = 0
    m = cv2.GaussianBlur(m, (0, 0), 6)[..., None]
    z[y:y + h, x:x + w] = crop * (1 - m) + new * m
    cv2.imwrite(str(out), u8(z))
    return Path(out)


def side_by_side(images: list[Path], labels: list[str], out: Path, cols: int = 2, tile=(800, 450)) -> Path:
    """拼对照图：关键帧对白模、新脸对定稿，人眼核对比数值可靠。labels 只支持英文和数字（OpenCV 字体限制）。"""
    tiles = []
    for p, t in zip(images, labels):
        im = cv2.resize(cv2.imread(str(p)), tile, interpolation=cv2.INTER_AREA)
        cv2.rectangle(im, (0, 0), (12 + 14 * len(t), 34), (20, 20, 28), -1)
        cv2.putText(im, t, (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA)
        tiles.append(im)
    tiles += [np.zeros_like(tiles[0])] * (-len(tiles) % cols)
    cv2.imwrite(str(out), np.vstack([np.hstack(tiles[j:j + cols]) for j in range(0, len(tiles), cols)]))
    return Path(out)
