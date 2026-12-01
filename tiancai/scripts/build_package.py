#!/usr/bin/env python3
"""为「天才」skill 生成可打包的英文名副本。

背景：运行时 frontmatter 的 name 是中文「天才」（WorkBuddy 技能列表按 name 显示），
而官方 quick_validate.py / package_skill.py 只接受 hyphen-case。本脚本不改动运行时
skill，而是复制一份到临时目录、把 name 改写为 tiancai、按官方同名规则校验后打包。

用法:
    python scripts/build_package.py [--out dist]
"""
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
PACKAGE_NAME = "tiancai"


def validate(skill_md: Path):
    """与官方 quick_validate.py 的判据保持一致。"""
    if not skill_md.exists():
        return False, "SKILL.md not found"
    text = skill_md.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---", text, re.S)
    if not m:
        return False, "No YAML frontmatter found"
    fm = m.group(1)
    name = re.search(r"^name:\s*(.+)$", fm, re.M)
    desc = re.search(r"^description:\s*(.+)$", fm, re.M)
    if not name or not desc:
        return False, "Missing 'name' or 'description' in frontmatter"
    n = name.group(1).strip()
    if not re.match(r"^[a-z0-9-]+$", n):
        return False, f"Name '{n}' should be hyphen-case"
    if n.startswith("-") or n.endswith("-") or "--" in n:
        return False, "Name has bad hyphen placement"
    if "<" in desc.group(1) or ">" in desc.group(1):
        return False, "Description cannot contain angle brackets"
    return True, "Skill is valid!"


def main():
    out = Path.cwd() / "dist"
    args = sys.argv[1:]
    if "--out" in args:
        i = args.index("--out")
        out = Path(args[i + 1]).resolve()
    out.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        dst = Path(tmp) / PACKAGE_NAME
        shutil.copytree(
            SKILL_DIR,
            dst,
            ignore=shutil.ignore_patterns("dist", "__pycache__", "*.zip", "*.pyc"),
        )
        sm = dst / "SKILL.md"
        text = sm.read_text(encoding="utf-8")
        text = re.sub(r"^name:\s*.+$", f"name: {PACKAGE_NAME}", text, count=1, flags=re.M)
        sm.write_text(text, encoding="utf-8")

        ok, msg = validate(sm)
        print(("[OK]  " if ok else "[ERR] ") + msg)
        if not ok:
            return 1

        zip_path = out / f"{PACKAGE_NAME}.zip"
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(dst.rglob("*")):
                if f.is_file():
                    z.write(f, f.relative_to(dst.parent))
        print(f"[OK]  {zip_path}  ({zip_path.stat().st_size} bytes)")
        with zipfile.ZipFile(zip_path) as z:
            for n in z.namelist():
                print("      ", n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
