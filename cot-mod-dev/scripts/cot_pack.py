#!/usr/bin/env python3
"""Validate boot.json + mod files and build a deterministic sugarcube-2-ModLoader zip."""

from __future__ import annotations

import argparse
import json
import posixpath
import re
import sys
import zipfile
from pathlib import Path

REQUIRED_LIST_KEYS = (
    "styleFileList",
    "scriptFileList",
    "tweeFileList",
    "imgFileList",
    "additionFile",
)
OPTIONAL_LIST_KEYS = (
    "scriptFileList_inject_early",
    "scriptFileList_earlyload",
    "scriptFileList_preload",
    "additionBinaryFile",
)
ALL_FILE_LIST_KEYS = REQUIRED_LIST_KEYS + OPTIONAL_LIST_KEYS
VERSION_RE = re.compile(r"^[0-9A-Za-z][0-9A-Za-z.+-]*$")
FIXED_ZIP_TIME = (2020, 1, 1, 0, 0, 0)
IMAGE_LOADER_NAMES = {
    "ModLoader DoL ImageLoaderHook",
    "ImageLoaderHook",
    "ImageLoaderHookCore",
    "ModLoader ImageLoaderHookCore",
}
DOL_ONLY_ADDONS = {
    "CheckDoLCompressorDictionaries",
    "DoLHookWidget",
    "DoLLinkButtonFilter",
    "DoLTimeWrapperAddon",
    "ModdedClothesAddon",
    "ModdedFeatsAddon",
    "ModdedHairAddon",
}


def strip_leading_comments_ws(src: str) -> str:
    """Strip leading UTF-8 BOM, whitespace, and JS comments (/* ... */ and // ...)."""
    src = src.lstrip("\ufeff")
    i = 0
    n = len(src)
    while i < n:
        if src[i].isspace():
            i += 1
        elif src.startswith("/*", i):
            end = src.find("*/", i + 2)
            if end == -1:
                return ""
            i = end + 2
        elif src.startswith("//", i):
            end = src.find("\n", i + 2)
            i = n if end == -1 else end + 1
        else:
            break
    return src[i:]


def validate_rel_path(root: Path, key: str, entry: object, errors: list[str]) -> tuple[str, Path] | None:
    if not isinstance(entry, str) or not entry.strip():
        errors.append(f"boot.json: {key!r} has invalid path {entry!r}")
        return None
    if "\\" in entry:
        errors.append(f"boot.json ({key}): use forward slashes '/' instead of backslashes: {entry!r}")
        return None
    if entry.startswith("/") or re.match(r"^[A-Za-z]:", entry):
        errors.append(f"boot.json ({key}): absolute path not allowed: {entry!r}")
        return None
    rel = posixpath.normpath(entry)
    if rel in (".", "..") or rel.startswith("../"):
        errors.append(f"boot.json ({key}): path escapes mod root or refers to root itself: {entry!r}")
        return None
    if rel != entry:
        errors.append(f"boot.json ({key}): path must be normalized (use {rel!r} instead of {entry!r})")
        return None
    target = (root / rel).resolve()
    try:
        target.relative_to(root)
    except ValueError:
        errors.append(f"boot.json ({key}): path escapes mod root via symlink: {entry!r}")
        return None
    return rel, target


