"""Extract every cataloged local PDF into private, resumable reading drafts.

These files are working material. PDF text order, especially in two-column papers,
must be checked against the PDF before translation or publication.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import logging
import os
import re
from pathlib import Path

from pypdf import PdfReader

logging.getLogger("pypdf").setLevel(logging.ERROR)


PROJECT = Path(__file__).resolve().parent.parent
DEFAULT_PDF_ROOT = PROJECT.parent / "参考论文"
DEFAULT_OUTPUT = PROJECT / "data" / "private-drafts"


def atomic_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def normalize_page(text: str) -> str:
    text = text.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"(?<=\w)-\n(?=\w)", "", text)
    text = re.sub(r"[ \t]+", " ", text).strip()
    return text.encode("utf-8", errors="replace").decode("utf-8")


def extract_one(record: dict, pdf_root: Path, output: Path, force: bool) -> dict:
    relative_path = record["relativePath"]
    paper_id = record["sha256"][:16]
    destination = output / f"{paper_id}.json"
    if destination.exists() and not force:
        try:
            cached = json.loads(destination.read_text(encoding="utf-8"))
            if cached.get("sha256") == record["sha256"]:
                return {key: cached[key] for key in ("relativePath", "sha256", "status", "pageCount", "textPages", "characters")}
        except (ValueError, KeyError, OSError):
            pass

    source = pdf_root / Path(relative_path)
    result = {
        "relativePath": relative_path,
        "sha256": record["sha256"],
        "status": "error",
        "pageCount": 0,
        "textPages": 0,
        "characters": 0,
        "pages": [],
        "error": "",
        "reviewStatus": "machine_extracted_unverified",
    }
    try:
        reader = PdfReader(source, strict=False)
        if reader.is_encrypted and not reader.decrypt(""):
            result["status"] = "encrypted"
        else:
            result["pageCount"] = len(reader.pages)
            for index, page in enumerate(reader.pages, start=1):
                try:
                    page_text = normalize_page(page.extract_text() or "")
                    page_error = ""
                except Exception as exc:  # Continue through damaged individual pages.
                    page_text = ""
                    page_error = f"{type(exc).__name__}: {str(exc)[:160]}"
                result["pages"].append({"page": index, "text": page_text, "error": page_error})
                result["characters"] += len(page_text)
                result["textPages"] += len(page_text) >= 100
            if result["textPages"] == 0:
                result["status"] = "image_only_or_unreadable"
            elif result["textPages"] < max(1, result["pageCount"] // 2):
                result["status"] = "partial_text"
            else:
                result["status"] = "extracted"
    except Exception as exc:
        result["error"] = f"{type(exc).__name__}: {str(exc)[:240]}"

    atomic_json(destination, result)
    return {key: result[key] for key in ("relativePath", "sha256", "status", "pageCount", "textPages", "characters")}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf-root", type=Path, default=DEFAULT_PDF_ROOT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--force", action="store_true")
    arguments = parser.parse_args()
    inventory = json.loads((PROJECT / "data" / "catalog-inventory.json").read_text(encoding="utf-8"))
    records = inventory["papers"]
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, arguments.workers)) as pool:
        summaries = list(pool.map(lambda record: extract_one(record, arguments.pdf_root, arguments.output, arguments.force), records))
    statuses = {status: sum(row["status"] == status for row in summaries) for status in sorted({row["status"] for row in summaries})}
    manifest = {"pdfRoot": str(arguments.pdf_root), "totalUniquePdfs": len(records), "statuses": statuses, "papers": summaries}
    atomic_json(arguments.output / "manifest.json", manifest)
    print(json.dumps({"totalUniquePdfs": len(records), "statuses": statuses, "totalTextPages": sum(row["textPages"] for row in summaries), "totalCharacters": sum(row["characters"] for row in summaries)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
