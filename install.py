#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把「天才」skill 安装到本机已检测到的 AI 工具。

用法:
    python install.py              # 安装/更新到所有可自动安装的工具
    python install.py --check      # 只比对差异，不写入任何文件
    python install.py --only trae  # 只装某一个: workbuddy / trae / opencode / doubao

关于 DuMate：它的技能是**云端下发**的，本地手工放进去的目录会在同步时被清理
（global/data/skills 是服务端镜像；ctx 下两份索引文件同样由云端重写）。
所以 DuMate 必须走它自己的「上传技能」入口（支持 .zip/.md 或从 GitHub URL 导入），
本脚本只做检测与提示，不写入 DuMate 目录。

设计约束:
- 不做任何网络请求，只做本地文件复制与注册。
- 某个工具没装就跳过，不报错（公开仓库要在别人机器上跑得通）。
- 只写入白名单内的目标目录，目标目录名必须为「天才」，避免误删用户其他技能。
- 幂等：重复运行结果一致。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path

NAME = "天才"
SLUG = "tiancai"
HERE = Path(__file__).resolve().parent
SRC = HERE / "tiancai"
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc")

HOME = Path.home()
APPDATA = Path(os.environ.get("APPDATA", HOME))
XDD = APPDATA / "qianfan-desktop-app" / "qianfan_desk_xdg"


# ---------------------------------------------------------------- 基础工具

def manifest(root: Path) -> dict[str, str]:
    out = {}
    for p in sorted(Path(root).rglob("*")):
        if not p.is_file() or "__pycache__" in p.parts or p.suffix == ".pyc":
            continue
        out[str(p.relative_to(root)).replace("\\", "/")] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def diff(src: dict, dst: dict, allow_extra: set[str]) -> tuple[bool, str]:
    missing = sorted(set(src) - set(dst))
    wrong = sorted(k for k in src if k in dst and src[k] != dst[k])
    extra = sorted(set(dst) - set(src) - allow_extra)
    ok = not missing and not wrong and not extra
    if ok:
        return True, f"{len(dst)} 个文件一致"
    bits = []
    if missing:
        bits.append(f"缺 {missing}")
    if wrong:
        bits.append(f"不一致 {wrong}")
    if extra:
        bits.append(f"多余 {extra}")
    return False, "；".join(bits)


def version() -> str:
    v = HERE / "VERSION"
    return v.read_text(encoding="utf-8").strip() if v.is_file() else "0.0.0"


# ---------------------------------------------------------------- 目标探测
# 探测函数返回目标目录；None 表示本机没有这个工具。

def target_workbuddy() -> Path | None:
    root = HOME / ".workbuddy" / "skills"
    return root / NAME if root.is_dir() else None


def target_trae() -> Path | None:
    root = HOME / ".trae-cn" / "skills"
    return root / NAME if root.is_dir() else None


def target_opencode() -> Path | None:
    root = HOME / ".config" / "opencode" / "skills"
    return root / NAME if root.is_dir() else None


def target_doubao() -> Path | None:
    """豆包桌面版的用户技能目录。

    豆包目录结构（实测）：
      %LOCALAPPDATA%\\Doubao\\User Data\\<Profile>\\.doubao\\agent_mode\\workspace\\.user_skills\\
    其中 .skills/ 是官方技能（云端下发，勿写），.user_skills/ 是用户技能，
    由豆包的 watcher 监听并走「校验 → 上传 → SYNCED_SKILL」流程，所以本地写入有效。
    目录不存在时返回 None（没装豆包 / 没进过 Agent 模式）。
    """
    base = Path(os.environ.get("LOCALAPPDATA", HOME)) / "Doubao" / "User Data"
    if not base.is_dir():
        return None
    candidates = sorted(base.glob("*/.doubao/agent_mode/workspace/.user_skills"))
    for d in candidates:
        if d.is_dir():
            return d / NAME
    return None


TARGETS = {
    "workbuddy": ("WorkBuddy", target_workbuddy),
    "trae": ("Trae CN", target_trae),
    "opencode": ("opencode CLI", target_opencode),
    "doubao": ("豆包桌面版", target_doubao),
}


