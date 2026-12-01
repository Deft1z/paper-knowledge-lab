"""Check chapter drafts against the source PDF inventory and extracted text."""

import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
PRIVATE = DATA / "private-drafts"


def norm(text: str) -> str:
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", text).casefold())


def main() -> None:
    guides = json.loads((DATA / "chapter-guides-generated.json").read_text(encoding="utf-8"))
    known_paths = {item["relativePath"] for item in guides}
    for shard in PRIVATE.glob("chapter-shard-*.json"):
        for item in json.loads(shard.read_text(encoding="utf-8")):
            if item["relativePath"] not in known_paths:
                guides.append(item)
                known_paths.add(item["relativePath"])
    manifest = json.loads((PRIVATE / "manifest.json").read_text(encoding="utf-8"))["papers"]
    by_path = {item["relativePath"]: item for item in manifest}
    problems = []
    counts = Counter()
    for item in guides:
        path = item["relativePath"]
        row = by_path.get(path)
        if not row or row["sha256"] != item["sha256"]:
            problems.append({"paper": path, "type": "source_mismatch"})
            continue
        layout_path = PRIVATE / "layout" / f"{row['sha256'][:16]}.json"
        layout = json.loads(layout_path.read_text(encoding="utf-8"))
        text = norm(" ".join(block["text"] for page in layout["pages"] for block in page["blocks"]))
        if len(item["sections"]) < 2:
            problems.append({"paper": path, "type": "too_few_sections", "count": len(item["sections"])})
        seen = set()
        for section in item["sections"]:
            counts["sections"] += 1
            title = section["titleOriginal"]
            title_key = norm(title)
            if title_key in seen:
                problems.append({"paper": path, "type": "duplicate_heading", "heading": title})
            seen.add(title_key)
            if "待核" in title:
                problems.append({"paper": path, "type": "placeholder_heading", "heading": title, "pages": section["pages"]})
            elif section.get("headingBasis") == "editorial_label":
                counts["editorialHeadings"] += 1
            elif title_key not in text:
                problems.append({"paper": path, "type": "heading_not_in_text", "heading": title, "pages": section["pages"]})
            if len(section["overview"]) < 80:
                problems.append({"paper": path, "type": "short_explanation", "heading": title, "length": len(section["overview"])})
            if not section.get("pages") or any(page < 1 or page > row["pageCount"] for page in section["pages"]):
                problems.append({"paper": path, "type": "invalid_page_citation", "heading": title, "pages": section.get("pages")})
    counts["papers"] = len(guides)
    report = {"counts": counts, "problemCounts": Counter(p["type"] for p in problems), "problems": problems}
    (DATA / "chapter-guide-audit.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"counts": counts, "problemCounts": report["problemCounts"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
