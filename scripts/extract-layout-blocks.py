"""Extract page-aware reading blocks from every catalogued PDF with PyMuPDF.

The output is private working material. Coordinates and ordering are candidates
for human review, especially on pages with tables, figures, or mixed layouts.
"""

from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path

try:
    import pymupdf
except ImportError as exc:
    raise SystemExit("PyMuPDF is required; use .venv-ocr\\Scripts\\python.exe") from exc


PROJECT = Path(__file__).resolve().parent.parent
PDF_ROOT = PROJECT.parent / "参考论文"
DEST = PROJECT / "data" / "private-drafts" / "layout"


def save_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def clean_text(text: str) -> str:
    text = text.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text).strip()
    return text.encode("utf-8", errors="replace").decode("utf-8")


def classify(block: dict, width: float, height: float, page_number: int) -> None:
    x0, y0, x1, y1 = block["bbox"]
    middle = width / 2
    crosses_middle = x0 < middle - width * 0.04 and x1 > middle + width * 0.04
    if crosses_middle and x1 - x0 > width * 0.42:
        column = "wide"
    elif x1 <= middle + width * 0.03:
        column = "left"
    elif x0 >= middle - width * 0.03:
        column = "right"
    else:
        column = "ambiguous"

    text = block["text"]
    first_line = text.split("\n", 1)[0].strip()
    if page_number > 1 and y1 < height * 0.085:
        role = "header"
    elif page_number > 1 and y0 > height * 0.94:
        role = "footer"
    elif re.match(r"(?i)^(?:fig(?:ure)?\.?|table)\s*\d+\b", first_line):
        role = "caption"
    elif re.match(r"(?i)^(?:references|bibliography|acknowledg(?:e)?ments?)\s*$", first_line):
        role = "section_heading"
    elif len(text) < 110 and len(text.splitlines()) <= 2 and not re.search(r"[.!?。！？]$", text):
        role = "heading_or_label"
    else:
        role = "body_or_table"
    flags = []
    if any(ord(char) < 32 and char not in "\n\t" for char in text):
        flags.append("control_character")
    if "�" in text:
        flags.append("replacement_character")
    if "\ufb01" in text or "\ufb02" in text:
        flags.append("ligature")
    if re.search(r"[\d][^\w\s]{3,}[\d]", text):
        flags.append("possible_formula_extraction_error")
    block.update({"column": column, "role": role, "qualityFlags": flags})


def sort_band(blocks: list[dict], two_columns: bool) -> list[dict]:
    if not two_columns:
        return sorted(blocks, key=lambda item: (item["bbox"][1], item["bbox"][0]))
    left = [item for item in blocks if item["column"] == "left"]
    right = [item for item in blocks if item["column"] == "right"]
    other = [item for item in blocks if item["column"] not in ("left", "right")]
    return (
        sorted(left, key=lambda item: (item["bbox"][1], item["bbox"][0]))
        + sorted(right, key=lambda item: (item["bbox"][1], item["bbox"][0]))
        + sorted(other, key=lambda item: (item["bbox"][1], item["bbox"][0]))
    )


def reading_order(blocks: list[dict]) -> tuple[list[dict], str]:
    substantial = [
        item for item in blocks
        if item["role"] not in ("header", "footer") and len(item["text"]) >= 90
    ]
    left_chars = sum(len(item["text"]) for item in substantial if item["column"] == "left")
    right_chars = sum(len(item["text"]) for item in substantial if item["column"] == "right")
    two_columns = left_chars >= 250 and right_chars >= 250

    # Full-width text, captions, and tables divide the page into vertical bands.
    # Within each band, read the left column top-to-bottom, then the right.
    content = [item for item in blocks if item["role"] not in ("header", "footer")]
    dividers = sorted(
        (item for item in content if item["column"] == "wide"),
        key=lambda item: (item["bbox"][1], item["bbox"][0]),
    )
    ordered: list[dict] = []
    remaining = [item for item in content if item["column"] != "wide"]
    lower = float("-inf")
    for divider in dividers:
        upper = divider["bbox"][1]
        band = [item for item in remaining if lower <= item["bbox"][1] < upper]
        ordered.extend(sort_band(band, two_columns))
        remaining = [item for item in remaining if item not in band]
        ordered.append(divider)
        lower = upper
    ordered.extend(sort_band(remaining, two_columns))
    # Boilerplate stays traceable but does not interrupt the paper's reading order.
    headers = sorted((item for item in blocks if item["role"] == "header"), key=lambda item: (item["bbox"][1], item["bbox"][0]))
    footers = sorted((item for item in blocks if item["role"] == "footer"), key=lambda item: (item["bbox"][1], item["bbox"][0]))
    return headers + ordered + footers, "two_column" if two_columns else "single_or_mixed"


