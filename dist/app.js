const DATA_URL = "./data/papers.json";
const STORAGE_KEY = "paper-knowledge-lab:v1";

const $ = (selector) => document.querySelector(selector);
const escapeHtml = (value = "") => String(value).replace(/[&<>"']/g, (character) => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
}[character]));

function loadNotebook() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}");
    return {
      notes: saved.notes && typeof saved.notes === "object" ? saved.notes : {},
      comments: saved.comments && typeof saved.comments === "object" ? saved.comments : {},
      annotations: saved.annotations && typeof saved.annotations === "object" ? saved.annotations : {},
      customTags: saved.customTags && typeof saved.customTags === "object" ? saved.customTags : {}
    };
  } catch {
    return { notes: {}, comments: {}, annotations: {}, customTags: {} };
  }
}

const state = {
  papers: [],
  paperId: new URLSearchParams(location.search).get("paper"),
  filterTags: new Set(),
  search: "",
  view: "read",
  noteTarget: "paper",
  annotationDraft: null,
  notebook: loadNotebook()
};

let noteSaveTimer;
let toastTimer;
let localPdfFiles = new Map();
let localPdfUrls = new Map();
const pathKey = (path) => String(path || "").replaceAll("\\", "/").normalize("NFC").toLocaleLowerCase();

function pdfUrlFor(paper) {
  const path = pathKey(paper.sourcePath);
  if (path && localPdfFiles.has(path)) {
    if (!localPdfUrls.has(path)) localPdfUrls.set(path, URL.createObjectURL(localPdfFiles.get(path)));
    return localPdfUrls.get(path);
  }
  return paper.pdfUrl || "";
}

function saveNotebook() {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state.notebook));
    $("#save-status").textContent = "笔记已保存在当前浏览器";
  } catch {
    $("#save-status").textContent = "保存失败：浏览器存储空间不足";
    toast("保存失败，请先导出笔记备份。", true);
  }
}

function toast(message, persistent = false) {
  const element = $("#toast");
  element.textContent = message;
  element.classList.add("show");
  clearTimeout(toastTimer);
  if (!persistent) toastTimer = setTimeout(() => element.classList.remove("show"), 3600);
}

function selectedPaper() {
  return state.papers.find((paper) => paper.id === state.paperId) || state.papers[0];
}

function paperTags(paper) {
  return [...new Set([...(paper.tags || []), ...(state.notebook.customTags[paper.id] || [])])];
}

function displayTitle(paper) {
  return /[\u3400-\u9fff]/.test(paper.titleOriginal || "")
    ? paper.titleOriginal
    : paper.titleTranslated || paper.titleOriginal;
}

function displaySectionTitle(section) {
  return /[\u3400-\u9fff]/.test(section.titleOriginal || "")
    ? section.titleOriginal
    : section.titleTranslated || section.titleOriginal;
}

function secondarySectionTitle(section) {
  return displaySectionTitle(section) === section.titleOriginal
    ? section.titleTranslated || ""
    : section.titleOriginal || "";
}

function filteredPapers() {
  const query = state.search.trim().toLocaleLowerCase();
  return state.papers.filter((paper) => {
    const matchesTags = [...state.filterTags].every((tag) => paperTags(paper).includes(tag));
    const haystack = [paper.titleOriginal, paper.titleTranslated, paper.venue, paper.sourcePath, ...(paper.authors || []), ...paperTags(paper)].join(" ").toLocaleLowerCase();
    return matchesTags && (!query || haystack.includes(query));
  });
}

