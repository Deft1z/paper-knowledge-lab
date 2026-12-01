"""Build a local, auditable RAG reading map from the PDF catalog."""

from __future__ import annotations

import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "dist/data/papers.json"
OUTPUT = ROOT / "RAG论文梳理.md"

PRIORITIES = [
    ("NeuSym-RAG_ACL2025.pdf", "系统与 PDF 结构", "同时使用结构化查询、向量检索和页级证据，适合设计 35 表查询与原文回溯。"),
    ("34_OpenScholar_Nature_2026.pdf", "跨论文综合", "研究跨论文检索、综合和引用；适合知识库问答层，不能代替字段抽取评测。"),
    ("36_PaperQA_2023_preprint.pdf", "科学问答基线", "科学论文检索问答智能体，可作为问答任务及证据引用的对比。"),
    ("RET_2024_ACL_2024.acl-long.236.pdf", "长文档检索", "DAPR 将文档上下文纳入段落检索，适合测试论文段落切分和召回。"),
    ("RET_2025_EMNLP_2025.emnlp-main.429.pdf", "结构感知检索", "SEAL 强调长文档结构和元素语义，适合章节、图表、表格联合索引。"),
    ("RET_2025_EMNLP_2025.emnlp-main.436.pdf", "多模态重排", "DocReRank 面向文档页面重排，适合含图表的 PDF 检索。"),
    ("RET_2026_EMNLP_2026.emnlp-main.2613.pdf", "科学检索评测", "SciRerankBench 聚焦科学领域重排器，适合建立领域检索基准。"),
    ("GEN_2024_EMNLP_2024.emnlp-main.178.pdf", "证据抽取", "SEER 在检索后压缩和抽取证据，适合减少无关上下文并保留证据片段。"),
    ("GEN_2025_ACL_2025.acl-long.1062.pdf", "事实忠实性", "FaithfulRAG 处理检索证据与模型既有知识的冲突，适合设计拒答和冲突标记。"),
    ("GEN_2026_EACL_2026.eacl-long.8.pdf", "文本加表格评测", "T2-RAGBench 同时考察文本、表格及检索环节，贴近论文性能表格。"),
    ("RAG_2026_ACL_S2GRAG.pdf", "迭代检索控制", "S2G-RAG 显式判断证据是否充分及还缺什么，适合复杂器件条件查询。"),
    ("基于多智能体检索增强推理的测井领域智能问答系统设计与构建_张翕凯.pdf", "中文系统论文", "与领域知识库、多智能体检索推理和软件系统实现直接相关。"),
]


def relevant(paper: dict) -> bool:
    haystack = " ".join([paper["sourcePath"], paper["titleOriginal"], paper["titleTranslated"], *paper.get("tags", [])]).lower()
    return "rag" in haystack or "检索增强" in haystack


def is_core(paper: dict) -> bool:
    titles = paper["titleOriginal"] + " " + paper["titleTranslated"]
    return bool(re.search(r"(?i)\bRAG\b|retrieval.augmented|检索增强|PaperQA|OpenScholar", titles))


def category(paper: dict) -> str:
    path = paper["sourcePath"]
    if path.startswith("RET_"):
        return "检索与重排组件"
    if path.startswith("GEN_"):
        return "生成、证据与可信性"
    return "系统、基准与领域应用"


def clean(text: str) -> str:
    return str(text or "").replace("|", "\\|").replace("\n", " ").strip()


def main() -> None:
    papers = json.loads(CATALOG.read_text(encoding="utf-8"))
    selected = [paper for paper in papers if relevant(paper)]
    groups = {label: [paper for paper in selected if category(paper) == label]
              for label in ("系统、基准与领域应用", "检索与重排组件", "生成、证据与可信性")}
    lines = [
        "# 本地 RAG 相关论文梳理", "",
        f"基于 `D:/桌面/ai4s/参考论文` 中的 PDF 与 `paper-knowledge-lab` 目录生成。共筛出 **{len(selected)}** 条相关文件；其中 **{sum(map(is_core, selected))}** 条题名明确涉及 RAG、检索增强或科学文献问答，其余为检索、重排、证据抽取等组件研究。题名与摘要的自动编目字段仍需对照 PDF 校对。", "",
        "## 与文献数据挖掘课题最相关的阅读顺序", "",
        "| 顺序 | 论文 | 作用 | 阅读重点 |", "|---:|---|---|---|",
    ]
    for index, (needle, role, reason) in enumerate(PRIORITIES, 1):
        matches = [paper for paper in selected if needle in paper["sourcePath"]]
        if len(matches) != 1:
            raise ValueError(f"Priority match missing or ambiguous: {needle}")
        paper = matches[0]
        display_title = paper["titleOriginal"] if re.search(r"[\u4e00-\u9fff]", paper["titleOriginal"]) else paper["titleTranslated"] or paper["titleOriginal"]
        lines.append(f"| {index} | {clean(display_title)}（{paper['year'] or '年份待核'}） | {role} | {reason} |")
    lines += [
        "", "建议先读 1、4、5、8、10：依次确定 PDF 结构、段落召回、结构检索、证据抽取、文本与表格评测。再读 9、11 设计证据冲突和多步检索；2、3、12 用于问答系统与硕士论文写法。RAG 是检索与解释层；35 表的字段抽取、实体归属和跨论文规范化仍需单独评测。", "",
        "## 相关硕士学位论文", "",
    ]
    theses = [paper for paper in selected if "硕士" in paper.get("venue", "")]
    for paper in theses:
        lines.append(f"- **{clean(paper['titleOriginal'])}**｜{paper['year'] or '年份待核'}｜{clean(paper['venue'])}｜`{paper['sourcePath']}`")
    lines += ["", "## 全量相关文件", "", "分类依据：`RET_`/`GEN_` 文件名前缀与其余系统、基准、应用；其中部分论文只研究 RAG 的某一组件，不能直接当作完整 RAG 系统。", ""]
    for label, rows in groups.items():
        lines += [f"### {label}（{len(rows)}）", "", "| 原题 | 年份 | 来源 | 关联 | 本地相对路径 |", "|---|---:|---|---|---|"]
        for paper in sorted(rows, key=lambda row: (-(int(row["year"]) if str(row["year"]).isdigit() else 0), row["sourcePath"])):
            lines.append(f"| {clean(paper['titleOriginal'])} | {paper['year'] or '待核'} | {clean(paper['venue'])} | {'RAG 主题' if is_core(paper) else '相关组件/应用'} | `{paper['sourcePath']}` |")
        lines.append("")
    OUTPUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"total": len(selected), "core": sum(map(is_core, selected)),
                      "groups": {key: len(value) for key, value in groups.items()},
                      "theses": len(theses), "output": str(OUTPUT)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
