#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""构建分发产物到 dist/。

    python scripts/make_dist.py

产物:
    dist/tiancai-dumate.zip     根目录为「天才/」，可直接用于 DuMate 的「上传技能」
    dist/tiancai-<version>.zip  根目录为 tiancai/，通用分发（ASCII 目录名，跨平台安全）

市场打包（英文 slug + 官方 hyphen-case 校验）请用 tiancai/scripts/build_package.py。
"""
from __future__ import annotations

import shutil
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
SRC = HERE / "tiancai"
DIST = HERE / "dist"
NAME = "天才"
SLUG = "tiancai"
SKIP = {"__pycache__", "*.pyc"}


def version() -> str:
    return (HERE / "VERSION").read_text(encoding="utf-8").strip()


def files() -> list[Path]:
    out = []
    for p in sorted(SRC.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc":
            out.append(p)
    return out


def build(zip_path: Path, root_name: str) -> None:
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for p in files():
            arc = f"{root_name}/{p.relative_to(SRC).as_posix()}"
            z.write(p, arc)
    print(f"[OK  ] {zip_path.relative_to(HERE)}  {zip_path.stat().st_size:,} bytes  {len(files())} 个文件")


def main() -> int:
    if not (SRC / "SKILL.md").is_file():
        raise SystemExit(f"缺少源文件: {SRC / 'SKILL.md'}")
    DIST.mkdir(exist_ok=True)
    build(DIST / "tiancai-dumate.zip", NAME)
    build(DIST / f"{SLUG}-{version()}.zip", SLUG)

    # 自检：每个包里必须能在根目录下找到 SKILL.md
    ok = True
    for z in sorted(DIST.glob("*.zip")):
        with zipfile.ZipFile(z) as zf:
            names = zf.namelist()
        has = any(n.count("/") == 1 and n.endswith("/SKILL.md") for n in names)
        print(f"[{'OK  ' if has else 'ERR '}] {z.name}: 根目录含 SKILL.md = {has}")
        ok &= has
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