function renderSidebar() {
  const allTags = [...new Set(state.papers.flatMap(paperTags))].sort((a, b) => a.localeCompare(b, "zh-CN"));
  const statusCounts = state.papers.reduce((counts, paper) => {
    counts[paper.contentStatus] = (counts[paper.contentStatus] || 0) + 1;
    return counts;
  }, {});
  $("#library-count").textContent = `${state.papers.length} 篇 · 逐段 ${statusCounts["逐段精读"] || 0} · 章节 ${(statusCounts["章节讲解草稿"] || 0) + (statusCounts["章节导读"] || 0)} · 摘要 ${statusCounts["摘要导读"] || 0} · 草稿 ${(statusCounts["导读草稿"] || 0) + (statusCounts["待核对译注"] || 0)}`;
  $("#tag-filters").innerHTML = allTags.map((tag) => `<button type="button" class="tag-filter ${state.filterTags.has(tag) ? "active" : ""}" data-filter-tag="${escapeHtml(tag)}" aria-pressed="${state.filterTags.has(tag)}">${escapeHtml(tag)}</button>`).join("");
  const filtered = filteredPapers();
  $("#filtered-count").textContent = `${filtered.length} 篇`;
  $("#paper-list").innerHTML = filtered.length ? filtered.map((paper) => `
    <button class="paper-option ${paper.id === state.paperId ? "active" : ""}" type="button" data-paper-id="${escapeHtml(paper.id)}" aria-current="${paper.id === state.paperId ? "page" : "false"}">
      <span class="option-type">${escapeHtml(paper.type || "论文")} · ${escapeHtml(paper.year)}</span>
      <strong>${escapeHtml(displayTitle(paper))}</strong>
      <small>${escapeHtml(paper.venue || "学位论文")}</small>
    </button>`).join("") : `<div class="empty-list">没有符合条件的论文，请试试其他关键词或标签。</div>`;
}

function renderHero(paper) {
  const tags = paperTags(paper);
  return `<div class="breadcrumb">论文知识实验室 <span>/</span> ${escapeHtml(paper.type || "论文")} <span>/</span> ${escapeHtml(paper.year)}</div>
    <header class="paper-hero">
      <div class="paper-kind"><span class="kind-pill">${escapeHtml(paper.type || "论文")}</span><span class="kind-pill">${escapeHtml(paper.contentStatus || "目录收录")}</span>${paper.level ? `<span class="level-pill">${escapeHtml(paper.level)}</span>` : ""}<span class="paper-year">${escapeHtml(paper.year)}</span></div>
      <h1>${escapeHtml(paper.titleOriginal)}</h1>
      <p class="translated-title"><span>${/[\u3400-\u9fff]/.test(paper.titleOriginal || "") ? "英文标题：" : "中文译名："}</span>${escapeHtml(paper.titleTranslated || "待翻译、待校对")}${paper.titleTranslationStatus ? ` <small>（${escapeHtml(paper.titleTranslationStatus)}）</small>` : ""}</p>
      <div class="metadata"><span><b>来源：</b>${escapeHtml(paper.venue || "待核对")}</span><span><b>作者：</b>${escapeHtml((paper.authors || []).join("、") || "待核对")}</span></div>
      <div class="hero-actions">
        <button class="primary-button" type="button" data-view="read">查看章节讲解</button>
        <button class="secondary-button" type="button" data-view="pdf">阅读原文PDF</button>
        <button class="secondary-button" type="button" data-open-notes="paper">论文笔记</button>
        ${paper.paperUrl ? `<a class="secondary-button" href="${escapeHtml(paper.paperUrl)}" target="_blank" rel="noopener noreferrer">打开来源页</a>` : ""}
      </div>
      <div class="summary-card"><h2>这篇论文讲什么</h2><p>${escapeHtml(paper.summary || "简介整理中。")}</p></div>
      <div class="paper-tags">${tags.map((tag) => `<span class="tag">${escapeHtml(tag)}</span>`).join("")}<button type="button" class="tag-add" id="add-tag">＋ 添加标签</button></div>
      ${paper.sourceNote ? `<p class="source-note">${escapeHtml(paper.sourceNote)}</p>` : ""}
    </header>`;
}

