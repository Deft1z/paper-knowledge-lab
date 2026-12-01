"""Recover titles obscured by filename-only PDF metadata from cover pages.

Only explicit titles are recorded. Results remain reviewable in title-corrections.json.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "data/title-corrections.json"
SCHEMA = {"type": "object", "properties": {"items": {"type": "array", "items": {
    "type": "object", "properties": {"relativePath": {"type": "string"},
    "titleOriginal": {"type": "string"}, "evidencePage": {"type": "integer"}},
    "required": ["relativePath", "titleOriginal", "evidencePage"],
    "additionalProperties": False}}}, "required": ["items"], "additionalProperties": False}


def save(rows: list[dict]) -> None:
    temp = TARGET.with_suffix(".tmp")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(rows, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temp, TARGET)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch-size", type=int, default=10)
    parser.add_argument("--limit-batches", type=int, default=0)
    parser.add_argument("--model", default="gpt-6.2-sol")
    args = parser.parse_args()
    metadata = json.loads((ROOT / "data/catalog-metadata.json").read_text(encoding="utf-8"))
    inventory = json.loads((ROOT / "data/catalog-inventory.json").read_text(encoding="utf-8"))["papers"]
    hashes = {row["relativePath"]: row["sha256"] for row in inventory}
    existing = json.loads(TARGET.read_text(encoding="utf-8"))
    by_path = {row["relativePath"]: row for row in existing}
    pending = [row for row in metadata if "文件名" in row.get("metadataStatus", {}).get("title", "")
               and row["relativePath"] not in by_path]
    groups = [pending[i:i + args.batch_size] for i in range(0, len(pending), args.batch_size)]
    groups = groups[:args.limit_batches or None]
    print(json.dumps({"pending": len(pending), "batches": len(groups)}, ensure_ascii=False), flush=True)
    with tempfile.TemporaryDirectory(prefix="cover-titles-") as folder:
        schema_path = Path(folder) / "schema.json"
        schema_path.write_text(json.dumps(SCHEMA), encoding="utf-8")
        for index, group in enumerate(groups, 1):
            inputs = []
            for row in group:
                digest = hashes.get(row["relativePath"])
                layout = json.loads((ROOT / "data/private-drafts/layout" / f"{digest[:16]}.json").read_text(encoding="utf-8")) if digest else {}
                pages = [{"page": page["page"], "text": "\n".join(block["text"] for block in page["blocks"])[:2000]}
                         for page in layout.get("pages", [])[:3]]
                inputs.append({"relativePath": row["relativePath"], "filenameTitle": row["titleOriginal"],
                               "firstPageExcerpt": row.get("firstPageExcerpt", "")[:600], "pages": pages})
            prompt = (
                "从每篇 PDF 封面/首页文字中提取明确印出的论文原题，去掉作者、学校、日期、‘题目’等标签，"
                "保留原语言。若三页内无法确认，titleOriginal 返回空串、evidencePage 返回 0。"
                "只依据给出的文字，不猜测，不使用工具。返回路径、原题和 PDF 页码。\n"
                + json.dumps(inputs, ensure_ascii=False)
            )
            output = Path(folder) / "result.json"
            command = ["codex", "exec", "--ephemeral", "--sandbox", "read-only",
                       "-m", args.model, "-c", "model_reasoning_effort=low",
                       "--output-schema", str(schema_path), "-o", str(output), "-"]
            result = subprocess.run(command, input=prompt, text=True, encoding="utf-8",
                                    capture_output=True, cwd=ROOT, timeout=300)
            if result.returncode:
                raise RuntimeError(f"Batch {index}: {result.stderr[-500:]}")
            items = json.loads(output.read_text(encoding="utf-8"))["items"]
            produced = {item["relativePath"]: item for item in items}
            if set(produced) != {row["relativePath"] for row in group}:
                raise ValueError(f"Batch {index}: path mismatch")
            for row in group:
                item = produced[row["relativePath"]]
                title = item["titleOriginal"].strip()
                page = item["evidencePage"]
                if title and 1 <= page <= 3:
                    by_path[row["relativePath"]] = {"relativePath": row["relativePath"],
                                                    "titleOriginal": title,
                                                    "evidence": f"PDF 第 {page} 页封面（自动提取，待核对）"}
            save(list(by_path.values()))
            print(json.dumps({"completedBatch": index, "corrections": len(by_path)}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
