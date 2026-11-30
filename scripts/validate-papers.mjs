import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";

const root = resolve(import.meta.dirname, "..");
const papers = JSON.parse(readFileSync(resolve(root, "dist/data/papers.json"), "utf8"));
const problems = [];
const paperIds = new Set();
const requiredText = (value, label) => {
  if (typeof value !== "string" || !value.trim()) problems.push(`${label} 不能为空`);
};

if (!Array.isArray(papers) || papers.length === 0) problems.push("论文目录必须是非空数组");
for (const [paperIndex, paper] of (Array.isArray(papers) ? papers : []).entries()) {
  const label = `论文 ${paperIndex + 1}`;
  for (const field of ["id", "titleOriginal", "type", "summary"]) {
    requiredText(paper[field], `${label}.${field}`);
  }
  if (paper.year && paper.year !== "待核" && (!Number.isInteger(Number(paper.year)) || Number(paper.year) < 1900 || Number(paper.year) > 2027)) problems.push(`${label}.year 必须是有效年份或待核`);
  if (paperIds.has(paper.id)) problems.push(`${label}.id 重复：${paper.id}`);
  paperIds.add(paper.id);
  if (!Array.isArray(paper.authors)) problems.push(`${label}.authors 必须是数组`);
  if (!Array.isArray(paper.tags)) problems.push(`${label}.tags 必须是数组`);
  if (!Array.isArray(paper.sections)) problems.push(`${label}.sections 必须是数组`);
  if (paper.paperUrl && !paper.paperUrl.startsWith("https://")) problems.push(`${label}.paperUrl 应为 HTTPS 来源`);
  if (paper.sourcePath && !paper.sourcePath.toLowerCase().endsWith(".pdf")) problems.push(`${label}.sourcePath 应指向 PDF`);
  if (paper.pdfUrl?.startsWith("./") && !existsSync(resolve(root, "dist", paper.pdfUrl))) {
    problems.push(`${label}.pdfUrl 指向的本地文件不存在：${paper.pdfUrl}`);
  }
  if (paper.pdfUrl?.startsWith("./") && !paper.licenseUrl) problems.push(`${label} 分发 PDF 时须注明许可证`);

  const sectionIds = new Set();
  const paragraphIds = new Set();
  for (const [sectionIndex, section] of (paper.sections || []).entries()) {
    const sectionLabel = `${label}.sections[${sectionIndex}]`;
    for (const field of ["id", "titleOriginal", "titleTranslated", "overview"]) requiredText(section[field], `${sectionLabel}.${field}`);
    if (sectionIds.has(section.id)) problems.push(`${sectionLabel}.id 重复：${section.id}`);
    sectionIds.add(section.id);
    for (const [paragraphIndex, paragraph] of (section.paragraphs || []).entries()) {
      const paragraphLabel = `${sectionLabel}.paragraphs[${paragraphIndex}]`;
      for (const field of ["id", "original", "translation", "explanation"]) requiredText(paragraph[field], `${paragraphLabel}.${field}`);
      if (paragraphIds.has(paragraph.id)) problems.push(`${paragraphLabel}.id 重复：${paragraph.id}`);
      paragraphIds.add(paragraph.id);
      if (!Number.isInteger(Number(paragraph.page)) || Number(paragraph.page) < 1) problems.push(`${paragraphLabel}.page 必须是正整数`);
    }
  }
  console.log(`${paper.id}: ${paper.sections?.length || 0} 章，${paragraphIds.size} 段双语精读`);
}

if (problems.length) {
  for (const problem of problems) console.error(`- ${problem}`);
  process.exitCode = 1;
} else {
  console.log("论文目录检查通过。");
}
