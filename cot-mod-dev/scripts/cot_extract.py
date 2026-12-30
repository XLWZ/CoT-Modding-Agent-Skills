#!/usr/bin/env python3
"""Inspect and extract passages, JS modules, CSS modules, and embedded addons
from a compiled Course of Temptation (ModLoader) HTML file.

Inspired by DOL-Mod-Created-Helper, tailored for CoT's single-file HTML format.
"""

from __future__ import annotations

import argparse
import base64
import html
import io
import json
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path

PASSAGE_RE = re.compile(
    r'<tw-passagedata\s+pid="(\d+)"\s+name="([^"]*)"\s+tags="([^"]*)"[^>]*>(.*?)</tw-passagedata>',
    re.S,
)
JS_BLOCK_RE = re.compile(r'<script[^>]+id="twine-user-script"[^>]*>(.*?)</script>', re.S)
CSS_BLOCK_RE = re.compile(r'<style[^>]+id="twine-user-stylesheet"[^>]*>(.*?)</style>', re.S)
STORYDATA_RE = re.compile(r"<tw-storydata\s+([^>]+)>")
JS_FILE_RE = re.compile(r'/\* twine-user-script #(\d+): "([^"]+)" \*/')
CSS_FILE_RE = re.compile(r'/\* twine-user-stylesheet #(\d+): "([^"]+)" \*/')


def configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def find_default_html() -> Path:
    cwd = Path.cwd().resolve()
    for base in [cwd, *cwd.parents[:4]]:
        candidates = sorted(base.glob("CourseOfTemptation-ModLoader-*.html"))
        if candidates:
            return candidates[-1]
    sys.exit("error: could not locate CourseOfTemptation-ModLoader-*.html; pass --html <path>")


def load_html(path: Path) -> str:
    if not path.is_file():
        sys.exit(f"error: HTML file not found: {path}")
    return path.read_text(encoding="utf-8", errors="replace")


def parse_passages(raw: str) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for m in PASSAGE_RE.finditer(raw):
        name = html.unescape(m.group(2))
        tags = html.unescape(m.group(3)).strip().split() if m.group(3).strip() else []
        body = html.unescape(m.group(4))
        out[name] = {"pid": int(m.group(1)), "name": name, "tags": tags, "content": body}
    return out


def split_named_blocks(blob: str, marker_re: re.Pattern[str]) -> list[tuple[int, str, str]]:
    matches = list(marker_re.finditer(blob))
    blocks: list[tuple[int, str, str]] = []
    for idx, m in enumerate(matches):
        start = m.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(blob)
        blocks.append((int(m.group(1)), m.group(2), blob[start:end].lstrip("\r\n")))
    return blocks


def cmd_info(raw: str) -> None:
    m = STORYDATA_RE.search(raw)
    print("tw-storydata:", m.group(1) if m else "(not found)")
    passages = parse_passages(raw)
    ver_p = passages.get("Version", {}).get("content", "")
    vm = re.search(r'Config\.saves\.version\s+to\s+"([^"]+)"', ver_p)
    print("game version:", vm.group(1) if vm else "(unknown)")
    print("total passages:", len(passages))
    tag_counts = Counter(t for p in passages.values() for t in p["tags"])
    print("top 15 tags:", ", ".join(f"{t}({c})" for t, c in tag_counts.most_common(15)))
    js_m = JS_BLOCK_RE.search(raw)
    css_m = CSS_BLOCK_RE.search(raw)
    if js_m:
        js_files = JS_FILE_RE.findall(js_m.group(1))
        print(f"twine-user-script: {len(js_files)} files, {len(js_m.group(1)):,} chars")
    if css_m:
        css_files = CSS_FILE_RE.findall(css_m.group(1))
        print(f"twine-user-stylesheet: {len(css_files)} files, {len(css_m.group(1)):,} chars")


def cmd_list_addons(raw: str) -> None:
    zips = re.findall(r"UEsDB[A-Za-z0-9+/=]{100,}", raw)
    print(f"Embedded ModLoader zips ({len(zips)}):")
    for i, b64 in enumerate(zips):
        try:
            zf = zipfile.ZipFile(io.BytesIO(base64.b64decode(b64)))
            boot = json.loads(zf.read("boot.json").decode("utf-8"))
            aliases = f" aliases={boot['alias']}" if boot.get("alias") else ""
            print(f"  [{i:2d}] {boot.get('name')} v{boot.get('version')}{aliases}")
        except Exception as exc:
            print(f"  [{i:2d}] <decode failed: {exc}>")


