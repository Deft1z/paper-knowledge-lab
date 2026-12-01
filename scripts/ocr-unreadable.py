"""OCR PDFs without a usable text layer into private, page-linked drafts.

Run with .venv-ocr/Scripts/python.exe. OCR order and symbols require PDF review.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import pymupdf
from rapidocr import RapidOCR


PROJECT = Path(__file__).resolve().parent.parent
PDF_ROOT = PROJECT.parent / "参考论文"
DRAFT_ROOT = PROJECT / "data" / "private-drafts"


def save(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        handle.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit-papers", type=int, default=0)
    parser.add_argument("--limit-pages", type=int, default=0)
    parser.add_argument("--scale", type=float, default=1.6)
    args = parser.parse_args()
    manifest = json.loads((DRAFT_ROOT / "manifest.json").read_text(encoding="utf-8"))
    rows = [row for row in manifest["papers"] if row["status"] in ("image_only_or_unreadable", "partial_text")]
    rows = rows[:args.limit_papers or None]
    engine = RapidOCR()
    for row in rows:
        original = json.loads((DRAFT_ROOT / (row["sha256"][:16] + ".json")).read_text(encoding="utf-8"))
        original_pages = {page["page"]: page for page in original["pages"]}
        target = DRAFT_ROOT / "ocr" / (row["sha256"][:16] + ".json")
        if target.exists():
            try:
                draft = json.loads(target.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                backup = target.with_suffix(".corrupt")
                os.replace(target, backup)
                draft = None
        else:
            draft = None
        draft = draft or {
            "relativePath": row["relativePath"], "sha256": row["sha256"],
            "status": "ocr_draft", "reviewStatus": "ocr_unverified", "pageCount": row["pageCount"], "pages": [],
        }
        if draft["sha256"] != row["sha256"]:
            raise ValueError("OCR draft PDF hash mismatch")
        completed = {page["page"] for page in draft["pages"]}
        with pymupdf.open(PDF_ROOT / row["relativePath"]) as pdf:
            for number in range(1, min(len(pdf), args.limit_pages or len(pdf)) + 1):
                if number in completed:
                    continue
                try:
                    extracted = original_pages.get(number, {}).get("text", "")
                    if len(extracted) >= 100:
                        text = extracted
                    else:
                        pixmap = pdf[number - 1].get_pixmap(matrix=pymupdf.Matrix(args.scale, args.scale), alpha=False)
                        result = engine(pixmap.tobytes("png"))
                        text = "\n".join(result.txts or ())
                    text = text.encode("utf-8", errors="replace").decode("utf-8")
                    error = ""
                except Exception as exc:
                    text = ""
                    error = f"{type(exc).__name__}: {str(exc)[:200]}"
                draft["pages"].append({"page": number, "text": text, "error": error})
                draft["pages"].sort(key=lambda page: page["page"])
                save(target, draft)
                print(json.dumps({"paper": row["relativePath"], "page": number, "totalPages": len(pdf), "characters": len(text), "error": error}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
