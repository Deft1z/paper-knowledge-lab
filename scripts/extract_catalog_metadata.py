"""Best-effort metadata extraction for the local reference-PDF catalog.

The output preserves provenance and leaves uncertain bibliographic fields blank.
"""

from __future__ import annotations

import concurrent.futures
import json
import re
import sys
from pathlib import Path

from pypdf import PdfReader


ROOT = Path(r"D:\桌面\ai4s\参考论文")
DEST = Path(r"D:\桌面\ai4s\paper-knowledge-lab\data\catalog-metadata.json")
VENUES = ["NeurIPS", "ICLR", "ICML", "ACL", "EMNLP", "NAACL", "AAAI", "KDD", "WWW", "SIGIR", "PVLDB", "Nature Communications", "Nature", "Science", "npj Computational Materials", "Scientific Data"]
BAD_META = ("microsoft word", "untitled", "unknown", "document", "latex", "arxiv", "untitled document", "powerpoint", "article title")


def clean(value: object) -> str:
    if value is None:
        return ""
    return re.sub(r"\s+", " ", str(value).replace("\x00", " ")).strip()


def good_title(value: str) -> bool:
    low = value.casefold()
    return 8 <= len(value) <= 240 and not any(low == x or low.startswith(x + " -") for x in BAD_META) and not re.fullmatch(r"[a-z0-9_-]+\.pdf", low)


def file_title(path: Path) -> str:
    title = re.sub(r"^\d{1,3}[_\s-]+", "", path.stem)
    title = re.sub(r"^(?:RET|IE|MA|DB|EVAL|GEN|RAG|KG|LLM|MAT|SYS)[_-](?:20\d\d[_-])?", "", title, flags=re.I)
    title = re.sub(r"(?:[_-](?:ACL|EMNLP|NAACL|ICLR|ICML|NeurIPS|NPG|Nature|PDF))?[_-]20\d\d", " ", title, flags=re.I)
    title = re.sub(r"[_-]+", " ", title)
    return clean(title)


def chinese_title(text: str) -> str:
    match = re.search(r"(?:论文题目|题\s*目)\s*[:：]\s*([^\n]{4,100})(?:\n([^\n]{2,60}))?", text[:4500])
    if not match:
        return ""
    first = clean(match.group(1))
    second = clean(match.group(2))
    if second and not re.search(r"(?:作者|学号|专业|导师|学校|密级|论文|学位)", second) and len(first + second) < 100:
        first += second
    return first if re.search(r"[\u3400-\u9fff]", first) else ""


def acl_title_author(text: str) -> tuple[str, str]:
    """Recover title/author line from an ACL Anthology first-page layout."""
    if "Association for Computational Linguistics" not in text[:500]:
        return "", ""
    lines = [clean(line) for line in text.splitlines() if clean(line)]
    marker = next((i for i, line in enumerate(lines[:8]) if re.search(r"©\s*20\d\d", line)), -1)
    if marker < 0:
        return "", ""
    after = [line for line in lines[marker + 1: marker + 10] if not re.fullmatch(r"\d{1,6}", line)]
    title_lines: list[str] = []
    author_line = ""
    for index, line in enumerate(after):
        next_line = after[index + 1] if index + 1 < len(after) else ""
        if re.fullmatch(r"(?i)abstract", line) or re.search(r"@|\b(?:University|Institute|Department|School|College)\b", line):
            break
        many_names = bool(re.search(r"(?:,|\band\b|&).*[A-Z][a-z]+\s+[A-Z][a-z]+", line))
        single_name = bool(re.fullmatch(r"[A-Z][a-z]+\s+[A-Z][a-z]+", line)) and bool(re.search(r"(?i)\b(?:University|Institute|Department|School|College|Abstract)\b", next_line))
        numbered_names = bool(re.search(r"[A-Z][a-z]+\s+[A-Z][a-z]+\d", line))
        if title_lines and (many_names or single_name or numbered_names):
            author_line = line
            break
        title_lines.append(line)
        if len(title_lines) >= 3:
            break
    title = clean(" ".join(title_lines))
    return (title if good_title(title) else ""), author_line


def abstract_from(text: str) -> str:
    match = re.search(r"(?im)^\s*(?:abstract|摘\s*要)\s*[:：]?\s*$", text)
    if not match:
        match = re.search(r"(?i)\bAbstract\s*[:：]\s*", text)
    if not match:
        return ""
    tail = text[match.end(): match.end() + 2800]
    tail = re.split(r"(?im)^\s*(?:keywords?|key words|关键词|1\s*introduction|i\.?\s*introduction|1\s*引言|第一章)\s*[:：]?", tail, maxsplit=1)[0]
    return clean(tail)[:900]


