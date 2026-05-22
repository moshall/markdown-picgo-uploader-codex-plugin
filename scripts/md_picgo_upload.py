#!/usr/bin/env python3
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote


IMAGE_EXTS = {
    ".apng",
    ".avif",
    ".bmp",
    ".gif",
    ".jpeg",
    ".jpg",
    ".png",
    ".svg",
    ".webp",
}
DEFAULT_EXCLUDES = {
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "venv",
    "node_modules",
    "dist",
    "build",
    "__pycache__",
}

MD_IMAGE_RE = re.compile(r"!\[([^\]]*)\]\(([^)\n]+)\)")
OBSIDIAN_IMAGE_RE = re.compile(r"!\[\[([^\]\n]+)\]\]")
URL_RE = re.compile(r"https?://[^\s\"'<>]+")


def find_picgo(explicit):
    if explicit:
        return explicit
    found = shutil.which("picgo")
    if found:
        return found
    fallback = "/opt/homebrew/bin/picgo"
    if Path(fallback).exists():
        return fallback
    return None


def default_config():
    gui_config = Path.home() / "Library/Application Support/PicGo/data.json"
    if gui_config.exists():
        return str(gui_config)
    return None


def is_remote(value):
    lowered = value.lower()
    return (
        lowered.startswith("http://")
        or lowered.startswith("https://")
        or lowered.startswith("data:")
        or lowered.startswith("#")
    )


def split_md_destination(raw):
    raw = raw.strip()
    title = ""
    path = raw
    if raw.startswith("<"):
        end = raw.find(">")
        if end != -1:
            path = raw[1:end]
            title = raw[end + 1 :].strip()
            return path, title
    match = re.match(r"(.+?)(\s+(['\"].*['\"]))\s*$", raw)
    if match:
        path = match.group(1).strip()
        title = match.group(2).strip()
    return path, title


def resolve_image(path_text, md_file, search_dirs):
    clean = unquote(path_text.strip())
    if is_remote(clean):
        return None
    if clean.startswith("file://"):
        clean = clean[7:]
    clean = clean.split("#", 1)[0].split("?", 1)[0]
    clean_path = Path(clean).expanduser()
    candidates = []
    if clean_path.is_absolute():
        candidates.append(clean_path)
    else:
        candidates.append(md_file.parent / clean_path)
        for search_dir in search_dirs:
            candidates.append(search_dir / clean_path)
            candidates.append(search_dir / clean_path.name)
    for candidate in candidates:
        try:
            resolved = candidate.resolve()
        except OSError:
            continue
        if resolved.exists() and resolved.is_file() and resolved.suffix.lower() in IMAGE_EXTS:
            return resolved
    return None


def discover_markdown(paths, excludes):
    files = []
    for input_path in paths:
        path = Path(input_path).expanduser()
        if path.is_file() and path.suffix.lower() in {".md", ".markdown"}:
            files.append(path.resolve())
        elif path.is_dir():
            for root, dirs, filenames in os.walk(path):
                dirs[:] = [name for name in dirs if name not in excludes]
                root_path = Path(root)
                for filename in filenames:
                    child = root_path / filename
                    if child.is_file() and child.suffix.lower() in {".md", ".markdown"}:
                        files.append(child.resolve())
    return sorted(set(files))


def upload_with_picgo(picgo, image_path, config=None, debug=False):
    cmd = [picgo]
    if debug:
        cmd.append("--debug")
    if config:
        cmd.extend(["--config", config])
    cmd.extend(["upload", str(image_path)])
    proc = subprocess.run(cmd, text=True, capture_output=True)
    combined = "\n".join(part for part in [proc.stdout, proc.stderr] if part)
    urls = URL_RE.findall(combined)
    if proc.returncode != 0 or not urls:
        raise RuntimeError(combined.strip() or f"picgo exited with {proc.returncode}")
    return urls[-1]