function renderParagraph(paragraph, section, index) {
  const key = `${state.paperId}::${paragraph.id}`;
  const commentCount = (state.notebook.comments[key] || []).length;
  const noteCount = (state.notebook.annotations[key] || []).length;
  return `<article class="paragraph-card" id="${escapeHtml(paragraph.id)}" data-paragraph-id="${escapeHtml(paragraph.id)}">
    <div class="paragraph-top"><span class="paragraph-label">${escapeHtml(displaySectionTitle(section))} · 段落 ${index + 1}</span>${paragraph.page ? `<span class="paragraph-page">原文第 ${escapeHtml(paragraph.page)} 页</span>` : ""}</div>
    <div class="parallel-text"><div class="text-column"><span class="column-label">ORIGINAL · 原文</span><p class="paragraph-text">${escapeHtml(paragraph.original || "")}</p></div><div class="text-column"><span class="column-label">TRANSLATION · 翻译</span><p class="paragraph-text translation-text">${escapeHtml(paragraph.translation || "译文整理中")}</p></div></div>
    ${paragraph.explanation ? `<div class="explanation"><strong>逐段讲解</strong><p>${escapeHtml(paragraph.explanation)}</p>${paragraph.issues?.length ? `<p class="source-note">待核对：${escapeHtml(paragraph.issues.join("；"))}</p>` : ""}</div>` : ""}
    <div class="paragraph-actions"><button class="small-button" type="button" data-note-paragraph="${escapeHtml(paragraph.id)}">笔记与评论</button><button class="small-button" type="button" data-annotate="${escapeHtml(paragraph.id)}">批注选中文字</button><span class="comment-count">${commentCount ? `${commentCount} 条评论` : ""}${commentCount && noteCount ? " · " : ""}${noteCount ? `${noteCount} 条批注` : ""}</span></div>
  </article>`;
}

function renderReader(paper) {
  const sections = paper.sections || [];
  const paragraphTotal = sections.reduce((count, section) => count + (section.paragraphs || []).length, 0);
  if (state.view === "pdf") {
    const url = pdfUrlFor(paper);
    if (!url) return `<div class="empty-section"><strong>原文 PDF 尚未连接</strong><p>点击左侧“连接本地论文文件夹”，选择本项目的“参考论文”目录，即可在这里阅读该文件。${paper.paperUrl ? `也可通过论文来源页查找原文。` : "在线原文入口仍待核对。"}</p></div>`;
    return `<div class="pdf-panel"><div class="pdf-panel-head"><div><strong>论文原文</strong><p>如果预览未显示，请使用“打开原文”在新窗口阅读。</p></div><a class="small-button" href="${escapeHtml(url)}" target="_blank" rel="noopener noreferrer">打开原文</a></div><iframe class="pdf-frame" src="${escapeHtml(url)}#toolbar=1" title="${escapeHtml(paper.titleOriginal)} 原文PDF" loading="lazy"></iframe></div>`;
  }
  if (state.view === "notes") return `<div class="paper-notes-page"><h2>论文笔记</h2><p>按段落添加批注和评论；右侧面板会保存整篇论文的研究笔记。</p><button class="primary-button" type="button" data-open-notes="paper">打开笔记面板</button></div>`;
  if (!sections.length) return `<div class="empty-section"><strong>这篇论文已纳入目录，逐段译文与讲解待整理。</strong><p>你可以先阅读原文 PDF，给整篇论文添加笔记、评论和标签。标题、作者和出处中标为“待核对”的信息尚未人工确认。</p></div>`;
  return `<div class="reader-grid"><nav class="section-nav" aria-label="章节导航"><h2>章节导航</h2>${sections.map((section) => `<a href="#${escapeHtml(section.id)}">${escapeHtml(displaySectionTitle(section))}</a>`).join("")}</nav>
    <div class="section-stream">${sections.map((section) => `<section class="section-block" id="${escapeHtml(section.id)}"><div class="section-title-wrap"><p class="eyebrow">SECTION</p><h2>${escapeHtml(displaySectionTitle(section))}</h2><p class="section-english">${escapeHtml(secondarySectionTitle(section))}</p></div><p class="section-overview">${escapeHtml(section.overview || "")}</p>${(section.paragraphs || []).length ? section.paragraphs.map((paragraph, index) => renderParagraph(paragraph, section, index)).join("") : `<div class="empty-section">可根据本章所列 PDF 页码在原文视图核对讲解，并在论文笔记中记录问题。逐段译注仍待整理。</div>`}</section>`).join("")}</div></div>
    ${paper.licenseUrl ? `<p class="source-note">原文署名与许可：${escapeHtml((paper.authors || []).join("、"))}，${escapeHtml(paper.venue)}。<a href="${escapeHtml(paper.paperUrl)}" target="_blank" rel="noopener noreferrer">论文来源</a> · <a href="${escapeHtml(paper.licenseUrl)}" target="_blank" rel="noopener noreferrer">${escapeHtml(paper.license)}</a>。本站译文和讲解为整理后的学习材料。</p>` : ""}`;
}

