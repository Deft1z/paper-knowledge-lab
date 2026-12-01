"""Audit local PDF coverage and website reading content after catalog generation."""

import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
LIBRARY = Path(r"D:\桌面\ai4s\参考论文")
CATALOG = ROOT / "dist" / "data" / "papers.json"
REPORT = ROOT / "data" / "content-audit.json"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    papers = json.loads(CATALOG.read_text(encoding="utf-8"))
    rows = []
    for paper in papers:
        path = LIBRARY / paper["sourcePath"]
        sections = paper.get("sections") or []
        has_chapters = paper["contentStatus"] in ("章节讲解草稿", "章节导读", "逐段精读")
        is_generated = paper["contentStatus"] == "章节讲解草稿"
        chapters_valid = has_chapters and len(sections) >= 2 and all(
            section.get("titleOriginal")
            and len(section.get("overview", "")) >= (80 if is_generated else 25)
            and (section.get("pages") if is_generated else True)
            for section in sections
        )
        rows.append({
            "sourcePath": paper["sourcePath"], "id": paper["id"],
            "fileExists": path.is_file(),
            "hashMatches": path.is_file() and sha256(path) == paper["sha256"],
            "hasSummary": bool(paper.get("summary")) and "待整理" not in paper["summary"],
            "hasDetailedSummary": len(paper.get("summary", "")) >= 100,
            "hasTitleTranslation": bool(paper.get("titleTranslated")),
            "hasAuthors": bool(paper.get("authors")),
            "hasVenue": bool(paper.get("venue")),
            "hasSpecificTags": any(tag not in ("待分类", "研究阅读", "重复文件") for tag in paper.get("tags", [])),
            "sectionCount": len(sections), "contentStatus": paper["contentStatus"],
            "hasChapterGuide": has_chapters,
            "chapterStructureValid": chapters_valid,
        })
    nested = [str(path.relative_to(LIBRARY)) for path in LIBRARY.rglob("*") if path.is_file() and path.parent != LIBRARY]
    catalog_paths = {paper["sourcePath"] for paper in papers}
    local_pdf_paths = {path.relative_to(LIBRARY).as_posix() for path in LIBRARY.rglob("*.pdf")}
    unindexed_pdfs = sorted(local_pdf_paths - catalog_paths)
    catalog_without_local_pdf = sorted(catalog_paths - local_pdf_paths)
    broken_html_links = []
    for html in LIBRARY.glob("*.html"):
        for url in re.findall(r'(?:href|src)="([^"]+)"', html.read_text(encoding="utf-8")):
            parts = urlsplit(url)
            if parts.scheme or parts.netloc or not parts.path or parts.path.startswith("/"):
                continue
            if not (html.parent / unquote(parts.path)).exists():
                broken_html_links.append({"html": html.name, "url": url})
    status = Counter(row["contentStatus"] for row in rows)
    missing = {key: [row["sourcePath"] for row in rows if not row[key]] for key in (
        "fileExists", "hashMatches", "hasSummary", "hasDetailedSummary", "hasTitleTranslation", "hasAuthors", "hasVenue", "hasSpecificTags", "hasChapterGuide", "chapterStructureValid"
    )}
    report = {"paperEntries": len(rows), "statusCounts": status, "nestedFiles": nested,
              "unindexedPdfs": unindexed_pdfs, "catalogWithoutLocalPdf": catalog_without_local_pdf,
              "brokenHtmlLinks": broken_html_links,
              "missing": missing, "rows": rows}
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"entries": len(rows), "statuses": status, "nestedFiles": len(nested),
                      "unindexedPdfs": len(unindexed_pdfs), "catalogWithoutLocalPdf": len(catalog_without_local_pdf),
                      "brokenHtmlLinks": len(broken_html_links),
                      "missingCounts": {key: len(paths) for key, paths in missing.items()}}, ensure_ascii=False))


if __name__ == "__main__":
    main()