def collect_refs(text, md_file, search_dirs):
    refs = []
    for match in MD_IMAGE_RE.finditer(text):
        dest, title = split_md_destination(match.group(2))
        image = resolve_image(dest, md_file, search_dirs)
        if image:
            refs.append(
                {
                    "kind": "markdown",
                    "start": match.start(),
                    "end": match.end(),
                    "alt": match.group(1),
                    "title": title,
                    "image": image,
                    "original": match.group(0),
                }
            )
    for match in OBSIDIAN_IMAGE_RE.finditer(text):
        body = match.group(1)
        path_part, _, alias = body.partition("|")
        image = resolve_image(path_part, md_file, search_dirs)
        if image:
            refs.append(
                {
                    "kind": "obsidian",
                    "start": match.start(),
                    "end": match.end(),
                    "alt": alias.strip() or image.stem,
                    "title": "",
                    "image": image,
                    "original": match.group(0),
                }
            )
    return sorted(refs, key=lambda ref: ref["start"])


def replacement_for(ref, url):
    title = f" {ref['title']}" if ref.get("title") else ""
    return f"![{ref['alt']}]({url}{title})"


def process_file(md_file, args, cache, picgo):
    text = md_file.read_text(encoding=args.encoding)
    search_dirs = [Path(p).expanduser().resolve() for p in args.search_dir]
    refs = collect_refs(text, md_file, search_dirs)
    if not refs:
        return {"file": str(md_file), "local_images": 0, "changed": False, "uploads": []}

    uploads = []
    new_text = text
    offset = 0
    for ref in refs:
        image_key = str(ref["image"])
        if args.dry_run:
            url = None
            status = "dry-run"
        else:
            if image_key not in cache:
                cache[image_key] = upload_with_picgo(picgo, ref["image"], args.config, args.debug)
            url = cache[image_key]
            status = "uploaded"
            replacement = replacement_for(ref, url)
            start = ref["start"] + offset
            end = ref["end"] + offset
            new_text = new_text[:start] + replacement + new_text[end:]
            offset += len(replacement) - (ref["end"] - ref["start"])
        uploads.append(
            {
                "status": status,
                "image": image_key,
                "url": url,
                "syntax": ref["kind"],
            }
        )

    changed = new_text != text
    backup = None
    if args.write and changed:
        if args.backup:
            backup = str(md_file) + ".bak"
            shutil.copy2(md_file, backup)
        md_file.write_text(new_text, encoding=args.encoding)
    return {
        "file": str(md_file),
        "local_images": len(refs),
        "changed": bool(args.write and changed),
        "backup": backup,
        "uploads": uploads,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Upload local Markdown images with PicGo and replace them with remote URLs."
    )
    parser.add_argument("paths", nargs="+", help="Markdown file(s) or directories to process.")
    parser.add_argument("--dry-run", action="store_true", help="Only report local images.")
    parser.add_argument("--write", action="store_true", help="Upload and rewrite Markdown files.")
    parser.add_argument("--no-backup", dest="backup", action="store_false", help="Do not create .bak files.")
    parser.add_argument("--search-dir", action="append", default=[], help="Extra directory for resolving image paths.")
    parser.add_argument("--picgo-bin", help="Path to picgo executable.")
    parser.add_argument("--config", help="PicGo config path.")
    parser.add_argument("--encoding", default="utf-8", help="Markdown file encoding.")
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        help="Directory name to skip when processing folders. Can be repeated.",
    )
    parser.add_argument("--debug", action="store_true", help="Run PicGo in debug mode.")
    parser.set_defaults(backup=True)
    args = parser.parse_args()

    if args.dry_run == args.write:
        parser.error("Choose exactly one of --dry-run or --write.")

    md_files = discover_markdown(args.paths, DEFAULT_EXCLUDES | set(args.exclude))
    picgo = find_picgo(args.picgo_bin)
    if args.config is None:
        args.config = default_config()
    if args.write and not picgo:
        print(json.dumps({"ok": False, "error": "picgo command not found"}, ensure_ascii=False), file=sys.stderr)
        return 2

    results = []
    cache = {}
    ok = True
    for md_file in md_files:
        try:
            results.append(process_file(md_file, args, cache, picgo))
        except Exception as exc:
            ok = False
            results.append({"file": str(md_file), "error": str(exc), "changed": False})

    summary = {
        "ok": ok,
        "mode": "write" if args.write else "dry-run",
        "picgo_config": args.config,
        "markdown_files": len(md_files),
        "files_with_local_images": sum(1 for item in results if item.get("local_images", 0) > 0),
        "local_images": sum(item.get("local_images", 0) for item in results),
        "changed_files": sum(1 for item in results if item.get("changed")),
        "results": results,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