function renderMain() {
  const paper = selectedPaper();
  if (!paper) return;
  state.paperId = paper.id;
  const paragraphTotal = (paper.sections || []).reduce((count, section) => count + (section.paragraphs || []).length, 0);
  $("#paper-content").innerHTML = `<div class="paper-inner">${renderHero(paper)}<div class="reader-toolbar"><div class="segmented" role="group" aria-label="阅读视图"><button class="segment-button ${state.view === "read" ? "active" : ""}" type="button" data-view="read" aria-pressed="${state.view === "read"}">章节讲解</button><button class="segment-button ${state.view === "pdf" ? "active" : ""}" type="button" data-view="pdf" aria-pressed="${state.view === "pdf"}">原文全文</button><button class="segment-button ${state.view === "notes" ? "active" : ""}" type="button" data-view="notes" aria-pressed="${state.view === "notes"}">我的笔记</button></div><span class="reader-count">${paragraphTotal ? paper.contentStatus === "待核对译注" ? `${paragraphTotal}${paper.draftCoverage?.total ? `/${paper.draftCoverage.total}` : ""} 个待核对文本块 · ` : `${paragraphTotal} 段双语精读 · ` : (paper.sections || []).length ? "章节导读 · " : "逐段内容待整理 · "}${(paper.sections || []).length ? `${paper.sections.length} 个章节` : "可先阅读原文"}</span></div>${renderReader(paper)}</div>`;
  document.title = `${paper.titleTranslated || paper.titleOriginal} · 论文知识实验室`;
}

function setPaper(paperId) {
  if (!state.papers.some((paper) => paper.id === paperId)) return;
  state.paperId = paperId;
  state.view = "read";
  state.noteTarget = "paper";
  state.annotationDraft = null;
  $("#notes-panel").classList.remove("open");
  const url = new URL(location.href);
  url.searchParams.set("paper", paperId);
  history.replaceState(null, "", url);
  renderSidebar();
  renderMain();
  renderNotes();
  $("#paper-content").scrollIntoView({ behavior: "smooth", block: "start" });
}

function setView(view) {
  if (!["read", "pdf", "notes"].includes(view)) return;
  state.view = view;
  renderMain();
  $("#paper-content").scrollIntoView({ behavior: "smooth", block: "start" });
  if (view === "notes") openNotes("paper");
}

function currentNoteKey() {
  return `${state.paperId}::${state.noteTarget || "paper"}`;
}

function findParagraph(id) {
  for (const section of selectedPaper().sections || []) {
    const paragraph = (section.paragraphs || []).find((item) => item.id === id);
    if (paragraph) return paragraph;
  }
  return null;
}

function openNotes(target = "paper") {
  state.noteTarget = target;
  renderNotes();
  $("#notes-panel").classList.add("open");
}

