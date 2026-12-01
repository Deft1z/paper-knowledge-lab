"""Create resumable local bilingual reading drafts with the user's Codex session.

Drafts are private and unverified. Review against the PDF before publishing.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import subprocess
import tempfile
from pathlib import Path
from threading import Lock


PROJECT = Path(__file__).resolve().parent.parent
DRAFT_ROOT = PROJECT / "data" / "private-drafts"
SCHEMA = {
    "type": "object",
    "properties": {
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "translation": {"type": "string"},
                    "explanation": {"type": "string"},
                    "issues": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["id", "translation", "explanation", "issues"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["items"],
    "additionalProperties": False,
}


def split_text(text: str, limit: int):
    text = text.strip()
    while text:
        if len(text) <= limit:
            yield text
            break
        boundary = text.rfind("\n", limit // 2, limit)
        if boundary < 0:
            boundary = text.rfind(" ", limit // 2, limit)
        if boundary < 0:
            boundary = limit
        yield text[:boundary].strip()
        text = text[boundary:].strip()


def save(path: Path, data: object) -> None:
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        handle.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


def generate_group(group: list[dict], schema_path: Path, model: str, source_mode: str) -> list[dict]:
    boundary_note = (
        "这些是按 PDF 版面定位的段落候选，可能含标题、图注或表格，不保证边界完全准确；"
        "保留页码和坐标的可核查性，不要把它说成已核对的逐段翻译。"
        if source_mode == "layout_blocks" else
        "这是按页切出的文本块，不保证是完整自然段；不要把它说成已核对的逐段翻译。"
    )
    prompt = (
        "你正在为用户的个人论文知识库编写中文精读草稿。只依据下面的 PDF 提取文字。"
        "每个文本块分别给出完整、忠实的中文翻译，以及面向软件工程研究生的详细讲解：说明术语、方法步骤、数字的含义及其适用范围。"
        "讲解聚焦内容与研究意义，页码和页面坐标已在输入元数据中，无需在讲解中机械复述。"
        "遇到双栏错序、OCR 错误、表格或图像缺失，写入 issues；不要猜补。"
        + boundary_note
        + "不要使用工具，不要读取其他文件。返回满足 JSON Schema 的对象，items 必须与输入 id 一一对应。\n"
        + json.dumps(group, ensure_ascii=False)
    )
    with tempfile.TemporaryDirectory(prefix="codex-reading-") as temp_dir:
        result_file = Path(temp_dir) / "result.json"
        command = [
            "codex", "exec", "--ephemeral", "--sandbox", "read-only",
            "-m", model, "-c", "model_reasoning_effort=low",
            "--output-schema", str(schema_path), "-o", str(result_file), "-",
        ]
        process = subprocess.run(command, input=prompt, text=True, encoding="utf-8", capture_output=True, cwd=PROJECT, timeout=300)
        if process.returncode:
            raise RuntimeError(f"Codex exit {process.returncode}: {process.stderr[-600:]}")
        if not result_file.exists():
            raise RuntimeError("Codex returned no structured result")
        items = json.loads(result_file.read_text(encoding="utf-8"))["items"]
    by_id = {item["id"]: item for item in items}
    if len(by_id) != len(group) or set(by_id) != {item["id"] for item in group}:
        raise ValueError("Codex response block ids do not match input")
    for item in by_id.values():
        if not item["translation"].strip() or not item["explanation"].strip():
            raise ValueError("Codex response lacks translation or explanation")
    return [by_id[item["id"]] for item in group]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--path", required=True, help="Exact relativePath in the PDF inventory")
    parser.add_argument("--model", default="gpt-6.2-sol")
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--chunk-chars", type=int, default=1000)
    parser.add_argument("--layout", action="store_true", help="Use PDF layout blocks with page and bounding box as paragraph candidates")
    parser.add_argument("--group-size", type=int, default=3)
    parser.add_argument("--pages", type=int, default=0, help="Only first N PDF pages; zero means every page")
    parser.add_argument("--limit-groups", type=int, default=0, help="Pilot with only the first N pending groups")
    args = parser.parse_args()
    manifest = json.loads((DRAFT_ROOT / "manifest.json").read_text(encoding="utf-8"))
    row = next((item for item in manifest["papers"] if item["relativePath"] == args.path), None)
    if row is None:
        parser.error("Paper is not in the full-text manifest")
    extraction = json.loads((DRAFT_ROOT / (row["sha256"][:16] + ".json")).read_text(encoding="utf-8"))
    ocr_path = DRAFT_ROOT / "ocr" / (row["sha256"][:16] + ".json")
    if ocr_path.exists():
        ocr = json.loads(ocr_path.read_text(encoding="utf-8"))
        if len(ocr["pages"]) == row["pageCount"]:
            extraction = ocr
    if extraction["status"] not in ("extracted", "partial_text", "ocr_draft"):
        if not ocr_path.exists():
            parser.error(f"No readable text or OCR draft: {extraction['status']}")
        extraction = json.loads(ocr_path.read_text(encoding="utf-8"))
        if len(extraction["pages"]) != row["pageCount"]:
            parser.error(f"OCR still incomplete: {len(extraction['pages'])}/{row['pageCount']} pages")
    if args.layout:
        layout_path = DRAFT_ROOT / "layout" / (row["sha256"][:16] + ".json")
        if not layout_path.exists():
            parser.error("No layout extraction for this PDF")
        layout = json.loads(layout_path.read_text(encoding="utf-8"))
        if layout["sha256"] != row["sha256"]:
            parser.error("Layout PDF hash mismatch")
        extracted_pages = {page["page"]: page for page in extraction["pages"]}
        blocks = []
        for page in layout["pages"][:args.pages or None]:
            page_blocks = [
                {"id": block["id"], "page": page["page"], "original": block["text"],
                 "bbox": block["bbox"], "role": block["role"],
                 "qualityFlags": block["qualityFlags"]}
                for block in page["blocks"]
                if block["role"] not in ("header", "footer") and block["text"].strip()
            ]
            fallback = extracted_pages.get(page["page"], {}).get("text", "")
            if sum(len(block["original"]) for block in page_blocks) < 100 and len(fallback) > 100:
                page_blocks = [
                    {"id": f"p{page['page']}-ocr-b{index}", "page": page["page"],
                     "original": chunk, "bbox": None, "role": "ocr_text",
                     "qualityFlags": ["ocr_unverified"]}
                    for index, chunk in enumerate(split_text(fallback, args.chunk_chars), 1)
                ]
            blocks.extend(page_blocks)
        source_mode = "layout_blocks"
    else:
        blocks = [
            {"id": f"p{page['page']}-b{index}", "page": page["page"], "original": text}
            for page in extraction["pages"][:args.pages or None]
            for index, text in enumerate(split_text(page["text"], args.chunk_chars), start=1)
        ]
        source_mode = "character_chunks"
    target = DRAFT_ROOT / ("codex-layout-generated" if args.layout else "codex-generated") / (row["sha256"][:16] + ".json")
    target.parent.mkdir(parents=True, exist_ok=True)
    draft = json.loads(target.read_text(encoding="utf-8")) if target.exists() else {
        "relativePath": args.path, "sha256": row["sha256"],
        "reviewStatus": "codex_draft_unverified", "chunkChars": args.chunk_chars,
        "sourceMode": source_mode,
        "blocks": {}, "errors": {},
    }
    if draft["sha256"] != row["sha256"]:
        raise ValueError("Draft PDF hash mismatch")
    if draft.get("sourceMode", "character_chunks") != source_mode:
        raise ValueError("Draft source mode mismatch")
    if not args.layout and draft.get("chunkChars", 1000) != args.chunk_chars:
        raise ValueError("Draft uses a different --chunk-chars setting; preserve its existing block IDs")
    draft["plannedBlockCount"] = len(blocks)
    pending = [block for block in blocks if block["id"] not in draft["blocks"]]
    groups = [pending[index:index + args.group_size] for index in range(0, len(pending), args.group_size)]
    groups = groups[:args.limit_groups or None]
    schema_path = DRAFT_ROOT / "reading-output-schema.json"
    save(schema_path, SCHEMA)
    lock = Lock()

    def run(group: list[dict]) -> str:
        group_id = group[0]["id"]
        try:
            results = generate_group(group, schema_path, args.model, source_mode)
            with lock:
                for original, result in zip(group, results):
                    draft["blocks"][original["id"]] = {
                        **original, "translation": result["translation"].strip(),
                        "explanation": result["explanation"].strip(),
                        "issues": result["issues"], "reviewStatus": "codex_draft_unverified",
                    }
                draft["errors"].pop(group_id, None)
                save(target, draft)
            return "ok"
        except Exception as exc:
            with lock:
                draft["errors"][group_id] = f"{type(exc).__name__}: {str(exc)[:500]}"
                save(target, draft)
            return "error"

    print(json.dumps({"paper": args.path, "allBlocks": len(blocks), "pendingBlocks": len(pending), "scheduledGroups": len(groups)}, ensure_ascii=False), flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        for index, status in enumerate(pool.map(run, groups), start=1):
            print(json.dumps({"finishedGroups": index, "totalGroups": len(groups), "status": status, "completedBlocks": len(draft["blocks"])}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
