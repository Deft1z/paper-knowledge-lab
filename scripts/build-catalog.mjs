import { createHash } from "node:crypto";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";

const root = resolve(import.meta.dirname, "..");
const read = (path) => JSON.parse(readFileSync(resolve(root, path), "utf8"));
const curated = read("data/curated-papers.json");
const inventory = read("data/catalog-inventory.json");
const metadata = read("data/catalog-metadata.json");
const metadataEnriched = read("data/catalog-metadata-enriched.json");
const sources = read("data/catalog-sources.json");
const readerOverviews = read("data/reader-overviews.json");
const generatedOverviewPath = "data/reader-overviews-generated.json";
const generatedOverviews = existsSync(resolve(root, generatedOverviewPath)) ? read(generatedOverviewPath) : [];
const chapterGuidePath = "data/chapter-guides-generated.json";
const chapterGuides = existsSync(resolve(root, chapterGuidePath)) ? read(chapterGuidePath) : [];
const chapterByHash = new Map(chapterGuides.map((item) => [item.sha256, item]));
const expandedSummaryPath = "data/summaries-expanded.json";
const expandedSummaries = existsSync(resolve(root, expandedSummaryPath)) ? read(expandedSummaryPath) : [];
const expandedByHash = new Map(expandedSummaries.map((item) => [item.sha256, item.summary]));
const titleTranslations = read("data/title-translations.json");
const titleCorrections = read("data/title-corrections.json");
const polymerAnalysis = read("data/polymer-deep-analysis.json");
const tableAnalysis = read("data/pdftablebench-qa.json");
const byPath = (items) => new Map(items.map((item) => [item.relativePath, item]));
const metadataByPath = byPath(metadata);
const metadataEnrichedByPath = byPath(metadataEnriched);
const sourcesByPath = byPath(sources.papers || []);
const inventoryByPath = byPath(inventory.papers || []);
const overviewsByPath = byPath(readerOverviews);
const generatedOverviewsByPath = byPath(generatedOverviews);
const titlesByPath = byPath(titleTranslations);
const titleCorrectionsByPath = byPath(titleCorrections);
const analysisByPath = new Map([
  [polymerAnalysis.relativePath, {
    summary: polymerAnalysis.overview,
    sourceNote: polymerAnalysis.reviewScope,
    sections: polymerAnalysis.evidenceBasedInsights.map((note, index) => ({
      id: `verified-note-${index + 1}`,
      titleOriginal: note.topic,
      titleTranslated: note.topic,
      overview: `${note.explanation}（核对页码：${note.pages.join("、")}）`,
      paragraphs: [],
    })),
  }],
  [tableAnalysis.relativePath, {
    sourceNote: `研究笔记依据 PDF 第 ${tableAnalysis.mainTextPages.join("、")} 页；表格和公式仍需结合原 PDF 阅读。`,
    sections: Object.entries(tableAnalysis.readingNotes).map(([key, explanation], index) => ({
      id: `verified-note-${index + 1}`,
      titleOriginal: ({ problem: "研究问题", method: "方法", results: "实验结果", projectTransfer: "对本课题的启发" })[key] || key,
      titleTranslated: ({ problem: "研究问题", method: "方法", results: "实验结果", projectTransfer: "对本课题的启发" })[key] || key,
      overview: explanation,
      paragraphs: [],
    })),
  }],
]);
if (overviewsByPath.size !== readerOverviews.length) throw Error("摘要导读存在重复路径");
for (const path of overviewsByPath.keys()) {
  if (!inventoryByPath.has(path)) throw Error(`摘要导读找不到本地 PDF：${path}`);
}
const curatedPaths = new Map([
  ["neusym-rag-2025", "NeuSym-RAG_ACL2025.pdf"],
  ["polak-morgan-chatextract-2024", "27_ChatExtract_NatureCommunications_2024.pdf"],
  ["nju-song-ner-2024", "24_NJU_Song_2024_NER.pdf"],
]);
const normalize = (value) => typeof value === "string" ? value.trim() : "";
const isHttp = (value) => /^https:\/\//i.test(value || "");
const CCF_2026 = "https://scdm-shu.github.io/ccf/2026-CCF-Ranking.pdf";
function publicationLevel(venue, path, recorded) {
  const existing = normalize(recorded);
  if (existing && !/待核对|待确认/.test(existing)) return { level: existing, source: "" };
  const combined = `${venue} ${path}`;
  if (/硕士|博士|学位论文/.test(venue)) return { level: "学位论文（无会议级别）", source: "" };
  if (/findings|industry|workshop|companion/i.test(combined)) return { level: "附属论文集（不等同主会）", source: "" };
  if (/arxiv|preprint/i.test(venue)) return { level: "预印本（未正式定级）", source: "" };
  if (/^TACL\b/i.test(venue)) return { level: "期刊论文（无会议级别）", source: "" };
  if (/SIGMOD/i.test(path) && /Proceedings of the ACM on Management of Data/i.test(venue)) {
    return { level: "SIGMOD论文集（对应CCF 2026 A类会议）", source: CCF_2026 };
  }
  const ranking = [
    [/^NAACL\b/i, "B"], [/^EMNLP\b/i, "B"], [/^ACL\b/i, "A"],
    [/^ICLR\b/i, "A"], [/^ICML\b/i, "A"], [/^NeurIPS\b/i, "A"],
    [/^KDD\b/i, "A"], [/^AAAI\b/i, "A"], [/^ACM SIGMOD\b/i, "A"],
    [/^SIGIR\b/i, "A"], [/^WWW\b/i, "A"],
  ].find(([pattern]) => pattern.test(venue));
  if (ranking) return { level: `CCF 2026 ${ranking[1]}类会议`, source: CCF_2026 };
  if (/^PVLDB\b/i.test(venue)) return { level: "VLDB论文集（对应CCF 2026 A类会议）", source: CCF_2026 };
  if (/^(?:AACL|EACL)\b/i.test(venue)) return { level: "会议论文（级别待核）", source: "" };
  if (/Nature|Scientific Data|npj |Journal|Reports|Materials|Transactions|Communications/i.test(venue)) {
    return { level: "期刊论文（无会议级别）", source: "" };
  }
  return { level: existing || "级别待核", source: "" };
}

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
  const enriched = metadataEnrichedByPath.get(path) || {};
  const source = sourcesByPath.get(path) || {};
  const overview = overviewsByPath.get(path) || generatedOverviewsByPath.get(path) || {};
  const titleDraft = titlesByPath.get(path) || {};
  const titleCorrection = titleCorrectionsByPath.get(path) || {};
  const analysis = analysisByPath.get(path) || {};
  const chapter = chapterByHash.get(file.sha256) || {};
  const title = normalize(titleCorrection.titleOriginal) || normalize(meta.titleOriginal) || normalize(file.title) || file.fileName;
  const authors = Array.isArray(overview.authors) && overview.authors.length ? overview.authors :
    Array.isArray(enriched.authors) && enriched.authors.length ? enriched.authors :
    Array.isArray(meta.authors) ? meta.authors.filter((value) => normalize(value)) : [];
  const sections = Array.isArray(chapter.sections) && chapter.sections.length
    ? chapter.sections.map((section) => ({ ...section, overview: `${section.overview}（PDF 第 ${section.pages.join("、")} 页）` }))
    : [...(Array.isArray(overview.sections) ? overview.sections : []), ...(analysis.sections || [])];
  const parsedYear = Number(meta.year);
  const year = Number.isInteger(parsedYear) && parsedYear >= 1900 && parsedYear <= 2027 ? parsedYear : "";
  const venueFromPath = ["NAACL", "EACL", "AACL", "TACL"].find((name) =>
    new RegExp(`(?:^|[/_])${name}(?:[_./0-9]|$)`, "i").test(path)) || "";
  const venue = venueFromPath && /^(ACL(?: \d{4})?|待核对)?$/i.test(normalize(overview.venue) || normalize(enriched.venue) || normalize(meta.venue))
    ? `${venueFromPath}${year ? ` ${year}` : ""}`
    : normalize(overview.venue) || normalize(enriched.venue) || normalize(meta.venue);
  const level = publicationLevel(venue, path, meta.level);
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
    titleTranslated: normalize(titleCorrection.titleTranslated) || normalize(overview.titleTranslated) || normalize(meta.titleTranslated) || normalize(titleDraft.titleTranslated),
    titleTranslationStatus: titleDraft.titleTranslated && !titleCorrection.titleTranslated && !overview.titleTranslated && !meta.titleTranslated ? "自动翻译，待核对" : "",
    year,
    type: "论文",
    venue,
    level: level.level,
    authors,
    paperUrl: isHttp(overview.paperUrl) ? overview.paperUrl : isHttp(source.officialUrl) ? source.officialUrl : "",
    pdfUrl: /^\.\/papers\/[A-Za-z0-9_.-]+\.pdf$/.test(overview.pdfUrl || "") ? overview.pdfUrl : isHttp(overview.pdfUrl) ? overview.pdfUrl : isHttp(source.pdfUrl) ? source.pdfUrl : "",
    license: normalize(overview.license),
    licenseUrl: isHttp(overview.licenseUrl) ? overview.licenseUrl : "",
    tags: [...new Set([...(file.tags || []), ...(duplicateOf ? ["重复文件"] : [])])],
    summary: normalize(analysis.summary) || normalize(expandedByHash.get(file.sha256)) || normalize(overview.summary) || "目录已收录，详细内容与逐段讲解待整理。",
    sourceNote: [note,
      chapter.sections?.length && overview.reviewStatus === "codex_draft_unverified" ? "" : normalize(overview.sourceNote),
      normalize(analysis.sourceNote),
      expandedByHash.has(file.sha256) ? "整篇简介依据章节讲解草稿整理，尚待人工复核。" : "",
      chapter.sections?.length ? "章节讲解草稿依据 PDF 全文按页抽取的章节线索和正文片段，页码可核查，尚待逐篇人工复核。" : "",
      chapter.sections?.some((section) => section.headingBasis === "editorial_label") ? "标有‘内容整理’的部分为知识库整理标题，原文小节标题未能确认。" : "",
      level.source ? `会议级别按 CCF 2026 目录：${level.source}。` : "",
      enriched.evidence?.length ? `作者/来源依据：${enriched.evidence.join("；")}。` : ""].filter(Boolean).join(" "),
    sections,
    sourcePath: path,
    sha256: file.sha256,
    sizeBytes: file.sizeBytes,
    pageCount: file.pageCount,
    contentStatus: sections.some((section) => section.paragraphs?.length) ? "逐段精读" :
      chapter.sections?.length ? "章节讲解草稿" :
      sections.length ? overview.reviewStatus === "codex_draft_unverified" ? "导读草稿" : "摘要导读" : "目录收录",
    metadataStatus: {...(meta.metadataStatus || {}), ...(titleCorrection.titleOriginal ? {title: titleCorrection.evidence} : {})},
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
console.log(`目录生成：${result.length} 条，${inventory.counts.uniquePdfs} 个唯一 PDF，${duplicates.length} 个重复文件；核对导读 ${readerOverviews.length} 篇，自动导读草稿 ${generatedOverviews.length} 篇。`);