function renderNotes() {
  const paper = selectedPaper();
  if (!paper) return;
  let isPaper = state.noteTarget === "paper" || !state.noteTarget;
  let paragraph = isPaper ? null : findParagraph(state.noteTarget);
  if (!isPaper && !paragraph) {
    state.noteTarget = "paper";
    isPaper = true;
    paragraph = null;
  }
  const key = currentNoteKey();
  const notes = state.notebook.notes[key] || "";
  const comments = state.notebook.comments[key] || [];
  const annotations = state.notebook.annotations[key] || [];
  $("#notes-content").innerHTML = `
    <div class="notes-context"><strong>${isPaper ? "整篇论文" : `段落 · ${escapeHtml(state.noteTarget)}`}</strong><p>${escapeHtml(isPaper ? displayTitle(paper) : paragraph?.translation || paragraph?.original || "")}</p></div>
    <h3>${isPaper ? "研究笔记" : "段落笔记"}</h3><label class="sr-only" for="note-input">写笔记</label><textarea id="note-input" class="note-box" placeholder="记录你的理解、质疑或对35表规范的启发…">${escapeHtml(notes)}</textarea><p class="note-help">输入后自动保存到当前浏览器。</p>
    ${!isPaper ? `<div class="notes-divider"></div><h3>划词批注</h3>${state.annotationDraft?.id === state.noteTarget ? `<div class="annotation-item"><blockquote>${escapeHtml(state.annotationDraft.quote)}</blockquote><label class="sr-only" for="annotation-input">批注内容</label><textarea id="annotation-input" class="comment-input" placeholder="对这段文字写批注…"></textarea><button class="small-button" id="save-annotation" type="button">保存批注</button></div>` : ""}${annotations.length ? annotations.map((annotation) => `<div class="annotation-item"><blockquote>“${escapeHtml(annotation.quote)}”</blockquote><p>${escapeHtml(annotation.text)}</p><button type="button" data-delete-annotation="${escapeHtml(annotation.id)}">删除</button></div>`).join("") : `<p class="note-help">选中段落中的文字，再点击“批注选中文字”。</p>`}` : ""}
    <div class="notes-divider"></div><h3>${isPaper ? "论文评论" : "段落评论"}（仅自己可见）</h3><div class="comment-list">${comments.length ? comments.map((comment) => `<div class="comment-item"><time datetime="${escapeHtml(comment.createdAt)}">${escapeHtml(new Date(comment.createdAt).toLocaleString("zh-CN"))}</time><p>${escapeHtml(comment.text)}</p></div>`).join("") : `<p class="note-help">还没有评论。可以记录一个问题，之后继续讨论。</p>`}</div><label class="sr-only" for="comment-input">写评论</label><textarea id="comment-input" class="comment-input" placeholder="写下你的问题或看法…"></textarea><button id="post-comment" class="primary-button comment-submit" type="button">保存评论</button>`;
}

function addAnnotation(paragraphId) {
  const selection = window.getSelection();
  const card = document.querySelector(`[data-paragraph-id="${CSS.escape(paragraphId)}"]`);
  const quote = selection?.toString().trim() || "";
  if (!quote || !card?.contains(selection.anchorNode)) {
    toast("请先在这段原文或译文中选中文字，再点击批注。");
    return;
  }
  state.annotationDraft = { id: paragraphId, quote: quote.slice(0, 600) };
  openNotes(paragraphId);
  $("#annotation-input")?.focus();
}

function exportNotebook() {
  const payload = { format: STORAGE_KEY, exportedAt: new Date().toISOString(), ...state.notebook };
  const objectUrl = URL.createObjectURL(new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" }));
  const link = document.createElement("a");
  link.href = objectUrl;
  link.download = `paper-knowledge-notes-${new Date().toISOString().slice(0, 10)}.json`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(objectUrl), 1000);
  toast("笔记已导出。保存此文件可在其他浏览器导入。");
}

async function importNotebook(file) {
  try {
    const payload = JSON.parse(await file.text());
    if (payload.format !== STORAGE_KEY) throw new Error("文件不是本站导出的笔记格式");
    for (const field of ["notes", "comments", "annotations", "customTags"]) {
      if (!payload[field] || typeof payload[field] !== "object" || Array.isArray(payload[field])) continue;
      if (field === "comments" || field === "annotations") {
        for (const [key, imported] of Object.entries(payload[field])) {
          const current = state.notebook[field][key] || [];
          const byId = new Map([...imported, ...current].filter((item) => item && item.id).map((item) => [item.id, item]));
          state.notebook[field][key] = [...byId.values()];
        }
      } else if (field === "customTags") {
        for (const [key, imported] of Object.entries(payload[field])) state.notebook.customTags[key] = [...new Set([...(state.notebook.customTags[key] || []), ...(Array.isArray(imported) ? imported : [])])];
      } else {
        state.notebook.notes = { ...payload.notes, ...state.notebook.notes };
      }
    }
    saveNotebook();
    renderSidebar();
    renderMain();
    renderNotes();
    toast("笔记已合并导入。");
  } catch (error) {
    toast(`导入失败：${error.message}`, true);
  }
}

