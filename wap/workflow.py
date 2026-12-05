"""读取工作流模板，填入模型文件名、提示词、关键帧锚点。"""
from __future__ import annotations

import copy
import json
import re
from pathlib import Path

from . import config

_MODEL = re.compile(r"\{\{MODEL:([a-z0-9_]+)\}\}")


def load_template(name: str) -> dict:
    return json.loads((config.WORKFLOWS / f"{name}.json").read_text(encoding="utf-8"))


def fill_models(wf: dict, models: dict[str, str] | None = None, drop_optional_lora: bool = False,
                strict: bool = True) -> dict:
    """把 {{MODEL:key}} 换成 models.json 里的文件名。可选 LoRA 留空时直接绕过该节点。

    strict=False 时没填的模型保留占位符（本地打包、检查时用），提交前必须全部填好。
    """
    models = models if models is not None else config.models()
    wf = copy.deepcopy(wf)
    for node_id, node in list(wf.items()):
        for key, value in list(node["inputs"].items()):
            if not isinstance(value, str):
                continue
            m = _MODEL.fullmatch(value)
            if not m:
                continue
            real = models.get(m.group(1), "")
            if node["class_type"] == "LoraLoaderModelOnly" and (drop_optional_lora or not real or real.startswith("<")):
                _bypass(wf, node_id)
                break
            if not real or real.startswith("<"):
                if not strict:
                    continue
                raise SystemExit(f"workflows/models.json 里没有填写 {m.group(1)}。")
            node["inputs"][key] = real
    return wf


def _bypass(wf: dict, node_id: str) -> None:
    upstream = wf[node_id]["inputs"]["model"]
    for node in wf.values():
        for k, v in node["inputs"].items():
            if v == [node_id, 0]:
                node["inputs"][k] = upstream
    del wf[node_id]


def h3_whitemodel(prompt: str, frames: int, seed: int, anchors: list[tuple[int, str]],
                  refs: list[str], control: str = "__LOCAL_902__",
                  control_strength: float = 1.0, control_end: float = 0.6) -> dict:
    """组装白模深度控制出片工作流。

    anchors: [(帧号, 图片占位名)]，每个关键帧通过 MiniMaxH3AddGuide 钉在指定帧，按顺序串在条件链上。
    refs: 1–2 张设定参考图（角色、装备），只提供外观，不提供构图。
    """
    if frames % 17 != 5:
        raise ValueError(f"帧数必须是 17n+5，当前 {frames}")
    wf = load_template("h3_whitemodel_controlnet")
    wf["263"]["inputs"]["text"] = prompt
    wf["259"]["inputs"]["value"] = frames / config.FPS
    wf["902"]["inputs"].update(video=control, frame_load_cap=frames)
    wf["903"]["inputs"].update(strength=control_strength, end_percent=control_end)
    wf["921"]["inputs"]["noise_seed"] = seed
    if not 1 <= len(refs) <= 2:
        raise ValueError("参考图 1–2 张")
    wf["51"]["inputs"]["image"] = refs[0]
    if len(refs) == 2:
        wf["52"] = {"class_type": "LoadImage", "inputs": {"image": refs[1]}, "_meta": {"title": "Reference image 2"}}
        wf["265"]["inputs"]["ref_images.ref_image_1"] = ["52", 0]
    prev = "265"
    last = -1
    for j, (frame, image) in enumerate(anchors):
        if not last < frame < frames:
            raise ValueError(f"锚点帧号必须递增且小于 {frames}：{frame}")
        last = frame
        load, guide = str(2000 + j * 10), str(2001 + j * 10)
        wf[load] = {"class_type": "LoadImage", "inputs": {"image": image}, "_meta": {"title": f"Keyframe @{frame}"}}
        wf[guide] = {"class_type": "MiniMaxH3AddGuide",
                     "inputs": {"positive": [prev, 0], "latent": ["265", 1], "vae": ["36", 0], "image": [load, 0], "frame_idx": frame}}
        prev = guide
    wf["920"]["inputs"]["conditioning"] = [prev, 0]
    return wf


def qwen_edit(images: list[str], prompt: str, seed: int, lora_strength: float = 0.45,
              size: tuple[int, int] = (1536, 864)) -> dict:
    wf = load_template(f"qwen_edit_{len(images)}img")
    for i, name in enumerate(images):
        wf[str(7 + i)]["inputs"]["image"] = name
    enc = wf["12"]["inputs"]
    enc.update(prompt=prompt, latent_width=size[0], latent_height=size[1])
    wf["14"]["inputs"]["noise_seed"] = seed
    wf["4"]["inputs"]["strength_model"] = lora_strength
    return fill_models(wf, drop_optional_lora=lora_strength <= 0)


def dangling(wf: dict) -> set[str]:
    """返回没有被任何节点引用、也不是输出节点的节点（通常说明连线断了）。"""
    used = {v[0] for n in wf.values() for v in n["inputs"].values() if isinstance(v, list) and v and isinstance(v[0], str)}
    outputs = {k for k, n in wf.items() if n["class_type"] in ("SaveImage", "VHS_VideoCombine")}
    missing = used - set(wf)
    if missing:
        raise ValueError(f"连线指向不存在的节点：{sorted(missing)}")
    return set(wf) - used - outputs


def save(wf: dict, path: Path) -> None:
    path.write_text(json.dumps(wf, ensure_ascii=False, indent=2), encoding="utf-8")


def unfilled(wf: dict) -> list[str]:
    return sorted({m for n in wf.values() for v in n["inputs"].values() if isinstance(v, str) for m in _MODEL.findall(v)})
