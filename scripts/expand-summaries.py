"""Create fuller Chinese paper introductions from chapter guides, with resumable output."""

import argparse
import json
import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
TARGET = DATA / "summaries-expanded.json"
SCHEMA = {"type": "object", "properties": {"papers": {"type": "array", "items": {
    "type": "object", "properties": {"sha256": {"type": "string"}, "summary": {"type": "string"}},
    "required": ["sha256", "summary"], "additionalProperties": False}}},
    "required": ["papers"], "additionalProperties": False}


def save(rows):
    temp = TARGET.with_suffix(".tmp")
    with temp.open("w", encoding="utf-8") as out:
        json.dump(rows, out, ensure_ascii=False, indent=2)
        out.write("\n")
        out.flush()
        os.fsync(out.fileno())
    os.replace(temp, TARGET)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--limit-batches", type=int, default=0)
    parser.add_argument("--plan", action="store_true")
    args = parser.parse_args()
    guides = json.loads((DATA / "chapter-guides-generated.json").read_text(encoding="utf-8"))
    known_hashes = {row["sha256"] for row in guides}
    for shard in (DATA / "private-drafts").glob("chapter-shard-*.json"):
        for row in json.loads(shard.read_text(encoding="utf-8")):
            if row["sha256"] not in known_hashes:
                guides.append(row)
                known_hashes.add(row["sha256"])
    catalog = json.loads((ROOT / "dist" / "data" / "papers.json").read_text(encoding="utf-8"))
    by_hash = {row["sha256"]: row for row in catalog}
    existing = json.loads(TARGET.read_text(encoding="utf-8")) if TARGET.exists() else []
    done = {row["sha256"] for row in existing}
    pending = [row for row in guides if row["sha256"] not in done and len(by_hash[row["sha256"]]["summary"]) < 100]
    groups = [pending[i:i+args.batch_size] for i in range(0, len(pending), args.batch_size)]
    groups = groups[:args.limit_batches or None]
    print(json.dumps({"pending": len(pending), "batches": len(groups), "already": len(existing)}, ensure_ascii=False), flush=True)
    if args.plan:
        return
    with tempfile.TemporaryDirectory(prefix="summary-guide-") as folder:
        schema = Path(folder) / "schema.json"
        output = Path(folder) / "output.json"
        schema.write_text(json.dumps(SCHEMA), encoding="utf-8")
        for index, group in enumerate(groups, 1):
            inputs = [{"sha256": row["sha256"], "title": by_hash[row["sha256"]]["titleOriginal"],
                       "existingSummary": by_hash[row["sha256"]]["summary"],
                       "chapters": [{"title": section["titleOriginal"], "explanation": section["overview"]}
                                    for section in row["sections"]]} for row in group]
            prompt = ("依据下面的论文中文章节讲解草稿，为每篇写 110—180 个汉字的整体简介。"
                      "概括研究问题、主要方法、实际报告的结果及适用边界；避免重复章节目录。"
                      "只依据输入，不添加论文未给出的数字、数据集或结论。"
                      "这是面向软件工程研究生的知识库介绍，语言具体清晰。"
                      "原样返回 SHA-256，不要使用工具。\n" + json.dumps(inputs, ensure_ascii=False))
            command = ["codex", "exec", "--ephemeral", "--sandbox", "read-only", "-m", "gpt-6.2-sol",
                       "-c", "model_reasoning_effort=low", "--output-schema", str(schema), "-o", str(output), "-"]
            process = subprocess.run(command, input=prompt, text=True, encoding="utf-8", capture_output=True,
                                     cwd=ROOT, timeout=600)
            if process.returncode or not output.exists():
                print(json.dumps({"batch": index, "error": process.stderr[-500:]}, ensure_ascii=False), flush=True)
                continue
            rows = json.loads(output.read_text(encoding="utf-8"))["papers"]
            expected = {row["sha256"] for row in group}
            valid = {row["sha256"]: row for row in rows
                     if row.get("sha256") in expected and len(row.get("summary", "")) >= 100}
            if valid:
                existing.extend(valid.values())
                save(existing)
            print(json.dumps({"batch": index, "completed": len(existing),
                              "accepted": len(valid), "rejected": len(expected - valid.keys())}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