document.addEventListener("click", (event) => {
  const paperButton = event.target.closest("[data-paper-id]");
  if (paperButton) return setPaper(paperButton.dataset.paperId);
  const tagButton = event.target.closest("[data-filter-tag]");
  if (tagButton) {
    const tag = tagButton.dataset.filterTag;
    state.filterTags.has(tag) ? state.filterTags.delete(tag) : state.filterTags.add(tag);
    renderSidebar();
    return;
  }
  const viewButton = event.target.closest("[data-view]");
  if (viewButton) return setView(viewButton.dataset.view);
  const noteButton = event.target.closest("[data-open-notes]");
  if (noteButton) return openNotes("paper");
  const paragraphButton = event.target.closest("[data-note-paragraph]");
  if (paragraphButton) return openNotes(paragraphButton.dataset.noteParagraph);
  const annotateButton = event.target.closest("[data-annotate]");
  if (annotateButton) return addAnnotation(annotateButton.dataset.annotate);
  if (event.target.closest("#add-tag")) return $("#tag-dialog").showModal();
  if (event.target.closest("#close-notes")) return $("#notes-panel").classList.remove("open");
  if (event.target.closest("#clear-filter")) {
    state.filterTags.clear();
    state.search = "";
    $("#paper-search").value = "";
    renderSidebar();
    return;
  }
  if (event.target.closest("#export-button")) return exportNotebook();
  if (event.target.closest("#import-button")) return $("#import-file").click();
  if (event.target.closest("#post-comment")) {
    const input = $("#comment-input");
    const message = input.value.trim();
    if (!message) return toast("先写下评论内容。 ");
    const key = currentNoteKey();
    state.notebook.comments[key] ||= [];
    state.notebook.comments[key].push({ id: crypto.randomUUID(), text: message, createdAt: new Date().toISOString() });
    saveNotebook(); renderNotes(); renderMain(); toast("评论已保存。"); return;
  }
  if (event.target.closest("#save-annotation")) {
    const message = $("#annotation-input")?.value.trim();
    if (!message) return toast("先写下批注内容。");
    const key = currentNoteKey();
    state.notebook.annotations[key] ||= [];
    state.notebook.annotations[key].push({ id: crypto.randomUUID(), quote: state.annotationDraft.quote, text: message, createdAt: new Date().toISOString() });
    state.annotationDraft = null; saveNotebook(); renderNotes(); renderMain(); toast("批注已保存。"); return;
  }
  const deleteAnnotationButton = event.target.closest("[data-delete-annotation]");
  if (deleteAnnotationButton) {
    const key = currentNoteKey();
    state.notebook.annotations[key] = (state.notebook.annotations[key] || []).filter((item) => item.id !== deleteAnnotationButton.dataset.deleteAnnotation);
    saveNotebook(); renderNotes(); renderMain(); toast("批注已删除。");
  }
});

