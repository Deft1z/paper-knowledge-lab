"""Keep local links in moved reference HTML files pointing to their old targets."""

from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit, urlunsplit

MAP = Path(__file__).resolve().parent.parent / "data" / "path-migration.json"
ATTR = re.compile(r'(?P<attr>\b(?:href|src))="(?P<url>[^"]+)"')
MARKER = "<!-- flattened-reference-links-v1 -->"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    migration = json.loads(MAP.read_text(encoding="utf-8"))
    root = Path(migration["root"])
    remap = {(root / item["oldPath"]).resolve(): (root / item["newPath"]).resolve()
             for item in migration["files"]}
    results = []
    for item in migration["files"]:
        if not item["oldPath"].lower().endswith(".html"):
            continue
        old_parent = (root / item["oldPath"]).parent
        destination = root / item["newPath"]
        original = destination.read_text(encoding="utf-8")
        if MARKER in original:
            results.append({"file": item["newPath"], "linksUpdated": 0, "alreadyRepaired": True})
            continue
        changed = 0
        def replace(match: re.Match) -> str:
            nonlocal changed
            url = match["url"]
            parts = urlsplit(url)
            if parts.scheme or parts.netloc or not parts.path or parts.path.startswith("/"):
                return match.group()
            old_target = (old_parent / unquote(parts.path)).resolve()
            new_target = remap.get(old_target, old_target)
            rel = Path(os.path.relpath(new_target, root)).as_posix()
            rewritten = urlunsplit(("", "", quote(rel, safe="/._-"), parts.query, parts.fragment))
            if rewritten != url:
                changed += 1
            return f'{match["attr"]}="{rewritten}"'
        updated = ATTR.sub(replace, original)
        if args.apply:
            destination.write_text(MARKER + "\n" + updated, encoding="utf-8")
        results.append({"file": item["newPath"], "linksUpdated": changed})
    print(json.dumps({"applied": args.apply, "files": results}, ensure_ascii=False))


if __name__ == "__main__":
    main()