def extract_page(page, page_number: int) -> dict:
    width, height = float(page.rect.width), float(page.rect.height)
    raw = page.get_text("blocks", sort=False)
    blocks = []
    for raw_block in raw:
        if len(raw_block) < 7 or raw_block[6] != 0:
            continue
        text = clean_text(raw_block[4])
        if not text:
            continue
        bbox = [round(float(value), 2) for value in raw_block[:4]]
        item = {"sourceBlockNumber": int(raw_block[5]), "bbox": bbox, "text": text}
        classify(item, width, height, page_number)
        blocks.append(item)
    ordered, layout = reading_order(blocks)
    for index, item in enumerate(ordered, start=1):
        item["id"] = f"p{page_number}-b{index}"
        item["pdfPage"] = page_number
        item["readingOrder"] = index
    body = [item for item in ordered if item["role"] not in ("header", "footer")]
    flags = []
    if not body or sum(len(item["text"]) for item in body) < 100:
        flags.append("little_or_no_text")
    if any(item["column"] == "ambiguous" for item in body):
        flags.append("ambiguous_column_assignment")
    if any(item["qualityFlags"] for item in body):
        flags.append("text_extraction_artifacts")
    return {
        "page": page_number, "width": round(width, 2), "height": round(height, 2),
        "bboxCoordinates": "PDF points from the top-left of the page",
        "layout": layout, "imageCount": len(page.get_images(full=True)),
        "textBlockCount": len(blocks), "bodyCharacterCount": sum(len(item["text"]) for item in body),
        "qualityFlags": flags, "blocks": ordered,
    }


def extract_one(record: dict, pdf_root: Path, destination: Path, force: bool) -> dict:
    target = destination / (record["sha256"][:16] + ".json")
    if target.exists() and not force:
        try:
            cached = json.loads(target.read_text(encoding="utf-8"))
            if cached.get("sha256") == record["sha256"]:
                return {key: cached[key] for key in ("relativePath", "sha256", "status", "pageCount", "bodyCharacterCount", "bodyBlockCount")}
        except (OSError, ValueError, KeyError):
            pass
    result = {
        "relativePath": record["relativePath"], "sha256": record["sha256"],
        "schemaVersion": 1,
        "status": "error", "pageCount": 0, "bodyCharacterCount": 0, "bodyBlockCount": 0,
        "pages": [], "error": "", "reviewStatus": "layout_extracted_unverified",
    }
    try:
        source = pdf_root / Path(record["relativePath"])
        with pymupdf.open(source) as document:
            if document.needs_pass:
                if not document.authenticate(""):
                    result["status"] = "encrypted"
            if result["status"] != "encrypted":
                result["pageCount"] = len(document)
                for index, page in enumerate(document, start=1):
                    try:
                        extracted = extract_page(page, index)
                    except Exception as exc:
                        extracted = {"page": index, "width": 0, "height": 0, "layout": "error", "imageCount": 0,
                                     "textBlockCount": 0, "bodyCharacterCount": 0,
                                     "qualityFlags": ["page_error"], "blocks": [],
                                     "error": f"{type(exc).__name__}: {str(exc)[:200]}"}
                    for block in extracted["blocks"]:
                        block["sourcePdfSha256"] = record["sha256"]
                    result["pages"].append(extracted)
                    result["bodyCharacterCount"] += extracted["bodyCharacterCount"]
                    result["bodyBlockCount"] += sum(block["role"] not in ("header", "footer") for block in extracted["blocks"])
                if result["bodyCharacterCount"] < 100:
                    result["status"] = "image_only_or_unreadable"
                elif sum(page["bodyCharacterCount"] >= 100 for page in result["pages"]) < max(1, result["pageCount"] // 2):
                    result["status"] = "partial_text"
                else:
                    result["status"] = "extracted"
    except Exception as exc:
        result["error"] = f"{type(exc).__name__}: {str(exc)[:240]}"
    save_json(target, result)
    return {key: result[key] for key in ("relativePath", "sha256", "status", "pageCount", "bodyCharacterCount", "bodyBlockCount")}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf-root", type=Path, default=PDF_ROOT)
    parser.add_argument("--output", type=Path, default=DEST)
    parser.add_argument("--limit", type=int, default=0, help="Pilot with the first N inventory rows")
    parser.add_argument("--path", help="Only this exact relativePath")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    inventory = json.loads((PROJECT / "data" / "catalog-inventory.json").read_text(encoding="utf-8"))
    rows = inventory["papers"]
    if args.path:
        rows = [item for item in rows if item["relativePath"] == args.path]
        if not rows:
            parser.error("No inventory PDF matches --path")
    elif args.limit:
        rows = rows[:args.limit]
    summaries = [extract_one(row, args.pdf_root, args.output, args.force) for row in rows]
    counts = {status: sum(row["status"] == status for row in summaries) for status in sorted({row["status"] for row in summaries})}
    manifest = {
        "pdfRoot": str(args.pdf_root), "uniquePdfsProcessed": len(rows), "statuses": counts,
        "bodyBlocks": sum(row["bodyBlockCount"] for row in summaries),
        "bodyCharacters": sum(row["bodyCharacterCount"] for row in summaries),
        "papers": summaries,
    }
    save_json(args.output / "manifest.json", manifest)
    print(json.dumps({key: manifest[key] for key in ("uniquePdfsProcessed", "statuses", "bodyBlocks", "bodyCharacters")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