$("#paper-search").addEventListener("input", (event) => { state.search = event.target.value; renderSidebar(); });
$("#connect-folder").addEventListener("click", () => $("#folder-input").click());
$("#import-drafts-button").addEventListener("click", () => $("#drafts-input").click());
$("#connect-drafts-folder").addEventListener("click", () => $("#drafts-folder-input").click());
async function importDraftFiles(selectedFiles) {
  const files = Array.from(selectedFiles || []).filter((file) => file.name.toLocaleLowerCase().endsWith(".json"));
  $("#drafts-status").textContent = `正在本机读取 ${files.length} 个译注文件…`;
  const byHash = new Map();
  for (const paper of state.papers) {
    if (!byHash.has(paper.sha256)) byHash.set(paper.sha256, []);
    byHash.get(paper.sha256).push(paper);
  }
  let matched = 0;
  let failed = 0;
  for (const file of files) {
    try {
      const draft = JSON.parse(await file.text());
      const papers = byHash.get(draft.sha256);
      if (!papers || !draft.blocks || typeof draft.blocks !== "object") { failed++; continue; }
      const byPage = new Map();
      for (const block of Object.values(draft.blocks)) {
        if (!block.id || !Number.isInteger(block.page) || !block.original || !block.translation || !block.explanation) continue;
        if (!byPage.has(block.page)) byPage.set(block.page, []);
        byPage.get(block.page).push(block);
      }
      if (!byPage.size) { failed++; continue; }
      const sections = [...byPage.entries()].sort(([a], [b]) => a - b).map(([page, blocks]) => ({
        id: `draft-page-${page}`, titleOriginal: `PDF page ${page}`, titleTranslated: `PDF 第 ${page} 页`,
        overview: "本页是依据 PDF 文字层整理的本地译注草稿。双栏顺序、图表和术语尚需对照原文核验。",
        paragraphs: blocks.sort((a, b) => Number(a.id.split("-b").at(-1)) - Number(b.id.split("-b").at(-1)))
          .map((block) => ({ id: block.id, page: block.page, original: block.original, translation: block.translation, explanation: block.explanation, issues: Array.isArray(block.issues) ? block.issues : [] }))
      }));
      for (const paper of papers) {
        paper.sections = sections;
        paper.contentStatus = "待核对译注";
        paper.draftCoverage = {completed: [...byPage.values()].reduce((total, blocks) => total + blocks.length, 0), total: Number(draft.plannedBlockCount) || 0};
        matched++;
      }
    } catch {
      failed++;
    }
  }
  $("#drafts-status").textContent = `已在本机载入 ${matched} 篇精读草稿${failed ? `；${failed} 个文件未匹配或格式错误` : ""}。刷新网页后需重新导入。草稿不会上传。`;
  renderSidebar(); renderMain();
  toast(`已载入 ${matched} 篇本地精读草稿。`);
}
for (const inputId of ["#drafts-input", "#drafts-folder-input"]) {
  $(inputId).addEventListener("change", async (event) => {
    await importDraftFiles(event.target.files);
    event.target.value = "";
  });
}
$("#folder-input").addEventListener("change", (event) => {
  for (const url of localPdfUrls.values()) URL.revokeObjectURL(url);
  localPdfUrls = new Map();
  localPdfFiles = new Map();
  for (const file of event.target.files || []) {
    if (!file.name.toLocaleLowerCase().endsWith(".pdf")) continue;
    const path = file.webkitRelativePath || file.name;
    localPdfFiles.set(pathKey(path.includes("/") ? path.slice(path.indexOf("/") + 1) : path), file);
  }
  const matched = state.papers.filter((paper) => localPdfFiles.has(pathKey(paper.sourcePath))).length;
  $("#folder-status").textContent = `已连接 ${localPdfFiles.size} 份本地 PDF，匹配目录 ${matched} 篇。文件只在本机阅读，不会上传。`;
  if (state.view === "pdf") renderMain();
  toast(`已连接 ${matched} 篇论文原文。`);
});
$("#notes-content").addEventListener("input", (event) => {
  if (event.target.id !== "note-input") return;
  const key = currentNoteKey();
  state.notebook.notes[key] = event.target.value;
  $("#save-status").textContent = "正在保存…";
  clearTimeout(noteSaveTimer);
  noteSaveTimer = setTimeout(saveNotebook, 250);
});
$("#import-file").addEventListener("change", async (event) => {
  if (event.target.files?.[0]) await importNotebook(event.target.files[0]);
  event.target.value = "";
});
$("#tag-form").addEventListener("submit", (event) => {
  if (event.submitter?.value !== "save") return;
  const input = $("#new-tag-input");
  const tag = input.value.trim().replace(/\s+/g, " ");
  if (!tag) return;
  state.notebook.customTags[state.paperId] ||= [];
  if (!state.notebook.customTags[state.paperId].includes(tag)) state.notebook.customTags[state.paperId].push(tag);
  saveNotebook(); renderSidebar(); renderMain(); input.value = ""; toast("标签已添加。");
});

async function initialize() {
  try {
    const response = await fetch(DATA_URL, { cache: "no-cache" });
    if (!response.ok) throw new Error(`目录加载失败 (${response.status})`);
    const papers = await response.json();
    if (!Array.isArray(papers) || !papers.length) throw new Error("论文目录为空");
    state.papers = papers;
    if (!state.papers.some((paper) => paper.id === state.paperId)) state.paperId = state.papers[0].id;
    renderSidebar(); renderMain(); renderNotes();
  } catch (error) {
    $("#paper-content").innerHTML = `<div class="error-state"><h1>论文目录暂时无法加载</h1><p>${escapeHtml(error.message)}</p></div>`;
    toast("请检查 data/papers.json 是否可访问。", true);
  }
}

initialize();
