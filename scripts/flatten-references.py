"""Flatten reference subfolders, recording a reversible old-to-new path map.

Dry-run by default. Every source and destination is resolved and checked inside
the explicitly configured reference root before any move occurs.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path


ROOT = Path(r"D:\桌面\ai4s\参考论文").resolve(strict=True)
MAP_FILE = Path(__file__).resolve().parent.parent / "data" / "path-migration.json"


def inside(path: Path) -> bool:
    return os.path.commonpath((str(ROOT), str(path))) == str(ROOT)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    paths = sorted((path for path in ROOT.rglob("*") if path.is_file() and path.parent != ROOT),
                   key=lambda path: path.as_posix().casefold())
    planned = []
    targets = set()
    for source in paths:
        source = source.resolve(strict=True)
        destination = (ROOT / source.name).resolve(strict=False)
        if not inside(source) or not inside(destination):
            raise ValueError(f"Path escapes reference root: {source} -> {destination}")
        target_key = str(destination).casefold()
        if destination.exists() or target_key in targets:
            raise FileExistsError(f"Destination collision: {source} -> {destination}")
        targets.add(target_key)
        planned.append({"oldPath": source.relative_to(ROOT).as_posix(),
                        "newPath": destination.relative_to(ROOT).as_posix(),
                        "sizeBytes": source.stat().st_size})
    print(json.dumps({"files": len(planned), "pdfs": sum(row["oldPath"].lower().endswith(".pdf") for row in planned),
                      "bytes": sum(row["sizeBytes"] for row in planned), "apply": args.apply}, ensure_ascii=False), flush=True)
    if not args.apply:
        return
    if MAP_FILE.exists():
        raise FileExistsError(f"Migration map already exists: {MAP_FILE}")
    MAP_FILE.write_text(json.dumps({"root": str(ROOT), "files": planned}, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")
    moved = 0
    for row in planned:
        source = ROOT / row["oldPath"]
        destination = ROOT / row["newPath"]
        os.replace(source, destination)
        moved += 1
    for directory in sorted((path for path in ROOT.rglob("*") if path.is_dir()),
                            key=lambda path: len(path.parts), reverse=True):
        directory.rmdir()
    print(json.dumps({"moved": moved, "remainingNestedFiles": sum(path.parent != ROOT for path in ROOT.rglob("*") if path.is_file())},
                     ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
