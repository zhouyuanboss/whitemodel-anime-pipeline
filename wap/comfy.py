"""本地 ComfyUI 客户端：上传图片、提交工作流、等结果、下载。用于关键帧的局部编辑，不花钱。"""
from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

import requests

from . import config, workflow


def _get(path: str):
    return json.loads(urllib.request.urlopen(config.COMFY_URL + path, timeout=30).read())


def upload(path: Path, name: str | None = None) -> str:
    name = name or Path(path).name
    with open(path, "rb") as f:
        r = requests.post(config.COMFY_URL + "/upload/image", files={"image": (name, f, "image/png")},
                          data={"subfolder": config.COMFY_INPUT_SUBDIR, "overwrite": "true"}, timeout=60)
    r.raise_for_status()
    return f"{config.COMFY_INPUT_SUBDIR}/{name}"


def run(wf: dict, out: Path, timeout: float = 900) -> Path:
    """提交工作流，等第一张输出图，存到 out。out 已存在就直接返回（方便断点续跑）。"""
    out = Path(out)
    if out.exists():
        return out
    body = json.dumps({"prompt": wf, "client_id": str(uuid.uuid4())}).encode("utf-8")
    req = urllib.request.Request(config.COMFY_URL + "/prompt", data=body, headers={"Content-Type": "application/json"})
    pid = json.loads(urllib.request.urlopen(req, timeout=30).read())["prompt_id"]
    t0 = time.time()
    while True:
        h = _get(f"/history/{pid}")
        if pid in h:
            break
        if time.time() - t0 > timeout:
            raise TimeoutError(f"ComfyUI 任务 {pid} 超时")
        time.sleep(1.5)
    h = h[pid]
    if h.get("status", {}).get("status_str") != "success":
        raise RuntimeError(f"ComfyUI 任务失败：{json.dumps(h.get('status'), ensure_ascii=False)[:400]}")
    for node in h["outputs"].values():
        for im in node.get("images", []):
            q = urllib.parse.urlencode({"filename": im["filename"], "subfolder": im["subfolder"], "type": im["type"]})
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(urllib.request.urlopen(config.COMFY_URL + "/view?" + q, timeout=60).read())
            return out
    raise RuntimeError("ComfyUI 没有返回图片")


def edit(images: list[Path], prompt: str, out: Path, seed: int = 1, lora_strength: float = 0.45) -> Path:
    """Qwen 图片编辑：1–3 张输入图 + 一句话指令。第 1 张是要改的图，其余是参考。"""
    if Path(out).exists():
        return Path(out)
    names = [upload(p, f"{Path(out).stem}_in{i}{Path(p).suffix}") for i, p in enumerate(images)]
    return run(workflow.qwen_edit(names, prompt, seed, lora_strength), out)
