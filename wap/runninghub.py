"""在 RunningHub 上运行出片包（付费）。

安全设计：
- 不带 --confirm 永远只做本地检查，不上传、不提交。
- 提交前先写收据锁（receipt.json，独占创建）；收据存在就拒绝再次提交，任何失败都不自动重试，避免重复扣费。
- 下载地址只接受 RunningHub 的域名。
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from urllib.parse import urlsplit

import requests

from . import config, workflow
from .gates import preflight

ALLOWED_HOSTS = ("runninghub.ai", "runninghub.cn", "xiaoyaoyou.com")  # 最后一个是其文件 CDN


class Client:
    def __init__(self) -> None:
        self.key = config.runninghub_key()
        self.base = config.RUNNINGHUB_BASE

    def post(self, path: str, body: dict) -> dict:
        r = requests.post(self.base + path, json={"apiKey": self.key, **body},
                          headers={"Authorization": "Bearer " + self.key}, timeout=(15, 120))
        r.raise_for_status()
        return r.json()

    def ok(self, resp: dict) -> dict:
        if resp.get("code") != 0:
            raise RuntimeError(f"RunningHub 返回 {resp.get('code')}：{str(resp.get('msg'))[:200]}")
        return resp["data"]

    def upload(self, path: Path) -> str:
        mime = "video/mp4" if path.suffix == ".mp4" else "image/png"
        with path.open("rb") as fh:
            r = requests.post(self.base + "/task/openapi/upload", headers={"Authorization": "Bearer " + self.key},
                              data={"apiKey": self.key, "fileType": "input"}, files={"file": (path.name, fh, mime)},
                              timeout=(15, 300), allow_redirects=False)
        r.raise_for_status()
        return self.ok(r.json())["fileName"]

    def balance(self):
        return (self.post("/uc/openapi/accountStatus", {}).get("data") or {}).get("remainPoint")


def submit(pkg: Path, confirm: bool = False) -> dict:
    pkg = Path(pkg)
    report = preflight.check_package(pkg)
    if not report["passed"]:
        raise SystemExit("检查没通过：\n" + "\n".join(report["errors"]))
    meta = json.loads((pkg / "package.json").read_text(encoding="utf-8"))
    wf = json.loads((pkg / "workflow.json").read_text(encoding="utf-8"))
    todo = workflow.unfilled(wf)
    if todo:
        raise SystemExit(f"workflows/models.json 还没填：{todo}")
    if not confirm:
        return {"dry_run": True, **report}
    wid = config.RUNNINGHUB_WORKFLOW_ID
    if not wid:
        raise SystemExit("没有设置 WAP_RUNNINGHUB_WORKFLOW_ID（你在 RunningHub 上保存的、装好 H3 节点的工作流 ID）")

    files = [(meta["control"]["node"], "video", meta["control"]["file"])]
    files += [(r["node"], "image", r["file"]) for r in meta["refs"]] + [(a["node"], "image", a["file"]) for a in meta["anchors"]]
    receipt = pkg / "receipt.json"
    rec = {"state": "locked", "time": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "workflow_sha256": hashlib.sha256((pkg / "workflow.json").read_bytes()).hexdigest()}
    with receipt.open("x", encoding="utf-8") as fh:  # 已存在会抛错：同一个包只能提交一次
        json.dump(rec, fh, ensure_ascii=False, indent=2)
        fh.flush()
        os.fsync(fh.fileno())
    c = Client()
    try:
        for node, key, f in files:
            wf[node]["inputs"][key] = c.upload(pkg / f)
        (pkg / "workflow_submitted.json").write_text(json.dumps(wf, ensure_ascii=False, indent=2), encoding="utf-8")
        data = c.ok(c.post("/task/openapi/create", {"workflowId": wid, "workflow": json.dumps(wf, ensure_ascii=False), "addMetadata": True}))
        rec.update(state="submitted", task_id=str(data["taskId"]))
    except Exception as exc:
        rec.update(state="halted_no_retry", error=type(exc).__name__)
        receipt.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
        raise SystemExit(f"提交中断，收据已保留，不会自动重试：{type(exc).__name__}") from None
    receipt.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
    return rec


def wait(pkg: Path, timeout: float = 3600) -> Path:
    pkg = Path(pkg)
    rec = json.loads((pkg / "receipt.json").read_text(encoding="utf-8"))
    out = pkg / f"{pkg.name}_h3.mp4"
    if out.exists():
        return out
    c, t0 = Client(), time.time()
    while True:
        try:
            q = c.post("/task/openapi/outputs", {"taskId": rec["task_id"]})
        except requests.RequestException:
            q = {"code": -1}
        if q.get("code") == 0:
            break
        if q.get("code") not in (-1, 804, 813) or time.time() - t0 > timeout:
            raise SystemExit(f"任务没有完成：{q.get('code')} {str(q.get('msg'))[:200]}")
        time.sleep(12)
    vids = [o for o in q["data"] if str(o.get("fileUrl", "")).lower().split("?")[0].endswith(".mp4")]
    if not vids:
        raise SystemExit("结果里没有 mp4")
    host = urlsplit(vids[0]["fileUrl"]).hostname or ""
    if not any(host == h or host.endswith("." + h) for h in ALLOWED_HOSTS):
        raise SystemExit(f"下载域名不在白名单：{host}")
    r = requests.get(vids[0]["fileUrl"], timeout=(20, 300))
    r.raise_for_status()
    out.write_bytes(r.content)
    rec.update(state="downloaded", billing={k: vids[0].get(k) for k in ("taskCostTime", "consumeCoins")})
    (pkg / "receipt.json").write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
    return out