def extract(path: Path) -> dict:
    rel = path.relative_to(ROOT).as_posix()
    record = {
        "relativePath": rel,
        "titleOriginal": "",
        "titleTranslated": "",
        "authors": [],
        "year": None,
        "venue": "",
        "level": "待核对",
        "abstract": "",
        "firstPageExcerpt": "",
        "doi": "",
        "pdfPages": None,
        "metadataStatus": {},
    }
    try:
        reader = PdfReader(str(path), strict=False)
        meta = reader.metadata or {}
        record["pdfPages"] = len(reader.pages)
        text = "\n".join((reader.pages[i].extract_text() or "") for i in range(min(2, len(reader.pages))))
        page1 = (reader.pages[0].extract_text() or "") if len(reader.pages) else ""
        record["firstPageExcerpt"] = clean(page1)[:700]

        title_meta = clean(meta.get("/Title"))
        title_cn = chinese_title(page1)
        title_acl, author_acl = acl_title_author(page1)
        if good_title(title_meta):
            record["titleOriginal"] = title_meta
            record["metadataStatus"]["title"] = "PDF 元数据"
        elif title_cn:
            record["titleOriginal"] = title_cn
            record["metadataStatus"]["title"] = "首页题名"
        elif title_acl:
            record["titleOriginal"] = title_acl
            record["metadataStatus"]["title"] = "ACL 首页题名"
        else:
            record["titleOriginal"] = file_title(path)
            record["metadataStatus"]["title"] = "文件名推断，待核对"

        author_meta = clean(meta.get("/Author"))
        if author_meta and len(author_meta) < 180 and not re.search(r"(?i)^(?:admin|user|anonymous|microsoft|springer|elsevier|author|unknown|arxiv)", author_meta):
            parts = re.split(r"\s*;\s*|\s+and\s+|\s*&\s*", author_meta)
            record["authors"] = [clean(x) for x in parts if clean(x)]
            record["metadataStatus"]["authors"] = "PDF 元数据；可能只含首位作者"
        else:
            match = re.search(r"作者姓名\s*[:：]\s*([^\s\n]{2,20})", page1)
            if match:
                record["authors"] = [match.group(1)]
                record["metadataStatus"]["authors"] = "首页作者字段"
            elif author_acl:
                record["authors"] = [re.sub(r"(?<=\w)\d+[∗*†‡]?(?=\b|,|\s)", "", author_acl)]
                record["metadataStatus"]["authors"] = "ACL 首页作者行，待分词核对"
            else:
                record["metadataStatus"]["authors"] = "待核对"

        year_match = re.search(r"(?<!\d)(20(?:1[5-9]|2\d))(?!\d)", path.name)
        if year_match:
            record["year"] = int(year_match.group(1))
            record["metadataStatus"]["year"] = "文件名推断"
        else:
            date_meta = clean(meta.get("/CreationDate"))
            candidate = re.search(r"D:(20\d\d)", date_meta) or re.search(r"(?<!\d)(20(?:1[5-9]|2\d))(?!\d)", page1[:1500])
            if candidate:
                record["year"] = int(candidate.group(1))
                record["metadataStatus"]["year"] = "PDF 日期或首页"
            else:
                record["metadataStatus"]["year"] = "待核对"

        doi_match = re.search(r"10\.\d{4,9}/[\w.()/:;-]+", text[:5000], re.I)
        if doi_match:
            record["doi"] = doi_match.group(0).rstrip(".,;) ")
        venue_hit = next((v for v in VENUES if re.search(re.escape(v), rel, re.I)), "")
        if venue_hit:
            record["venue"] = venue_hit
            record["metadataStatus"]["venue"] = "文件路径推断，待核对"
        else:
            subject = clean(meta.get("/Subject"))
            venue_hit = next((v for v in VENUES if re.search(re.escape(v), subject, re.I)), "")
            if venue_hit:
                record["venue"] = venue_hit
                record["metadataStatus"]["venue"] = "PDF 元数据"
            else:
                record["metadataStatus"]["venue"] = "待核对"
        record["abstract"] = abstract_from(text)
        record["metadataStatus"]["abstract"] = "PDF 首页提取" if record["abstract"] else "待核对"
    except Exception as exc:
        record["titleOriginal"] = file_title(path)
        record["metadataStatus"] = {"error": f"{type(exc).__name__}: {str(exc)[:140]}", "title": "文件名推断，待核对"}
    return record


def main() -> None:
    files = sorted(ROOT.rglob("*.pdf"))
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
        records = list(executor.map(extract, files))
    DEST.parent.mkdir(parents=True, exist_ok=True)
    DEST.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"files": len(files), "records": len(records), "metadata_titles": sum(r["metadataStatus"].get("title") == "PDF 元数据" for r in records), "title_needs_review": sum("待核对" in r["metadataStatus"].get("title", "") for r in records), "authors_found": sum(bool(r["authors"]) for r in records), "abstracts_found": sum(bool(r["abstract"]) for r in records), "errors": sum("error" in r["metadataStatus"] for r in records)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
