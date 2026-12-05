"""命令行入口：python -m wap <命令>"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import package, rules, runninghub
from .gates import postflight, preflight


def _print(obj) -> None:
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="wap", description="白模驱动的动画出片流程")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("pack", help="按镜头描述 JSON 打出片包（只在本地，不花钱）")
    p.add_argument("shot")
    p.add_argument("--out")

    p = sub.add_parser("check", help="检查出片包（只在本地，不花钱）")
    p.add_argument("package")

    p = sub.add_parser("submit", help="提交出片包到 RunningHub（付费）。不加 --confirm 只做检查")
    p.add_argument("package")
    p.add_argument("--confirm", action="store_true", help="确认花钱提交。每个包只能提交一次")

    p = sub.add_parser("wait", help="等待已提交的包出片并下载")
    p.add_argument("package")

    p = sub.add_parser("qa", help="出片后检查：图片或视频")
    p.add_argument("file")
    p.add_argument("--package", help="对应的出片包，用来核对锚点帧和切点")

    p = sub.add_parser("learn", help="把一次打回或认可沉淀成规则")
    p.add_argument("--title", required=True)
    p.add_argument("--scope", required=True, choices=rules.SCOPES)
    p.add_argument("--reason", required=True)
    p.add_argument("--fix", required=True)
    p.add_argument("--severity", default="warn", choices=("warn", "error"))
    p.add_argument("--pattern", help="可选：正则，出现在提示词里就报出来")

    sub.add_parser("rules", help="重新生成 docs/rules.md 和 AGENTS.md 里的规则清单")

    a = ap.parse_args(argv)
    if a.cmd == "pack":
        pkg = package.build(Path(a.shot), Path(a.out) if a.out else None)
        print(f"出片包：{pkg}")
        _print(preflight.check_package(pkg))
    elif a.cmd == "check":
        r = preflight.check_package(Path(a.package))
        _print(r)
        return 0 if r["passed"] else 1
    elif a.cmd == "submit":
        _print(runninghub.submit(Path(a.package), a.confirm))
    elif a.cmd == "wait":
        print(runninghub.wait(Path(a.package)))
    elif a.cmd == "qa":
        f = Path(a.file)
        r = postflight.inspect_video(f, Path(a.package) if a.package else None) if f.suffix.lower() in (".mp4", ".mov", ".webm") else postflight.inspect_image(f)
        _print(r)
        return 0 if r["passed"] else 1
    elif a.cmd == "learn":
        _print(rules.add(a.title, a.scope, a.reason, a.fix, a.severity, a.pattern))
    elif a.cmd == "rules":
        rules.render()
        print("已更新 docs/rules.md 和 AGENTS.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
