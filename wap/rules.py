"""规则库：每次导演打回或认可，都沉淀成一条规则，下次自动检查。

rules/rules.json 是唯一来源；docs/rules.md 和 AGENTS.md 里的规则清单由它生成，不要手改。
"""
from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path

from . import config

SCOPES = ("whitemodel", "keyframe", "h3_prompt", "h3_workflow", "all_prompts", "image_edit", "video_post")
SCOPE_NAMES = {
    "whitemodel": "白模与机位",
    "keyframe": "关键帧",
    "h3_prompt": "出片提示词",
    "h3_workflow": "出片工作流",
    "all_prompts": "所有提示词",
    "image_edit": "图片局部编辑",
    "video_post": "本地后期",
}
BEGIN, END = "<!-- RULES:BEGIN -->", "<!-- RULES:END -->"


def load() -> dict:
    return json.loads(config.RULES.read_text(encoding="utf-8"))


def _save(data: dict) -> None:
    tmp = config.RULES.with_name(f".{config.RULES.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, config.RULES)


def scan_text(text: str, scopes=("all_prompts",)) -> list[dict]:
    hits = []
    for r in load()["rules"]:
        if r.get("pattern") and r["scope"] in scopes:
            m = re.search(r["pattern"], text)
            if m:
                hits.append({"id": r["id"], "title": r["title"], "severity": r["severity"], "match": m.group(0)[:60]})
    return hits


def add(title: str, scope: str, reason: str, fix: str, severity: str = "warn", pattern: str | None = None) -> dict:
    if scope not in SCOPES:
        raise SystemExit(f"scope 只能是 {SCOPES}")
    if pattern:
        re.compile(pattern)  # 先确认正则能用
    data = load()
    nums = [int(r["id"][1:]) for r in data["rules"]]
    rule = {"id": f"R{max(nums, default=0) + 1:03d}", "scope": scope, "severity": severity,
            "title": title, "reason": reason, "fix": fix, "added": time.strftime("%Y-%m-%d")}
    if pattern:
        rule["pattern"] = pattern
    data["rules"].append(rule)
    data["updated_at"] = rule["added"]
    _save(data)
    render()
    return rule


def render() -> None:
    data = load()
    lines = [f"# 规则清单（{len(data['rules'])} 条）", "", "由 `rules/rules.json` 生成。新增规则用 `python -m wap learn`。", ""]
    for scope in SCOPES:
        rs = [r for r in data["rules"] if r["scope"] == scope]
        if not rs:
            continue
        lines += [f"## {SCOPE_NAMES[scope]}", ""]
        for r in rs:
            mark = "**必须**" if r["severity"] == "error" else "建议"
            lines.append(f"- **{r['id']}** {mark}｜{r['title']}")
            lines.append(f"  - 为什么：{r['reason']}")
            lines.append(f"  - 怎么做：{r['fix']}")
        lines.append("")
    (config.ROOT / "docs" / "rules.md").write_text("\n".join(lines), encoding="utf-8")

    agents = config.ROOT / "AGENTS.md"
    if agents.is_file():
        text = agents.read_text(encoding="utf-8")
        brief = [BEGIN, ""] + [f"- {r['id']}（{SCOPE_NAMES[r['scope']]}）{r['title']}" for r in data["rules"] if r["severity"] == "error"] + ["", END]
        if BEGIN in text and END in text:
            text = text[: text.index(BEGIN)] + "\n".join(brief) + text[text.index(END) + len(END):]
            agents.write_text(text, encoding="utf-8")
