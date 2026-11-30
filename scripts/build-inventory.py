"""Inventory local reference PDFs without copying or publishing their contents."""

from __future__ import annotations

import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

from pypdf import PdfReader

SOURCE = Path(r"D:\桌面\ai4s\参考论文")
OUTPUT = Path(r"D:\桌面\ai4s\paper-knowledge-lab\data\catalog-inventory.json")
DOI = re.compile(r"\b10\.\d{4,9}/[A-Za-z0-9._;()/:+-]+", re.IGNORECASE)


def title_from_name(stem: str) -> str:
    name = re.sub(r"^(?:\d{1,3}_|(?:RAG|MA|IE|DB|EVAL|RET|KG|AGENT)_\d{4}_)", "", stem, flags=re.I)
    name = re.sub(r"[_-]+", " ", name).strip()
    return re.sub(r"\s+", " ", name)


def tags_for(relative: Path) -> list[str]:
    s = relative.as_posix().casefold()
    tags: list[str] = []
    rules = [
        ("rag", "RAG"), ("检索增强", "RAG"),
        ("多智能体", "多智能体"), ("multi agent", "多智能体"), ("ma_", "多智能体"),
        ("数据挖掘", "数据挖掘"), ("文献信息抽取", "信息抽取"),
        ("信息抽取", "信息抽取"), ("extraction", "信息抽取"), ("ie_", "信息抽取"),
        ("hgcdte", "红外器件"), ("红外", "红外器件"),
        ("ner", "命名实体识别"), ("命名实体", "命名实体识别"),
        ("知识图谱", "知识图谱"), ("kg_", "知识图谱"),
        ("机器学习", "机器学习"), ("ml_", "机器学习"),
        ("数据治理", "数据治理"), ("db_", "数据库"),
    ]
    for needle, tag in rules:
        if needle in s and tag not in tags:
            tags.append(tag)
    if "近五年顶会顶刊" in s or "开题重设计" in s:
        tags.append("研究阅读")
    if not tags:
        tags.append("待分类")
    return tags


def inspect(path: Path) -> dict:
    relative = path.relative_to(SOURCE)
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    result: dict = {
        "relativePath": relative.as_posix(),
        "fileName": path.name,
        "sizeBytes": path.stat().st_size,
        "sha256": digest.hexdigest(),
        "title": title_from_name(path.stem),
        "titleSource": "filename",
        "authors": [],
        "pageCount": None,
        "doi": None,
        "sourceUrl": None,
        "tags": tags_for(relative),
        "pdfReadStatus": "ok",
    }
    shortcut = path.with_suffix(".url")
    if shortcut.exists():
        match = re.search(r"^URL=(.+)$", shortcut.read_text(encoding="utf-8-sig", errors="replace"), re.M)
        if match:
            result["sourceUrl"] = match.group(1).strip()
    try:
        reader = PdfReader(path, strict=False)
        result["pageCount"] = len(reader.pages)
        meta = reader.metadata or {}
        title = str(meta.get("/Title") or "").strip()
        if 8 <= len(title) <= 180 and not re.search(r"^(untitled|microsoft|article|paper|1)$", title, re.I):
            result["title"] = re.sub(r"\s+", " ", title)
            result["titleSource"] = "pdf_metadata"
        author = str(meta.get("/Author") or "").strip()
        if author and len(author) <= 300 and author.lower() not in {"unknown", "admin", "user"}:
            result["authors"] = [re.sub(r"\s+", " ", author)]
        first = reader.pages[0].extract_text() or "" if reader.pages else ""
        match = DOI.search(first[:20000])
        if match:
            doi = match.group(0).rstrip(".,;:)")
            result["doi"] = doi
            if not result["sourceUrl"]:
                result["sourceUrl"] = f"https://doi.org/{doi}"
    except Exception as exc:
        result["pdfReadStatus"] = f"{type(exc).__name__}: {str(exc)[:120]}"
    return result


def main() -> None:
    paths = sorted(SOURCE.rglob("*.pdf"), key=lambda p: p.as_posix().casefold())
    inspected: list[dict] = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = {pool.submit(inspect, path): path for path in paths}
        for future in as_completed(futures):
            inspected.append(future.result())
    inspected.sort(key=lambda p: p["relativePath"].casefold())
    by_hash: dict[str, dict] = {}
    papers: list[dict] = []
    duplicates: list[dict] = []
    for item in inspected:
        prior = by_hash.get(item["sha256"])
        if prior:
            duplicates.append({"relativePath": item["relativePath"], "duplicateOf": prior["relativePath"], "sha256": item["sha256"]})
            continue
        item["id"] = f"local-{item['sha256'][:16]}"
        by_hash[item["sha256"]] = item
        papers.append(item)
    url_only: list[dict] = []
    for path in sorted(SOURCE.rglob("*.url")):
        if path.with_suffix(".pdf").exists():
            continue
        match = re.search(r"^URL=(.+)$", path.read_text(encoding="utf-8-sig", errors="replace"), re.M)
        if match:
            url_only.append({"fileName": path.name, "title": title_from_name(path.stem), "url": match.group(1).strip()})
    payload = {
        "generatedAt": datetime.now().astimezone().isoformat(timespec="seconds"),
        "sourceRoot": SOURCE.as_posix(),
        "counts": {"pdfFiles": len(paths), "uniquePdfs": len(papers), "duplicateFiles": len(duplicates), "urlOnly": len(url_only)},
        "papers": papers,
        "duplicates": duplicates,
        "urlOnly": url_only,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload["counts"], ensure_ascii=False))
    print("catalog:", OUTPUT)
    print("pdf read failures:", sum(p["pdfReadStatus"] != "ok" for p in papers))
    print("source urls:", sum(bool(p["sourceUrl"]) for p in papers))


if __name__ == "__main__":
    main()