def cmd_list_js(raw: str) -> None:
    m = JS_BLOCK_RE.search(raw)
    if not m:
        sys.exit("error: twine-user-script not found")
    for num, name, content in split_named_blocks(m.group(1), JS_FILE_RE):
        print(f"  #{num:02d}  {name:<30s} ({len(content):>8,} chars, {content.count(chr(10)):>6,} lines)")


def cmd_list_css(raw: str) -> None:
    m = CSS_BLOCK_RE.search(raw)
    if not m:
        sys.exit("error: twine-user-stylesheet not found")
    for num, name, content in split_named_blocks(m.group(1), CSS_FILE_RE):
        print(f"  #{num:02d}  {name:<30s} ({len(content):>8,} chars, {content.count(chr(10)):>6,} lines)")


def slice_lines(text: str, start: int | None, end: int | None, head: int | None) -> str:
    lines = text.splitlines()
    if head is not None:
        return "\n".join(lines[: max(0, head)])
    s = max(0, (start - 1) if start is not None else 0)
    e = max(0, end) if end is not None else len(lines)
    return "\n".join(lines[s:e])


def write_output(path_str: str, text: str) -> None:
    out_path = Path(path_str)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(text, encoding="utf-8")


def cmd_passage(raw: str, args: argparse.Namespace) -> None:
    passages = parse_passages(raw)
    p = passages.get(args.name)
    if not p:
        matches = [k for k in passages if args.name.lower() in k.lower()]
        hint = f" Similar: {', '.join(sorted(matches)[:15])}" if matches else ""
        sys.exit(f"error: passage {args.name!r} not found.{hint}")
    tags = f" [{' '.join(p['tags'])}]" if p["tags"] else ""
    header = f":: {p['name']}{tags}"
    body = slice_lines(p["content"], args.start, args.end, args.head)
    out = f"{header}\n{body}\n"
    if args.out:
        write_output(args.out, out)
        print(f"Wrote {args.out} ({len(out):,} chars)")
    else:
        print(out, end="")


def cmd_module(raw: str, kind: str, args: argparse.Namespace) -> None:
    block_re = JS_BLOCK_RE if kind == "js" else CSS_BLOCK_RE
    file_re = JS_FILE_RE if kind == "js" else CSS_FILE_RE
    m = block_re.search(raw)
    if not m:
        sys.exit(f"error: {kind} block not found")
    blocks = split_named_blocks(m.group(1), file_re)
    found = [b for b in blocks if b[1].lower() == args.name.lower()]
    if not found:
        similar = [b[1] for b in blocks if args.name.lower() in b[1].lower()]
        hint = f" Similar: {', '.join(similar[:15])}" if similar else ""
        sys.exit(f"error: {kind} module {args.name!r} not found.{hint}")
    _, fname, content = found[0]
    text = slice_lines(content, args.start, args.end, args.head)
    if args.out:
        write_output(args.out, text + "\n")
        print(f"Wrote {fname} -> {args.out} ({len(text):,} chars)")
    else:
        print(f"/* {fname} */")
        print(text)


def cmd_search(raw: str, args: argparse.Namespace) -> None:
    flags = re.IGNORECASE if args.ignore_case else 0
    try:
        pattern = re.compile(args.pattern if args.regex else re.escape(args.pattern), flags)
    except re.error as exc:
        sys.exit(f"error: invalid regex {args.pattern!r}: {exc}")

    shown = 0
    limit = max(1, args.limit)

    if args.scope in ("passages", "both", "all"):
        passages = parse_passages(raw)
        for name in sorted(passages):
            p = passages[name]
            if args.tag and args.tag not in p["tags"]:
                continue
            for idx, line in enumerate(p["content"].splitlines(), 1):
                if pattern.search(line):
                    tags = ",".join(p["tags"])
                    print(f"[passage] {name} [{tags}]:{idx}: {line.strip()[:140]}")
                    shown += 1
                    if shown >= limit:
                        print(f"... limit ({limit}) reached")
                        return

    if args.scope in ("js", "both", "all"):
        m = JS_BLOCK_RE.search(raw)
        if m:
            for _, fname, content in split_named_blocks(m.group(1), JS_FILE_RE):
                for idx, line in enumerate(content.splitlines(), 1):
                    if pattern.search(line):
                        print(f"[js] {fname}:{idx}: {line.strip()[:140]}")
                        shown += 1
                        if shown >= limit:
                            print(f"... limit ({limit}) reached")
                            return

    if args.scope in ("css", "all"):
        m = CSS_BLOCK_RE.search(raw)
        if m:
            for _, fname, content in split_named_blocks(m.group(1), CSS_FILE_RE):
                for idx, line in enumerate(content.splitlines(), 1):
                    if pattern.search(line):
                        print(f"[css] {fname}:{idx}: {line.strip()[:140]}")
                        shown += 1
                        if shown >= limit:
                            print(f"... limit ({limit}) reached")
                            return

    if shown == 0:
        print("(no matches)")


