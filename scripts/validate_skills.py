#!/usr/bin/env python3
"""Validate all CoT Mod Agent Skills in this repository.

Checks:
  1. Skill directory discovery and YAML frontmatter (name matches dir, description present)
  2. Zero broken relative Markdown links across all .md files
  3. Python syntax (py_compile) and Node syntax (node --check) for all scripts
  4. CLI --help smoke checks for all helper scripts
  5. Unit tests for cot_pack.py (valid packaging, version check, ASI/BOM/IIFE/path/addon guards)
"""

from __future__ import annotations

import json
import os
import py_compile
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
MD_LINK_RE = re.compile(r"\[[^\]]+\]\((\./[^)#]+|\.\./[^)#]+)\)")


def fail(msg: str) -> None:
    print(f"FAIL: {msg}", file=sys.stderr)
    raise SystemExit(1)


def discover_skills() -> list[Path]:
    skills = sorted(
        p for p in ROOT.iterdir()
        if p.is_dir() and not p.name.startswith(".") and (p / "SKILL.md").is_file()
    )
    if not skills:
        fail(f"No skill directories with SKILL.md found under {ROOT}")
    return skills


def check_frontmatter(skills: list[Path]) -> None:
    for s in skills:
        sm = s / "SKILL.md"
        text = sm.read_text(encoding="utf-8")
        m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
        if not m:
            fail(f"{sm.relative_to(ROOT)}: missing YAML frontmatter")
        fm = m.group(1)
        m_name = re.search(r"^name:\s*(\S+)\s*$", fm, re.M)
        if not m_name:
            fail(f"{sm.relative_to(ROOT)}: missing 'name' field in frontmatter")
        name = m_name.group(1)
        if name != s.name:
            fail(f"{sm.relative_to(ROOT)}: frontmatter name {name!r} != dir name {s.name!r}")
        if not SKILL_NAME_RE.match(name):
            fail(f"{sm.relative_to(ROOT)}: invalid skill name {name!r}")
        if not re.search(r"^description:\s*\S", fm, re.M):
            fail(f"{sm.relative_to(ROOT)}: missing or empty 'description' field")
    print(f"  ok   YAML frontmatter ({len(skills)} skills)")


def check_markdown_links() -> None:
    md_files = sorted(
        p for p in ROOT.rglob("*.md")
        if ".git" not in p.parts and "node_modules" not in p.parts
    )
    checked = 0
    for md in md_files:
        text = md.read_text(encoding="utf-8")
        for m in MD_LINK_RE.finditer(text):
            rel = m.group(1)
            target = (md.parent / rel).resolve()
            if not target.exists():
                fail(f"Broken relative link in {md.relative_to(ROOT)}: {rel}")
            checked += 1
    print(f"  ok   Markdown relative links ({checked} links across {len(md_files)} files)")


def check_scripts() -> None:
    py_scripts = sorted(p for p in ROOT.rglob("*.py") if ".git" not in p.parts)
    for py in py_scripts:
        try:
            py_compile.compile(str(py), doraise=True)
        except py_compile.PyCompileError as exc:
            fail(f"Python syntax error in {py.relative_to(ROOT)}: {exc}")
    print(f"  ok   Python syntax ({len(py_scripts)} scripts)")

    mjs_scripts = sorted(p for p in ROOT.rglob("*.mjs") if ".git" not in p.parts)
    if mjs_scripts:
        node = shutil.which("node")
        if not node:
            fail("node is required to syntax-check .mjs scripts")
        for mjs in mjs_scripts:
            r = subprocess.run([node, "--check", str(mjs)], capture_output=True, text=True)
            if r.returncode != 0:
                fail(f"Node syntax error in {mjs.relative_to(ROOT)}: {r.stderr.strip()}")
        print(f"  ok   Node syntax ({len(mjs_scripts)} scripts)")

    # --help smoke checks
    cli_checks = [
        [sys.executable, str(ROOT / "cot-mod-dev/scripts/cot_extract.py"), "--help"],
        [sys.executable, str(ROOT / "cot-mod-dev/scripts/cot_pack.py"), "--help"],
    ]
    if shutil.which("node"):
        cli_checks.append(["node", str(ROOT / "cot-mod-testing/scripts/cot_smoke_check.mjs"), "--help"])
    for cmd in cli_checks:
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            fail(f"CLI --help failed ({cmd}): {r.stderr.strip()}")
    print(f"  ok   CLI --help checks ({len(cli_checks)} tools)")


