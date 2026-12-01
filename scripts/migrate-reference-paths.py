"""Rewrite exact old reference paths in JSON after a verified flat-folder move."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
MAP = DATA / "path-migration.json"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    mappings = json.loads(MAP.read_text(encoding="utf-8"))["files"]
    replacements = [(row["oldPath"], row["newPath"]) for row in mappings]
    replacements.sort(key=lambda pair: len(pair[0]), reverse=True)
    changed = []
    for path in DATA.rglob("*.json"):
        if path == MAP:
            continue
        original = path.read_text(encoding="utf-8")
        updated = original
        for old, new in replacements:
            updated = updated.replace(old, new)
        if updated == original:
            continue
        if args.apply:
            temp = path.with_suffix(path.suffix + ".migration-tmp")
            temp.write_text(updated, encoding="utf-8")
            os.replace(temp, path)
        changed.append(str(path.relative_to(ROOT)))
    print(json.dumps({"filesChanged": len(changed), "paths": changed[:30], "applied": args.apply}, ensure_ascii=False))


if __name__ == "__main__":
    main()
