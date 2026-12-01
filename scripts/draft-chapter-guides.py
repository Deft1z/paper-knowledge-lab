"""Draft source-linked chapter guides from the complete PDF text layer with Codex.

Each guide remains an unverified draft. The script resumes by source path and PDF
hash, and never publishes raw copyrighted full text.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PRIVATE = ROOT / "data" / "private-drafts"
TARGET = ROOT / "data" / "chapter-guides-generated.json"
SCHEMA = {
    "type": "object", "properties": {"papers": {"type": "array", "items": {
        "type": "object", "properties": {
            "relativePath": {"type": "string"}, "sha256": {"type": "string"},
            "sections": {"type": "array", "items": {"type": "object", "properties": {
                "titleOriginal": {"type": "string"}, "titleTranslated": {"type": "string"},
                "overview": {"type": "string"}, "pages": {"type": "array", "items": {"type": "integer"}},
            }, "required": ["titleOriginal", "titleTranslated", "overview", "pages"], "additionalProperties": False}},
            "issues": {"type": "array", "items": {"type": "string"}},
        }, "required": ["relativePath", "sha256", "sections", "issues"], "additionalProperties": False},
    }}, "required": ["papers"], "additionalProperties": False,
}
SECTION_PREFIX = re.compile(
    r"^(Abstract|Introduction|Background\s*(?:&|and)\s*Summary|Related Work|Background|"
    r"Methods?|Methodology|Materials and Methods|Experimental Setup|Experiments?|Evaluation|"
    r"Results?(?:\s+and\s+Discussion)?|Discussion|Conclusions?|Limitations?|Future Work|"
    r"Data Records|Technical Validation|Usage Notes|Code Availability|Implementation|"
    r"Case Stud(?:y|ies)|Dataset|Framework|System Design)\b", re.I,
)
CHINESE_CHAPTER = re.compile(r"^第[一二三四五六七八九十百\d]+章\s*[^。；，\n]{0,90}")


def save(rows: list[dict], target: Path = TARGET) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_suffix(".tmp")
    with temp.open("w", encoding="utf-8") as out:
        json.dump(rows, out, ensure_ascii=False, indent=2)
        out.write("\n")
        out.flush()
        os.fsync(out.fileno())
    os.replace(temp, target)


def evidence(row: dict) -> dict:
    sha = row["sha256"][:16]
    layout_path = PRIVATE / "layout" / f"{sha}.json"
    data = json.loads(layout_path.read_text(encoding="utf-8")) if layout_path.exists() else None
    pages = []
    if data and data.get("pages"):
        for page in data["pages"]:
            blocks = [block for block in page["blocks"] if block["role"] not in ("header", "footer")]
            heads = [block["text"].strip() for block in blocks
                     if block["role"] in ("section_heading", "heading_or_label") and len(block["text"].strip()) < 130]
            for block in blocks:
                first = block["text"].strip().replace("\u2003", " ")
                match = SECTION_PREFIX.match(first) or CHINESE_CHAPTER.match(first)
                if match:
                    heads.append(match.group(0).strip())
            heads = list(dict.fromkeys(heads))
            body = "\n".join(block["text"].strip() for block in blocks if block["text"].strip())
            pages.append((page["page"], heads[:12], body))
    if not pages or sum(len(body) for _, _, body in pages) < 300:
        for candidate in [PRIVATE / "ocr" / f"{sha}.json", PRIVATE / f"{sha}.json"]:
            if candidate.exists():
                raw = json.loads(candidate.read_text(encoding="utf-8"))
                if raw.get("pages") and sum(len(page.get("text", "")) for page in raw["pages"]) > 300:
                    pages = [(page["page"], [], page.get("text", "")) for page in raw["pages"]]
                    break
    if not pages:
        return {"relativePath": row["relativePath"], "sha256": row["sha256"], "error": "没有可读文字"}
    max_pages = 75
    if len(pages) > max_pages:
        indices = sorted(set([0, len(pages)-1] + [round(i*(len(pages)-1)/(max_pages-1)) for i in range(max_pages)]))
        pages = [pages[i] for i in indices]
    per_page = max(240, min(1400, 24000 // len(pages)))
    excerpts = []
    for number, heads, body in pages:
        excerpt = body[:int(per_page * .78)]
        if len(body) > per_page:
            excerpt += " … " + body[-int(per_page * .22):]
            excerpts.append({"page": number, "headingCandidates": heads[:20], "excerpt": excerpt})
    return {"relativePath": row["relativePath"], "sha256": row["sha256"],
            "pageCount": row["pageCount"], "pageEvidence": excerpts}


def run_group(group: list[dict], model: str) -> list[dict]:
    prompt = (
        "你为用户的中文学术论文知识库撰写逐章节讲解草稿。只使用给定 PDF 全篇按页抽出的章节线索和正文片段。"
        "每篇识别原文实际存在的主要章节/部分，通常 4—8 节；硕士论文可按章，期刊论文可按 Introduction/Methods/Results/Discussion。"
        "每节写 120—220 个汉字的具体讲解：说明研究问题、方法步骤、实验发现及局限中本节真正涉及的内容；"
        "引用 1—4 个确实支持本节讲解的 PDF 页码。标题原文必须可从证据辨认；如线索不足，使用‘第 N 部分（标题待核）’，"
        "并在 issues 说明。不要虚构数据、指标、实验结果或未提供的章节内容。"
        "不要把参考文献、页眉、图注误当章节。输出全部输入论文，路径和 SHA 必须原样返回；不要使用工具。\n"
        + json.dumps(group, ensure_ascii=False)
    )
    with tempfile.TemporaryDirectory(prefix="chapter-guide-") as folder:
        schema = Path(folder) / "schema.json"
        output = Path(folder) / "output.json"
        schema.write_text(json.dumps(SCHEMA), encoding="utf-8")
        command = ["codex", "exec", "--ephemeral", "--sandbox", "read-only", "-m", model,
                   "-c", "model_reasoning_effort=low", "--output-schema", str(schema), "-o", str(output), "-"]
        process = subprocess.run(command, input=prompt, capture_output=True, text=True,
                                 encoding="utf-8", cwd=ROOT, timeout=600)
        if process.returncode or not output.exists():
            raise RuntimeError(f"Codex exit {process.returncode}: {process.stderr[-800:]}")
        result = json.loads(output.read_text(encoding="utf-8"))["papers"]
    if {item["relativePath"] for item in result} != {item["relativePath"] for item in group}:
        raise ValueError("Response paper paths do not match input")
    by_path = {item["relativePath"]: item for item in group}
    for item in result:
        original = by_path[item["relativePath"]]
        if item["sha256"] != original["sha256"]:
            raise ValueError("PDF hash does not match")
        for section in item["sections"]:
            if not section["titleOriginal"].strip() or not section["overview"].strip():
                raise ValueError("Empty chapter title or overview")
            if any(p < 1 or p > original["pageCount"] for p in section["pages"]):
                raise ValueError("Page citation outside PDF")
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--limit-batches", type=int, default=0)
    parser.add_argument("--model", default="gpt-6.2-sol")
    parser.add_argument("--plan", action="store_true")
    parser.add_argument("--redo-placeholders", action="store_true", help="Rebuild only guides with unverified section headings")
    parser.add_argument("--shard-count", type=int, default=1)
    parser.add_argument("--shard-index", type=int, default=0)
    args = parser.parse_args()
    if args.shard_count < 1 or not 0 <= args.shard_index < args.shard_count:
        parser.error("Invalid shard index/count")
    if args.redo_placeholders and args.shard_count != 1:
        parser.error("Placeholder redo must run without sharding")
    manifest = json.loads((PRIVATE / "manifest.json").read_text(encoding="utf-8"))["papers"]
    target = TARGET if args.shard_count == 1 else PRIVATE / f"chapter-shard-{args.shard_index}.json"
    existing = json.loads(target.read_text(encoding="utf-8")) if target.exists() else []
    global_rows = json.loads(TARGET.read_text(encoding="utf-8")) if args.shard_count != 1 and TARGET.exists() else []
    done = {(row["relativePath"], row["sha256"]) for row in [*existing, *global_rows]}
    redo_paths = {row["relativePath"] for row in existing
                  if any("待核" in section["titleOriginal"] for section in row["sections"])}
    catalog = json.loads((ROOT / "dist" / "data" / "papers.json").read_text(encoding="utf-8"))
    curated = {row["sourcePath"] for row in catalog if row.get("contentStatus") in ("逐段精读", "章节导读")}
    rows = [row for index, row in enumerate(manifest) if index % args.shard_count == args.shard_index and row["relativePath"] not in curated and (
        row["relativePath"] in redo_paths if args.redo_placeholders else
        (row["relativePath"], row["sha256"]) not in done)]
    groups = [rows[i:i+args.batch_size] for i in range(0, len(rows), args.batch_size)]
    groups = groups[:args.limit_batches or None]
    print(json.dumps({"pending": len(rows), "batches": len(groups), "already": len(existing)}, ensure_ascii=False), flush=True)
    if args.plan:
        return
    for index, group in enumerate(groups, start=1):
        inputs = [evidence(row) for row in group]
        try:
            outputs = run_group(inputs, args.model)
            for item in outputs:
                item["reviewStatus"] = "codex_chapter_draft_unverified"
                item["sections"] = [{"id": f"chapter-{j}", **section, "paragraphs": []}
                                    for j, section in enumerate(item["sections"], 1)]
            replaced = {item["relativePath"] for item in outputs}
            existing = [item for item in existing if item["relativePath"] not in replaced]
            existing.extend(outputs)
            save(existing, target)
            print(json.dumps({"batch": index, "completed": len(existing), "paths": [x["relativePath"] for x in outputs]}, ensure_ascii=False), flush=True)
        except Exception as exc:
            print(json.dumps({"batch": index, "error": str(exc), "paths": [x["relativePath"] for x in group]}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
