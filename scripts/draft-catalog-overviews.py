"""Draft four-layer reading introductions from each PDF's extracted abstract/first pages.

Outputs are original short summaries, not full-paper reviews. Every entry retains
its source scope and unverified status so it cannot be mistaken for a close read.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
DRAFT_ROOT = ROOT / "data/private-drafts"
TARGET = ROOT / "data/reader-overviews-generated.json"
SCHEMA = {
    "type": "object", "properties": {"items": {
        "type": "array", "items": {"type": "object", "properties": {
            "relativePath": {"type": "string"}, "summary": {"type": "string"},
            "problem": {"type": "string"}, "method": {"type": "string"},
            "evidence": {"type": "string"}, "transfer": {"type": "string"},
        }, "required": ["relativePath", "summary", "problem", "method", "evidence", "transfer"],
        "additionalProperties": False}}}, "required": ["items"], "additionalProperties": False,
}


def save(rows: list[dict]) -> None:
    temp = TARGET.with_suffix(".tmp")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(rows, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temp, TARGET)


def evidence_for(row: dict, manifest: dict) -> tuple[str, str]:
    abstract = row.get("abstract", "").strip()
    excerpt = row.get("firstPageExcerpt", "").strip()
    record = manifest.get(row["relativePath"])
    pages = []
    if record:
        layout_path = DRAFT_ROOT / "layout" / (record["sha256"][:16] + ".json")
        if layout_path.exists():
            layout = json.loads(layout_path.read_text(encoding="utf-8"))
            pages = ["\n".join(block["text"] for block in page["blocks"]
                                if block["role"] not in ("header", "footer"))
                     for page in layout.get("pages", [])[:8]]
        path = DRAFT_ROOT / (record["sha256"][:16] + ".json")
        if sum(len(text) for text in pages) < 200 and path.exists():
            extraction = json.loads(path.read_text(encoding="utf-8"))
            pages = [p.get("text", "") for p in extraction.get("pages", [])[:8]]
        if sum(len(text) for text in pages) < 200:
            ocr_path = DRAFT_ROOT / "ocr" / (record["sha256"][:16] + ".json")
            if ocr_path.exists():
                try:
                    ocr = json.loads(ocr_path.read_text(encoding="utf-8"))
                    pages = [p.get("text", "") for p in ocr.get("pages", [])[:8]]
                except (ValueError, OSError):
                    pass
    source = "PDF 元数据摘要及版面文字层" if abstract else "PDF 前八页版面文字层"
    abstract_pages = [(i + 1, text) for i, text in enumerate(pages) if "摘要" in text[:400] or "abstract" in text[:400].lower()]
    selected_pages = abstract_pages[:2] or list(enumerate(pages[:3], start=1))
    context = "\n".join([f"Abstract: {abstract[:2500]}", f"First page: {excerpt[:800]}"] +
                        [f"PDF page {number}: {text[:2500]}" for number, text in selected_pages])
    return source, context[:6500]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--limit-batches", type=int, default=0)
    parser.add_argument("--model", default="gpt-6.2-sol")
    args = parser.parse_args()
    metadata = json.loads((ROOT / "data/catalog-metadata.json").read_text(encoding="utf-8"))
    manifest_rows = json.loads((DRAFT_ROOT / "manifest.json").read_text(encoding="utf-8"))["papers"]
    manifest = {row["relativePath"]: row for row in manifest_rows}
    existing = json.loads(TARGET.read_text(encoding="utf-8")) if TARGET.exists() else []
    by_path = {row["relativePath"]: row for row in existing}
    curated = {row["relativePath"] for row in json.loads((ROOT / "data/reader-overviews.json").read_text(encoding="utf-8"))}
    curated.update({"NeuSym-RAG_ACL2025.pdf", "27_ChatExtract_NatureCommunications_2024.pdf", "24_NJU_Song_2024_NER.pdf"})
    pending = [row for row in metadata if row["relativePath"] not in curated | by_path.keys()]
    groups = [pending[i:i + args.batch_size] for i in range(0, len(pending), args.batch_size)]
    groups = groups[:args.limit_batches or None]
    print(json.dumps({"pendingPapers": len(pending), "scheduledBatches": len(groups)}, ensure_ascii=False), flush=True)
    with tempfile.TemporaryDirectory(prefix="catalog-overviews-") as folder:
        schema_path = Path(folder) / "schema.json"
        schema_path.write_text(json.dumps(SCHEMA), encoding="utf-8")
        for index, group in enumerate(groups, 1):
            inputs = []
            for row in group:
                _, context = evidence_for(row, manifest)
                inputs.append({"relativePath": row["relativePath"], "title": row["titleOriginal"],
                               "evidence": context})
            prompt = (
                "依据下列论文首页/摘要，为每篇写简短中文导读。六个字段：路径、整篇简介、"
                "研究问题、方法、摘要可见的结果证据、对‘文献数据挖掘与结构化抽取’课题的迁移。"
                "每项 1-3 句，具体但简洁；只写输入证据明确支持的内容。若证据不含实验结果，"
                "evidence 写‘所给页未提供可核验的实验指标，需查看正文’。"
                "不要把导读说成全文精读；不要引用未提供的论文内容；不要使用工具。\n"
                + json.dumps(inputs, ensure_ascii=False)
            )
            result_path = Path(folder) / "result.json"
            command = ["codex", "exec", "--ephemeral", "--sandbox", "read-only",
                       "-m", args.model, "-c", "model_reasoning_effort=low",
                       "--output-schema", str(schema_path), "-o", str(result_path), "-"]
            result = subprocess.run(command, input=prompt, text=True, encoding="utf-8",
                                    capture_output=True, cwd=ROOT, timeout=300)
            if result.returncode:
                raise RuntimeError(f"Batch {index}: {result.stderr[-500:]}")
            items = json.loads(result_path.read_text(encoding="utf-8"))["items"]
            produced = {item["relativePath"]: item for item in items}
            if set(produced) != {row["relativePath"] for row in group}:
                raise ValueError(f"Batch {index}: output paths mismatch")
            for row in group:
                item = produced[row["relativePath"]]
                if any(not str(item[key]).strip() for key in ("summary", "problem", "method", "evidence", "transfer")):
                    raise ValueError(f"Batch {index}: empty overview for {row['relativePath']}")
                source, _ = evidence_for(row, manifest)
                by_path[row["relativePath"]] = {
                    "relativePath": row["relativePath"], "summary": item["summary"],
                    "sourceNote": f"导读草稿依据{source}；未核对全文。",
                    "reviewStatus": "codex_draft_unverified",
                    "sections": [
                        {"id": key, "titleOriginal": label, "titleTranslated": label,
                         "overview": item[key], "paragraphs": []}
                        for key, label in (("problem", "研究问题"), ("method", "方法"),
                                           ("evidence", "结果证据"), ("transfer", "对本课题的启发"))
                    ],
                }
            save(list(by_path.values()))
            print(json.dumps({"completedBatch": index, "totalBatches": len(groups),
                              "draftedOverviews": len(by_path)}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