def dumate_contexts() -> list[Path]:
    """DuMate 的上下文目录列表，用于给出导入提示（不写入）。

    只挑已经装有自建技能的上下文，避免把历史遗留的空上下文也算进来。
    """
    if not XDD.is_dir():
        return []
    out = []
    for user_dir in XDD.glob("*/data/skills/user"):
        ctx = user_dir.parent.parent.parent
        if ctx.is_dir() and any(user_dir.iterdir()):
            out.append(ctx)
    return sorted(out)


# ---------------------------------------------------------------- 安装与注册

def install_copy(dest: Path, check: bool) -> tuple[bool, str]:
    if dest.name != NAME:
        raise SystemExit(f"拒绝写入非预期目录: {dest}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    src_m = manifest(SRC)

    if check:
        if not dest.is_dir():
            return False, "未安装"
        return diff(src_m, manifest(dest), {"_meta.json"})

    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(SRC, dest, ignore=IGNORE)
    return diff(src_m, manifest(dest), {"_meta.json"})


def register_trae(check: bool) -> bool:
    cfg_p = HOME / ".trae-cn" / "skill-config.json"
    if not cfg_p.is_file():
        return True
    cfg = json.loads(cfg_p.read_text(encoding="utf-8"))
    current = cfg.setdefault("managedSkills", {}).get(NAME)
    if current == "user_upload":
        print(f"[OK  ] Trae 登记已存在（managedSkills['{NAME}']）")
        return True
    if check:
        print(f"[WARN] Trae 未登记「{NAME}」（应写入 managedSkills.{NAME} = user_upload）")
        return False
    backup(cfg_p)
    cfg["managedSkills"][NAME] = "user_upload"
    write_json(cfg_p, cfg)
    print(f"[OK  ] Trae 已登记 managedSkills['{NAME}'] = user_upload")
    return json.loads(cfg_p.read_text(encoding="utf-8"))["managedSkills"].get(NAME) == "user_upload"


def backup(path: Path) -> Path:
    dst = path.with_name(f"{path.name}.bak-{time.strftime('%Y%m%d-%H%M%S')}")
    shutil.copy2(path, dst)
    return dst


def write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")


# ---------------------------------------------------------------- 主流程

def main() -> int:
    ap = argparse.ArgumentParser(description="安装「天才」skill 到本机 AI 工具")
    ap.add_argument("--check", action="store_true", help="只比对，不写入")
    ap.add_argument("--only", choices=sorted(TARGETS), help="只处理指定目标")
    args = ap.parse_args()

    if not (SRC / "SKILL.md").is_file():
        raise SystemExit(f"仓库不完整，缺少 {SRC / 'SKILL.md'}")

    print(f"源: {SRC}  v{version()}  {len(manifest(SRC))} 个文件"
          f"{'  [只比对模式]' if args.check else ''}\n")

    ok = True
    found = 0
    for key, (label, probe) in TARGETS.items():
        if args.only and key != args.only:
            continue
        dest = probe()
        if dest is None:
            print(f"[SKIP] {label}: 未检测到")
            continue
        found += 1
        good, detail = install_copy(dest, args.check)
        print(f"[{'OK  ' if good else 'ERR '}] {label} -> {dest}\n        {detail}")
        ok &= good
        if key == "trae":
            ok &= register_trae(args.check)

    for ctx in dumate_contexts():
        print(f"[MANUAL] DuMate 检测到（{ctx.name[:8]}…）：技能由云端下发，本脚本不写入。\n"
              f"         请用「上传技能」导入 dist/tiancai-dumate.zip，\n"
              f"         或发布到 GitHub 后用「URL 导入」贴仓库地址。")

    if found == 0:
        print("\n未检测到可自动安装的工具。手动方式：复制 tiancai/ 到目标工具的 skills 目录并重命名为「天才」。")
        return 1

    print("\n结论:", "全部一致" if ok else "存在差异，按上面 ERR 行复查")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