def cmd_list_passages(raw: str, args: argparse.Namespace) -> None:
    passages = parse_passages(raw)
    names = sorted(passages)
    if args.tag:
        names = [n for n in names if args.tag in passages[n]["tags"]]
    if args.filter:
        f = args.filter.lower()
        names = [n for n in names if f in n.lower()]
    limit = max(0, args.limit)
    for n in names[:limit]:
        p = passages[n]
        print(f"  {n} [{' '.join(p['tags'])}] ({len(p['content'])} chars)")
    if len(names) > limit:
        print(f"... ({len(names) - limit} more; pass --limit to show more)")


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--html", type=Path, default=argparse.SUPPRESS, help="Path to CourseOfTemptation-ModLoader-*.html")

    p = argparse.ArgumentParser(description=__doc__, parents=[common])
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("info", parents=[common], help="Print game metadata, version, passage and module counts")
    sub.add_parser("list-addons", parents=[common], help="List built-in ModLoader addons embedded in the HTML")
    sub.add_parser("list-js", parents=[common], help="List all 75 twine-user-script JS modules")
    sub.add_parser("list-css", parents=[common], help="List all 11 twine-user-stylesheet CSS modules")

    lp = sub.add_parser("list-passages", parents=[common], help="List passage names (optionally filtered by tag/substring)")
    lp.add_argument("--tag", help="Only passages containing this tag (e.g. widget, location, dialog)")
    lp.add_argument("--filter", help="Case-insensitive substring filter on passage name")
    lp.add_argument("--limit", type=int, default=100)

    pp = sub.add_parser("passage", parents=[common], help="Extract a passage in Twee format")
    pp.add_argument("name", help="Exact passage name")
    pp.add_argument("--start", type=int, help="1-based start line")
    pp.add_argument("--end", type=int, help="1-based end line")
    pp.add_argument("--head", type=int, help="First N lines")
    pp.add_argument("-o", "--out", help="Write output to file")

    for kind in ("js", "css"):
        mp = sub.add_parser(kind, parents=[common], help=f"Extract a {kind.upper()} module by filename")
        mp.add_argument("name", help=f"Exact {kind} filename (from list-{kind})")
        mp.add_argument("--start", type=int, help="1-based start line")
        mp.add_argument("--end", type=int, help="1-based end line")
        mp.add_argument("--head", type=int, help="First N lines")
        mp.add_argument("-o", "--out", help="Write output to file")

    sp = sub.add_parser("search", parents=[common], help="Search across passages, JS, or CSS")
    sp.add_argument("pattern", help="Search string (or regex with --regex)")
    sp.add_argument("--scope", choices=("passages", "js", "css", "both", "all"), default="both")
    sp.add_argument("--tag", help="Restrict passage search to passages with this tag")
    sp.add_argument("-r", "--regex", action="store_true", help="Treat pattern as regex")
    sp.add_argument("-i", "--ignore-case", action="store_true", help="Case-insensitive search")
    sp.add_argument("--limit", type=int, default=50)

    return p


def main() -> None:
    configure_stdio()
    args = build_parser().parse_args()
    html_arg = getattr(args, "html", None)
    html_path = html_arg.resolve() if html_arg else find_default_html()
    raw = load_html(html_path)

    if args.cmd == "info":
        cmd_info(raw)
    elif args.cmd == "list-addons":
        cmd_list_addons(raw)
    elif args.cmd == "list-js":
        cmd_list_js(raw)
    elif args.cmd == "list-css":
        cmd_list_css(raw)
    elif args.cmd == "list-passages":
        cmd_list_passages(raw, args)
    elif args.cmd == "passage":
        cmd_passage(raw, args)
    elif args.cmd in ("js", "css"):
        cmd_module(raw, args.cmd, args)
    elif args.cmd == "search":
        cmd_search(raw, args)


if __name__ == "__main__":
    main()
