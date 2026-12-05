"""运行配置。全部从环境变量或仓库根目录的 .env 读取，代码里不写任何本机路径或密钥。"""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_dotenv() -> None:
    env = ROOT / ".env"
    if not env.is_file():
        return
    for line in env.read_text(encoding="utf-8-sig").splitlines():
        key, sep, value = line.partition("=")
        if sep and key.strip() and not key.strip().startswith("#"):
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()

COMFY_URL = os.environ.get("WAP_COMFY_URL", "http://127.0.0.1:8188")
COMFY_INPUT_SUBDIR = os.environ.get("WAP_COMFY_INPUT_SUBDIR", "wap")
BLENDER = os.environ.get("WAP_BLENDER") or shutil.which("blender")
RUNNINGHUB_BASE = os.environ.get("WAP_RUNNINGHUB_BASE", "https://www.runninghub.ai")
RUNNINGHUB_WORKFLOW_ID = os.environ.get("WAP_RUNNINGHUB_WORKFLOW_ID", "")

WORKFLOWS = ROOT / "workflows"
RULES = ROOT / "rules" / "rules.json"

# H3 视频的硬约束：17n+5 帧、24fps、控制视频 1344x768
FPS = 24
VIDEO_SIZE = (1344, 768)


def ffmpeg() -> str | None:
    found = os.environ.get("WAP_FFMPEG") or shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg  # type: ignore

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def models() -> dict[str, str]:
    """模型文件名映射。复制 workflows/models.example.json 为 models.json 后按自己的文件名填写。"""
    for name in ("models.json", "models.example.json"):
        p = WORKFLOWS / name
        if p.is_file():
            return json.loads(p.read_text(encoding="utf-8"))
    return {}


def runninghub_key() -> str:
    key = os.environ.get("RUNNINGHUB_API_KEY", "")
    if not key:
        raise SystemExit("没有 RUNNINGHUB_API_KEY。把它写进仓库根目录的 .env（不要提交这个文件）。")
    return key
