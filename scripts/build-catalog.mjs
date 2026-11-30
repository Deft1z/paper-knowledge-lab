import { createHash } from "node:crypto";
import { readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";

const root = resolve(import.meta.dirname, "..");
const read = (path) => JSON.parse(readFileSync(resolve(root, path), "utf8"));
const curated = read("data/curated-papers.json");
const inventory = read("data/catalog-inventory.json");
const metadata = read("data/catalog-metadata.json");
const sources = read("data/catalog-sources.json");
const byPath = (items) => new Map(items.map((item) => [item.relativePath, item]));
const metadataByPath = byPath(metadata);
const sourcesByPath = byPath(sources.papers || []);
const inventoryByPath = byPath(inventory.papers || []);
const curatedPaths = new Map([
  ["neusym-rag-2025", "NeuSym-RAG_ACL2025.pdf"],
  ["polak-morgan-chatextract-2024", "27_ChatExtract_NatureCommunications_2024.pdf"],
  ["nju-song-ner-2024", "24_NJU_Song_2024_NER.pdf"],
]);
const normalize = (value) => typeof value === "string" ? value.trim() : "";
const isHttp = (value) => /^https:\/\//i.test(value || "");

const curatedOutput = curated.map((paper) => {
  const sourcePath = curatedPaths.get(paper.id);
  if (!sourcePath || !inventoryByPath.has(sourcePath)) throw Error(`缺少精读论文来源：${paper.id}`);
  const file = inventoryByPath.get(sourcePath);
  return {
    ...paper,
    sourcePath,
    sha256: file.sha256,
    sizeBytes: file.sizeBytes,
    pageCount: file.pageCount,
    contentStatus: (paper.sections || []).some((section) => section.paragraphs?.length) ? "逐段精读" : "章节导读",
  };
});
const curatedSourcePaths = new Set(curatedOutput.map((paper) => paper.sourcePath));

function createEntry(file, duplicateOf = "") {
  const path = file.relativePath;
  const meta = metadataByPath.get(path) || {};
  const source = sourcesByPath.get(path) || {};
  const title = normalize(meta.titleOriginal) || normalize(file.title) || file.fileName;
  const authors = Array.isArray(meta.authors) ? meta.authors.filter((value) => normalize(value)) : [];
  const parsedYear = Number(meta.year);
  const year = Number.isInteger(parsedYear) && parsedYear >= 1900 && parsedYear <= 2027 ? parsedYear : "";
  const suffix = duplicateOf ? `-dup-${createHash("sha256").update(path).digest("hex").slice(0, 8)}` : "";
  const note = [
    "本条由本地 PDF 目录自动编目；元数据尚待逐篇人工核对。",
    `本地文件：${path}。`,
    year ? "" : "年份待核。",
    duplicateOf ? `此文件与 ${duplicateOf} 内容完全相同（SHA-256 校验）。` : "",
    source.evidence?.length ? "原文入口依据已有项目资料关联，访问状态可能变化。" : "",
  ].filter(Boolean).join("");
  return {
    id: `local-${file.sha256.slice(0, 16)}${suffix}`,
    titleOriginal: title,
    titleTranslated: normalize(meta.titleTranslated),
    year,
    type: "论文",
    venue: normalize(meta.venue),
    level: normalize(meta.level),
    authors,
    paperUrl: isHttp(source.officialUrl) ? source.officialUrl : "",
    pdfUrl: isHttp(source.pdfUrl) ? source.pdfUrl : "",
    license: "",
    licenseUrl: "",
    tags: [...new Set([...(file.tags || []), ...(duplicateOf ? ["重复文件"] : [])])],
    summary: "目录已收录，详细内容与逐段讲解待整理。",
    sourceNote: note,
    sections: [],
    sourcePath: path,
    sha256: file.sha256,
    sizeBytes: file.sizeBytes,
    pageCount: file.pageCount,
    contentStatus: "目录收录",
    metadataStatus: meta.metadataStatus || {},
    ...(duplicateOf ? { duplicateOf } : {}),
  };
}

const generated = inventory.papers
  .filter((item) => !curatedSourcePaths.has(item.relativePath))
  .map((item) => createEntry(item));
const duplicates = (inventory.duplicates || []).map((item) => {
  const original = inventoryByPath.get(item.duplicateOf);
  if (!original) throw Error(`重复文件的原件不存在：${item.relativePath}`);
  return createEntry({ ...original, relativePath: item.relativePath, fileName: item.relativePath.split("/").at(-1) }, item.duplicateOf);
});
const result = [...curatedOutput, ...generated, ...duplicates];
const seenIds = new Set();
const seenPaths = new Set();
for (const paper of result) {
  if (seenIds.has(paper.id)) throw Error(`重复 ID：${paper.id}`);
  if (seenPaths.has(paper.sourcePath)) throw Error(`重复路径：${paper.sourcePath}`);
  seenIds.add(paper.id);
  seenPaths.add(paper.sourcePath);
}
if (result.length !== inventory.counts.pdfFiles || seenPaths.size !== inventory.counts.pdfFiles) {
  throw Error(`文件覆盖不完整：生成 ${result.length} / 清单 ${inventory.counts.pdfFiles}`);
}
writeFileSync(resolve(root, "dist/data/papers.json"), JSON.stringify(result, null, 2) + "\n", "utf8");
console.log(`目录生成：${result.length} 条，${inventory.counts.uniquePdfs} 个唯一 PDF，${duplicates.length} 个重复文件；精读 ${curatedOutput.length} 篇。`);
