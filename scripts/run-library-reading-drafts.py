"""Resume Codex bilingual drafts for all readable PDFs in the local library.

This processes one paper at a time; each paper can process several independent
text groups concurrently. It does not publish unreviewed text to GitHub/Sites.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path


PROJECT = Path(__file__).resolve().parent.parent
DRAFT_ROOT = PROJECT / "data" / "private-drafts"


def save(path: Path, data: object) -> None:
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        handle.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--chunk-chars", type=int, default=1800)
    parser.add_argument("--group-size", type=int, default=5)
    parser.add_argument("--limit-papers", type=int, default=0)
    parser.add_argument("--plan", action="store_true")
    parser.add_argument("--only-ocr", action="store_true", help="Process only the seven OCR-recovered PDFs")
    parser.add_argument("--layout", action="store_true", help="Use PDF layout block candidates and a separate draft directory")
    args = parser.parse_args()
    manifest = json.loads((DRAFT_ROOT / "manifest.json").read_text(encoding="utf-8"))
    catalog = json.loads((PROJECT / "dist" / "data" / "papers.json").read_text(encoding="utf-8"))
    already_curated = {paper["sourcePath"] for paper in catalog if paper.get("contentStatus") == "逐段精读"}
    externally_owned = {
        "43_Superalloy_TextMining_npjCompMat_2022.pdf",
        "44_Polymer_Data_Extraction_npjCompMat_2023.pdf",
        "近五年顶会顶刊_20261130/DB_2026_KDD_PDFTableBench.pdf",
    }
    def text_ready(row: dict) -> bool:
        if row["status"] in ("extracted", "partial_text"):
            return True
        ocr_path = DRAFT_ROOT / "ocr" / (row["sha256"][:16] + ".json")
        if not ocr_path.exists():
            return False
        ocr = json.loads(ocr_path.read_text(encoding="utf-8"))
        return len(ocr.get("pages", [])) == row["pageCount"]

    rows = [row for row in manifest["papers"] if text_ready(row) and row["relativePath"] not in already_curated | externally_owned and (not args.only_ocr or row["status"] == "image_only_or_unreadable")]
    rows.sort(key=lambda row: (0 if any(term in row["relativePath"].lower() for term in ("materials", "mining", "extract", "rag", "agent")) else 1, row["relativePath"]))
    rows = rows[:args.limit_papers or None]
    if args.plan:
        print(json.dumps({"queuedPapers": len(rows), "excludedCurated": len(already_curated), "excludedParallel": len(externally_owned), "unreadable": sum(row["status"] not in ("extracted", "partial_text") for row in manifest["papers"]), "firstTen": [row["relativePath"] for row in rows[:10]]}, ensure_ascii=False))
        return
    progress_path = DRAFT_ROOT / ("library-layout-progress.json" if args.layout else "library-run-progress.json")
    progress = json.loads(progress_path.read_text(encoding="utf-8")) if progress_path.exists() else {"total": len(rows), "papers": {}}
    progress["total"] = len(rows)
    log_path = DRAFT_ROOT / ("library-layout.log" if args.layout else "library-run.log")
    for index, row in enumerate(rows, start=1):
        path = row["relativePath"]
        started = time.time()
        command = [
            sys.executable, str(PROJECT / "scripts" / "codex-reading-drafts.py"),
            "--path", path, "--workers", str(args.workers),
            "--chunk-chars", str(args.chunk_chars), "--group-size", str(args.group_size),
        ]
        if args.layout:
            command.append("--layout")
        progress["papers"][path] = {"status": "running", "index": index, "startedAtUnix": started}
        save(progress_path, progress)
        with log_path.open("a", encoding="utf-8") as log:
            log.write(json.dumps({"event": "start", "index": index, "total": len(rows), "paper": path}, ensure_ascii=False) + "\n")
            log.flush()
            process = subprocess.run(command, stdout=log, stderr=log, cwd=PROJECT)
            log.write(json.dumps({"event": "finish", "index": index, "paper": path, "exitCode": process.returncode, "seconds": round(time.time() - started)}, ensure_ascii=False) + "\n")
        target = DRAFT_ROOT / ("codex-layout-generated" if args.layout else "codex-generated") / (row["sha256"][:16] + ".json")
        draft = json.loads(target.read_text(encoding="utf-8")) if target.exists() else {}
        progress["papers"][path] = {
            "status": "drafted" if process.returncode == 0 and draft.get("blocks") and not draft.get("errors") else "needs_retry",
            "index": index, "seconds": round(time.time() - started),
            "blocks": len(draft.get("blocks", {})), "errors": len(draft.get("errors", {})),
        }
        save(progress_path, progress)
    print(json.dumps({"processed": len(rows), "drafted": sum(item["status"] == "drafted" for item in progress["papers"].values()), "needsRetry": sum(item["status"] == "needs_retry" for item in progress["papers"].values())}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