def check_cot_pack_unit_tests() -> None:
    pack = str(ROOT / "cot-mod-dev/scripts/cot_pack.py")

    def run_pack(mod_dir: Path, *extra: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run([sys.executable, pack, str(mod_dir), *extra], capture_output=True, text=True)

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)

        # 1. Valid mod builds deterministic zip cleanly
        good = root / "good"
        (good / "src").mkdir(parents=True)
        (good / "src/mod.js").write_text(";(function () { 'use strict'; })();\n", encoding="utf-8")
        (good / "README.md").write_text("# Test Mod\n", encoding="utf-8")
        (good / "boot.json").write_text(
            json.dumps({
                "name": "Sample Mod",
                "version": "v1.2.3",
                "styleFileList": [],
                "scriptFileList": ["src/mod.js"],
                "tweeFileList": [],
                "imgFileList": [],
                "additionFile": ["README.md"],
            }),
            encoding="utf-8",
        )
        out_zip = root / "out.zip"
        r = run_pack(good, "--strict", "--expect-version", "1.2.3", "-o", str(out_zip))
        if r.returncode != 0 or not out_zip.is_file():
            fail(f"cot_pack valid mod failed: {r.stderr}")
        with zipfile.ZipFile(out_zip) as zf:
            if zf.namelist() != ["boot.json", "src/mod.js", "README.md"]:
                fail(f"Unexpected zip entries: {zf.namelist()}")

        # 2. Malformed top-level JSON fails cleanly (no traceback)
        bad_json = root / "bad_json"
        bad_json.mkdir()
        (bad_json / "boot.json").write_text("[]", encoding="utf-8")
        r = run_pack(bad_json, "--check-only")
        if r.returncode == 0 or "Traceback" in r.stderr:
            fail(f"cot_pack malformed top-level JSON handling broken: {r.stderr}")

        # 3. BOM + leading '(' / '[' triggers ASI warning
        asi = root / "asi"
        asi.mkdir()
        (asi / "a.js").write_text("\ufeff(function(){})();", encoding="utf-8")
        (asi / "b.js").write_text("[1].map(x => x);", encoding="utf-8")
        (asi / "boot.json").write_text(
            json.dumps({
                "name": "AsiTest",
                "version": "1.0.0",
                "styleFileList": [],
                "scriptFileList": ["a.js", "b.js"],
                "tweeFileList": [],
                "imgFileList": [],
                "additionFile": [],
            }),
            encoding="utf-8",
        )
        r = run_pack(asi, "--check-only", "--strict")
        if r.returncode == 0 or "starts with '('" not in r.stderr or "starts with '['" not in r.stderr:
            fail(f"cot_pack ASI check failed: {r.stderr}")

        # 4. preload missing trailing () emits warning; leading comment emits error
        pre = root / "pre"
        pre.mkdir()
        (pre / "bad_start.js").write_text("// comment\n(() => {})();", encoding="utf-8")
        (pre / "no_call.js").write_text("(() => { return 1; }", encoding="utf-8")
        (pre / "boot.json").write_text(
            json.dumps({
                "name": "PreTest",
                "version": "1.0.0",
                "styleFileList": [],
                "scriptFileList": [],
                "scriptFileList_preload": ["bad_start.js", "no_call.js"],
                "tweeFileList": [],
                "imgFileList": [],
                "additionFile": [],
            }),
            encoding="utf-8",
        )
        r = run_pack(pre, "--check-only", "--strict")
        if r.returncode == 0 or "line 1 col 1" not in r.stderr or "IIFE invocation" not in r.stderr:
            fail(f"cot_pack preload check failed: {r.stderr}")

        # 5. DoL-only addon and non-normalized paths rejected
        dol = root / "dol"
        dol.mkdir()
        (dol / "a.js").write_text(";void 0;", encoding="utf-8")
        (dol / "boot.json").write_text(
            json.dumps({
                "name": "DolTest",
                "version": "1.0.0",
                "styleFileList": [],
                "scriptFileList": ["./a.js"],
                "tweeFileList": [],
                "imgFileList": [],
                "additionFile": [],
                "dependenceInfo": [{"modName": "CheckDoLCompressorDictionaries", "version": "^1.0.0"}],
            }),
            encoding="utf-8",
        )
        r = run_pack(dol, "--check-only")
        if r.returncode == 0 or "DoL-only" not in r.stderr or "normalized" not in r.stderr:
            fail(f"cot_pack DoL/path guard failed: {r.stderr}")

        # 6. Symlink escaping mod root rejected (POSIX)
        if os.name == "posix":
            outside = root / "secret.txt"
            outside.write_text("nope", encoding="utf-8")
            sym = root / "sym"
            sym.mkdir()
            (sym / "leak.txt").symlink_to(outside)
            (sym / "boot.json").write_text(
                json.dumps({
                    "name": "SymTest",
                    "version": "1.0.0",
                    "styleFileList": [],
                    "scriptFileList": [],
                    "tweeFileList": [],
                    "imgFileList": [],
                    "additionFile": ["leak.txt"],
                }),
                encoding="utf-8",
            )
            r = run_pack(sym, "--check-only")
            if r.returncode == 0 or "symlink" not in r.stderr:
                fail(f"cot_pack symlink escape guard failed: {r.stderr}")

    print("  ok   cot_pack.py unit tests (6 suites)")


def main() -> None:
    print(f"Validating Agent Skills repository at {ROOT}")
    skills = discover_skills()
    check_frontmatter(skills)
    check_markdown_links()
    check_scripts()
    check_cot_pack_unit_tests()
    print("\nALL SKILL VALIDATIONS PASSED")


if __name__ == "__main__":
    main()
