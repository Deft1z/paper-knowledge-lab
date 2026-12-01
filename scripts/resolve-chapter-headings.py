"""Replace unverified chapter-title placeholders with sourced or labeled headings."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import tempfile
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
PRIVATE = DATA / "private-drafts"
TARGET = DATA / "chapter-guides-generated.json"
SCHEMA = {"type": "object", "properties": {"items": {"type": "array", "items": {
    "type": "object", "properties": {
        "id": {"type": "string"}, "titleOriginal": {"type": "string"},
        "titleTranslated": {"type": "string"}, "basis": {"type": "string"},
        "basisPage": {"type": "integer"},
    }, "required": ["id", "titleOriginal", "titleTranslated", "basis", "basisPage"],
    "additionalProperties": False}}}, "required": ["items"], "additionalProperties": False}


def norm(text: str) -> str:
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", text).casefold())


def save(rows):
    temp = TARGET.with_suffix(".tmp")
    with temp.open("w", encoding="utf-8") as out:
        json.dump(rows, out, ensure_ascii=False, indent=2)
        out.write("\n")
        out.flush()
        os.fsync(out.fileno())
    os.replace(temp, TARGET)


def context(row: dict, section: dict) -> tuple[dict, str]:
    path = PRIVATE / "layout" / f"{row['sha256'][:16]}.json"
    layout = json.loads(path.read_text(encoding="utf-8"))
    full = " ".join(block["text"] for page in layout["pages"] for block in page["blocks"])
    pages = section["pages"]
    first, last = min(pages), max(pages)
    candidates = []
    excerpts = []
    for page in layout["pages"]:
        number = page["page"]
        for block in page["blocks"]:
            line = block["text"].strip().replace("\u2003", " ")
            if len(line) < 110 and block["role"] in ("section_heading", "heading_or_label"):
                if not re.search(r"https?://|www\.|doi\.org|^\d+\s*$", line, re.I):
                    candidates.append({"page": number, "text": line})
            elif re.match(r"^(?:第[一二三四五六七八九十\d]+章|Abstract|Introduction|Background|Related Work|Methods?|Results?|Discussion|Conclusion|Data Records|Technical Validation|Usage Notes|Limitations|Code availability)", line, re.I):
                candidates.append({"page": number, "text": line[:75]})
        if first - 4 <= number <= last + 1:
            body = " ".join(block["text"].strip() for block in page["blocks"] if block["role"] not in ("header", "footer"))
            excerpts.append({"page": number, "text": body[:500]})
    near = [item for item in candidates if first - 6 <= item["page"] <= last + 1]
    numbered = [item for item in candidates if re.match(r"^(?:第[一二三四五六七八九十\d]+章|\d+(?:\.\d+)*\s)", item["text"])]
    merged = []
    seen = set()
    for item in [*near, *numbered]:
        key = (item["page"], item["text"])
        if key not in seen:
            merged.append(item)
            seen.add(key)
    return {"id": f"{row['sha256'][:16]}::{section['id']}", "paper": row["relativePath"],
            "currentTitle": section["titleOriginal"], "overview": section["overview"][:430],
            "citedPages": pages, "headingCandidates": merged[:80], "pageExcerpts": excerpts[:10]}, norm(full)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch-size", type=int, default=10)
    parser.add_argument("--limit-batches", type=int, default=0)
    parser.add_argument("--plan", action="store_true")
    args = parser.parse_args()
    guides = json.loads(TARGET.read_text(encoding="utf-8"))
    manifest = {row["relativePath"]: row for row in json.loads((PRIVATE / "manifest.json").read_text(encoding="utf-8"))["papers"]}
    audit_path = DATA / "chapter-guide-audit.json"
    audit = json.loads(audit_path.read_text(encoding="utf-8")) if audit_path.exists() else {}
    unmatched = {(problem["paper"], problem["heading"]) for problem in audit.get("problems", [])
                 if problem["type"] == "heading_not_in_text"}
    work = []
    source_text = {}
    for guide in guides:
        for section in guide["sections"]:
            if "待核" in section["titleOriginal"] or (guide["relativePath"], section["titleOriginal"]) in unmatched:
                item, full = context(manifest[guide["relativePath"]], section)
                work.append(item)
                source_text[item["id"]] = full
    groups = [work[i:i+args.batch_size] for i in range(0, len(work), args.batch_size)]
    groups = groups[:args.limit_batches or None]
    print(json.dumps({"placeholders": len(work), "batches": len(groups)}, ensure_ascii=False), flush=True)
    if args.plan:
        return
    by_id = {f"{row['sha256'][:16]}::{section['id']}": (row, section)
             for row in guides for section in row["sections"]}
    with tempfile.TemporaryDirectory(prefix="heading-repair-") as folder:
        schema = Path(folder) / "schema.json"
        output = Path(folder) / "output.json"
        schema.write_text(json.dumps(SCHEMA), encoding="utf-8")
        for index, group in enumerate(groups, 1):
            prompt = ("你只依据提供的 PDF 标题候选和相关页片段，修正中文论文知识库中未辨认的章节标题。"
                      "若可确认原文标题，basis 写 exact_heading，titleOriginal 原样使用该原文标题，titleTranslated 给中文译名；"
                      "若无法确认原文标题，basis 写 editorial_label，两个标题均用简短、具体的中文内容标题并以‘（内容整理）’结尾。"
                      "绝不能把整理标题冒充原文标题。basisPage 为支持标题的真实 PDF 页码；原样返回所有 id。"
                      "不要修改讲解内容，不要使用工具。\n" + json.dumps(group, ensure_ascii=False))
            command = ["codex", "exec", "--ephemeral", "--sandbox", "read-only", "-m", "gpt-6.2-sol",
                       "-c", "model_reasoning_effort=low", "--output-schema", str(schema), "-o", str(output), "-"]
            process = subprocess.run(command, input=prompt, text=True, encoding="utf-8", capture_output=True,
                                     cwd=ROOT, timeout=600)
            if process.returncode or not output.exists():
                print(json.dumps({"batch": index, "error": process.stderr[-500:]}, ensure_ascii=False), flush=True)
                continue
            returned = json.loads(output.read_text(encoding="utf-8"))["items"]
            if {item["id"] for item in returned} != {item["id"] for item in group}:
                print(json.dumps({"batch": index, "error": "id mismatch"}, ensure_ascii=False), flush=True)
                continue
            invalid = []
            for item in returned:
                guide_row, _ = by_id[item["id"]]
                if not 1 <= item["basisPage"] <= manifest[guide_row["relativePath"]]["pageCount"]:
                    invalid.append(item["id"])
                    continue
                if item["basis"] == "exact_heading":
                    if norm(item["titleOriginal"]) not in source_text[item["id"]]:
                        invalid.append(item["id"])
                elif item["basis"] == "editorial_label":
                    if not item["titleOriginal"].endswith("（内容整理）"):
                        invalid.append(item["id"])
                else:
                    invalid.append(item["id"])
            if invalid:
                print(json.dumps({"batch": index, "invalid": invalid}, ensure_ascii=False), flush=True)
            valid = [item for item in returned if item["id"] not in invalid]
            for item in valid:
                row, section = by_id[item["id"]]
                section["titleOriginal"] = item["titleOriginal"]
                section["titleTranslated"] = item["titleTranslated"]
                section["headingBasis"] = item["basis"]
                if item["basisPage"] not in section["pages"]:
                    section["pages"] = sorted(set([*section["pages"], item["basisPage"]]))
                if item["basis"] == "editorial_label":
                    row["issues"].append(f"{section['id']}：原文标题未能确认，使用内容整理标题。")
            if valid:
                save(guides)
            print(json.dumps({"batch": index, "resolved": len(valid)}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