def validate_and_collect(root: Path, boot: object) -> tuple[list[str], list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    files: list[str] = ["boot.json"]

    if not isinstance(boot, dict):
        errors.append("boot.json: top-level JSON value must be an object")
        return files, errors, warnings

    name = boot.get("name")
    if not isinstance(name, str) or not name.strip():
        errors.append("boot.json: 'name' must be a non-empty string")

    version = boot.get("version")
    if not isinstance(version, str) or not VERSION_RE.match(version.strip()):
        errors.append(f"boot.json: invalid or missing 'version': {version!r}")

    for key in REQUIRED_LIST_KEYS:
        if key not in boot:
            warnings.append(f"boot.json: recommended required key {key!r} is missing (defaulting to [])")

    validated_paths: dict[str, list[tuple[str, Path]]] = {}
    for key in ALL_FILE_LIST_KEYS:
        validated_paths[key] = []
        if key not in boot:
            continue
        entries = boot[key]
        if not isinstance(entries, list):
            errors.append(f"boot.json: {key!r} must be a list")
            continue
        for entry in entries:
            res = validate_rel_path(root, key, entry, errors)
            if res is None:
                continue
            rel, target = res
            if not target.is_file():
                errors.append(f"boot.json ({key}): file does not exist: {entry!r}")
                continue
            validated_paths[key].append((rel, target))
            if rel not in files:
                files.append(rel)

    # additionDir directories
    if "additionDir" in boot:
        add_dirs = boot["additionDir"]
        if not isinstance(add_dirs, list):
            errors.append("boot.json: 'additionDir' must be a list")
        else:
            for entry in add_dirs:
                res = validate_rel_path(root, "additionDir", entry, errors)
                if res is None:
                    continue
                _, dir_path = res
                if not dir_path.is_dir():
                    errors.append(f"boot.json: additionDir is not a directory: {entry!r}")
                    continue
                for p in sorted(dir_path.rglob("*")):
                    if not p.is_file():
                        continue
                    resolved = p.resolve()
                    try:
                        rel_inside = resolved.relative_to(root).as_posix()
                    except ValueError:
                        errors.append(f"boot.json (additionDir): symlink escapes mod root: {p}")
                        continue
                    rel_zip = p.relative_to(root).as_posix()
                    if rel_zip not in files:
                        files.append(rel_zip)

    # ASI leading semicolon check on validated scriptFileList files
    for rel, target in validated_paths.get("scriptFileList", []):
        head = strip_leading_comments_ws(target.read_text(encoding="utf-8", errors="replace"))
        if head.startswith(("(", "[", "`")):
            warnings.append(
                f"{rel}: starts with {head[0]!r} without a leading ';' — may crash via ASI when concatenated "
                "after mods missing a trailing semicolon (e.g. WhoIsHere 1.0.0)"
            )

    # earlyload / preload JsRunner wrapper check on validated files
    for key in ("scriptFileList_earlyload", "scriptFileList_preload"):
        for rel, target in validated_paths.get(key, []):
            text = target.read_text(encoding="utf-8", errors="replace")
            if text.startswith("\ufeff"):
                errors.append(f"{rel} ({key}): remove UTF-8 BOM; ModLoader prepends `return ` at byte 0")
                continue
            if not re.match(r"^\(\s*(?:async\s*)?\(\s*\)\s*=>\s*\{|^\(\s*(?:async\s+)?function\b", text):
                errors.append(
                    f"{rel} ({key}): must start at line 1 col 1 with `(() => {{` or `(async () => {{` "
                    "(ModLoader prepends `return ` directly to the first character)"
                )
                continue
            # Also verify trailing invocation `()` after stripping trailing comments/whitespace
            tail = re.sub(r"(?://[^\n]*\s*|/\*[\s\S]*?\*/\s*)+$", "", text).rstrip()
            if not re.search(r"\)\s*\(\s*\)\s*;?$", tail):
                warnings.append(
                    f"{rel} ({key}): does not end with an IIFE invocation `()`; JsRunner may receive an uncalled function"
                )

    # Addon / dependenceInfo sanity checks
    raw_deps = boot.get("dependenceInfo", [])
    if raw_deps is not None and not isinstance(raw_deps, list):
        errors.append("boot.json: 'dependenceInfo' must be a list")
        raw_deps = []
    raw_addons = boot.get("addonPlugin", [])
    if raw_addons is not None and not isinstance(raw_addons, list):
        errors.append("boot.json: 'addonPlugin' must be a list")
        raw_addons = []

    deps = {d.get("modName") for d in (raw_deps or []) if isinstance(d, dict) and isinstance(d.get("modName"), str)}
    addon_names = {
        a.get("modName") for a in (raw_addons or []) if isinstance(a, dict) and isinstance(a.get("modName"), str)
    }

    for mod_name in addon_names | deps:
        if mod_name in DOL_ONLY_ADDONS:
            errors.append(f"boot.json: {mod_name!r} is a DoL-only addon and is NOT bundled in CoT ModLoader")

    for a in raw_addons or []:
        if not isinstance(a, dict):
            errors.append(f"boot.json: addonPlugin entry must be an object, got {type(a).__name__}")
            continue
        am = a.get("modName")
        if isinstance(am, str) and am and am not in deps:
            warnings.append(f"boot.json: addonPlugin {am!r} is not listed in dependenceInfo")

    if validated_paths.get("imgFileList") and not (addon_names & IMAGE_LOADER_NAMES):
        warnings.append("boot.json: imgFileList is non-empty but ImageLoaderHook is not declared in addonPlugin")

    return files, errors, warnings


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mod_dir", type=Path, help="Directory containing boot.json")
    parser.add_argument("-o", "--output", type=Path, help="Output zip path (default: <mod_dir>/dist/<name>-v<version>.zip)")
    parser.add_argument("--expect-version", help="Fail unless boot.json version matches (leading 'v' optional)")
    parser.add_argument("--check-only", action="store_true", help="Validate boot.json and files without writing a zip")
    parser.add_argument("--strict", action="store_true", help="Treat warnings as errors")
    args = parser.parse_args()

    root = args.mod_dir.resolve()
    boot_path = root / "boot.json"
    if not boot_path.is_file():
        sys.exit(f"error: missing {boot_path}")
    try:
        boot = json.loads(boot_path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        sys.exit(f"error: invalid JSON in {boot_path}: {exc}")

    files, errors, warnings = validate_and_collect(root, boot)

    if args.expect_version is not None and isinstance(boot, dict):
        expected = args.expect_version.strip().lstrip("v")
        actual = str(boot.get("version", "")).strip().lstrip("v")
        if actual != expected:
            errors.append(f"version mismatch: boot.json has {boot.get('version')!r}, expected {args.expect_version!r}")

    for w in warnings:
        print(f"warning: {w}", file=sys.stderr)
    for e in errors:
        print(f"error: {e}", file=sys.stderr)

    if errors or (args.strict and warnings):
        raise SystemExit(1)

    if args.check_only:
        print(f"OK: {boot['name']} v{boot['version']} ({len(files)} files validated)")
        return

    safe_stem = re.sub(r"[^0-9A-Za-z._-]+", "-", str(boot["name"]).strip()).strip("-") or "CoT-Mod"
    output = args.output.resolve() if args.output else (root / "dist" / f"{safe_stem}-v{boot['version']}.zip")
    output.parent.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel in files:
            info = zipfile.ZipInfo(rel, date_time=FIXED_ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, (root / rel).read_bytes())

    with zipfile.ZipFile(output) as zf:
        bad = zf.testzip()
        if bad is not None:
            sys.exit(f"error: corrupt entry in zip: {bad}")

    print(f"Built {output} ({output.stat().st_size:,} bytes, {len(files)} files)")
    for rel in files:
        print(f"  + {rel}")


if __name__ == "__main__":
    main()
