"""Merge finished chapter-guide shards, checking PDF hashes and full coverage."""

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
PRIVATE = DATA / "private-drafts"
TARGET = DATA / "chapter-guides-generated.json"


def main() -> None:
    manifest = json.loads((PRIVATE / "manifest.json").read_text(encoding="utf-8"))["papers"]
    hashes = {row["relativePath"]: row["sha256"] for row in manifest}
    catalog = json.loads((ROOT / "dist" / "data" / "papers.json").read_text(encoding="utf-8"))
    curated = {row["sourcePath"] for row in catalog if row["contentStatus"] in ("逐段精读", "章节导读")}
    expected = set(hashes) - curated
    sources = [TARGET, *sorted(PRIVATE.glob("chapter-shard-*.json"))]
    combined = {}
    for source in sources:
        if not source.exists():
            continue
        for item in json.loads(source.read_text(encoding="utf-8")):
            path = item["relativePath"]
            if path not in expected or hashes[path] != item["sha256"]:
                raise ValueError(f"Unexpected guide or PDF hash: {path}")
            if path in combined:
                raise ValueError(f"Duplicate guide: {path}")
            combined[path] = item
    missing = sorted(expected - combined.keys())
    if missing:
        raise ValueError(f"Missing {len(missing)} guides: {missing[:12]}")
    rows = [combined[row["relativePath"]] for row in manifest if row["relativePath"] in combined]
    temp = TARGET.with_suffix(".tmp")
    temp.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temp, TARGET)
    print(json.dumps({"merged": len(rows), "expected": len(expected), "shards": len(sources)-1}, ensure_ascii=False))


if __name__ == "__main__":
    main()
