"""Translate catalog titles using the current Codex account, with resumable batches.

The source metadata is sometimes a filename fallback. Such entries remain marked
as unverified; a translated fallback must not be presented as a verified title.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "data" / "title-translations.json"
SCHEMA = {
    "type": "object",
    "properties": {"items": {"type": "array", "items": {"type": "object", "properties": {
        "relativePath": {"type": "string"}, "translatedTitle": {"type": "string"},
    }, "required": ["relativePath", "translatedTitle"], "additionalProperties": False}}},
    "required": ["items"], "additionalProperties": False,
}


def save(data: list[dict]) -> None:
    temp = TARGET.with_suffix(".tmp")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temp, TARGET)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch-size", type=int, default=20)
    parser.add_argument("--limit-batches", type=int, default=0)
    parser.add_argument("--model", default="gpt-6.2-sol")
    args = parser.parse_args()
    metadata = json.loads((ROOT / "data/catalog-metadata.json").read_text(encoding="utf-8"))
    catalog = json.loads((ROOT / "dist/data/papers.json").read_text(encoding="utf-8"))
    catalog_translated = {paper["sourcePath"] for paper in catalog if paper.get("titleTranslated")}
    existing = json.loads(TARGET.read_text(encoding="utf-8")) if TARGET.exists() else []
    by_path = {row["relativePath"]: row for row in existing}
    pending = [row for row in metadata if row["relativePath"] not in catalog_translated and row["relativePath"] not in by_path]
    groups = [pending[i:i + args.batch_size] for i in range(0, len(pending), args.batch_size)]
    if args.limit_batches:
        groups = groups[:args.limit_batches]
    print(json.dumps({"pendingTitles": len(pending), "scheduledBatches": len(groups)}, ensure_ascii=False), flush=True)
    with tempfile.TemporaryDirectory(prefix="catalog-titles-") as folder:
        schema_path = Path(folder) / "schema.json"
        schema_path.write_text(json.dumps(SCHEMA), encoding="utf-8")
        for index, group in enumerate(groups, 1):
            rows = [{"relativePath": row["relativePath"], "title": row["titleOriginal"],
                     "titleSource": row.get("metadataStatus", {}).get("title", "待核对"),
                     "firstPageExcerpt": row.get("firstPageExcerpt", "")[:400]} for row in group]
            prompt = (
                "为论文知识库翻译题目。英文原题译成简洁准确的中文；中文原题则译成英文。"
                "先检查首页摘录能否确认题目；若原题是文件名兜底、作者加题名或有 OCR 噪声，"
                "可依据首页明确题名修正。不能确认时只翻译给出的题名，禁止编造。"
                "逐条输出 relativePath 和 translatedTitle，不要工具。\n"
                + json.dumps(rows, ensure_ascii=False)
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
            translated = {item["relativePath"]: item["translatedTitle"].strip() for item in items}
            if set(translated) != {row["relativePath"] for row in group} or not all(translated.values()):
                raise ValueError(f"Batch {index}: translation paths or values mismatch")
            for row in group:
                by_path[row["relativePath"]] = {
                    "relativePath": row["relativePath"],
                    "titleTranslated": translated[row["relativePath"]],
                    "reviewStatus": "codex_draft_unverified",
                }
            save(list(by_path.values()))
            print(json.dumps({"completedBatch": index, "totalBatches": len(groups),
                              "translatedTitles": len(by_path)}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
