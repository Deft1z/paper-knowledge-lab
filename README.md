# 论文知识实验室 / Paper Knowledge Lab

一个面向本地文献库的静态知识库：按标题、作者和标签检索论文；连接本机“参考论文”文件夹后逐篇阅读 PDF；对已精读的论文查看双语段落和讲解；在论文或段落上保存笔记、批注与评论。

## 本地运行

网页位于 `dist/`，无需安装前端依赖。直接用静态文件服务器打开：

```powershell
py -m http.server 8000 --directory dist
```

然后访问 `http://localhost:8000/`。直接双击 `index.html` 会受到浏览器本地文件读取限制，目录数据可能无法加载。

## 内容组织

- `dist/data/papers.json`：论文元数据、标签、简介、章节导读，以及有许可的原文、译文和讲解。
- `scripts/build-catalog.mjs`：把本地 PDF 盘点、元数据和来源映射合并进网站目录。
- `dist/papers/`：允许本站分发的论文 PDF。
- `dist/app.js`：目录筛选、阅读视图、批注、评论、笔记及导入导出。
- `.openai/hosting.json`：Sites 部署配置。

添加论文时，先把 PDF 放入 `参考论文` 根目录，再更新元数据、来源和导读数据并运行 `scripts/build-catalog.mjs`；不要直接编辑会被重新生成的 `dist/data/papers.json`。每个章节可包含若干 `{id,page,original,translation,explanation}` 段落。`id` 在全站内应保持稳定，因为笔记会按论文 ID 和段落 ID 关联。

更新目录后运行 `node scripts/validate-papers.mjs`，检查元数据、段落 ID、来源页码、PDF 路径与许可字段。

论文页的“原文全文”显示 PDF；“章节讲解”显示按 PDF 主要章节编写的中文讲解与来源页码。目录共 241 条（240 份不重复 PDF），均有双语题名、作者、来源、具体标签和中文简介。内容包括 2 篇逐段双语精读、1 篇人工章节导读，以及 237 篇依据 PDF 全篇按页文字生成的章节讲解草稿；重复文件按哈希复用同一份讲解。章节草稿有来源页码，但尚未逐篇人工复核，也不等于全文逐段翻译。NeuSym-RAG 和 ChatExtract 提供许可允许的 PDF 副本及双语精读；南京大学论文提供学校原文入口与章节导读。

点击网页左侧“连接本地论文文件夹”并选择 `参考论文` 目录，浏览器会在本机打开对应 PDF；文件不会上传到网站。该目录中的文件已全部平铺到外层，网站目录以文件哈希和根目录相对路径核对。未确认转载许可的 PDF 不随公开 GitHub 仓库发布。题录与章节草稿中的自动整理部分在网页上明确标记。RAG 相关的 91 份文件另见 [RAG论文梳理.md](RAG论文梳理.md)。

## 目录与内容核查

`data/path-migration.json` 记录平铺前后的路径；`scripts/migrate-reference-paths.py` 把数据文件中的旧路径改为外层文件名。重新编目和核查可依次运行：

```powershell
py scripts/build-inventory.py
node scripts/build-catalog.mjs
node scripts/validate-papers.mjs
py scripts/audit-chapter-guides.py
py scripts/audit-library.py
```

`data/content-audit.json` 列出每条论文的文件、哈希、简介、标签和章节状态，并报告未收录 PDF、断链以及仍在子目录中的文件。章节草稿由 `scripts/draft-chapter-guides.py` 基于按页提取文本生成，再由 `scripts/resolve-chapter-headings.py` 标明无法确认的原文标题；`scripts/expand-summaries.py` 扩写过短的简介。生成内容始终保留待复核状态。

## 批量补全文本与精读草稿

先在项目目录运行 `py scripts/extract-fulltext.py`。脚本读取 `参考论文` 下的 240 份不重复 PDF，把每页可提取的文字写到被 Git 忽略的 `data/private-drafts/`，并生成 `manifest.json`；重新运行会复用已经完成且哈希一致的文件。这个初步提取器对部分中文 PDF 误判为无文字层，因此应以版面提取结果为主；真正缺字的页面可用 `scripts/ocr-unreadable.py` 补充识别。

需要按版面块保留双栏顺序时，可运行 PyMuPDF 提取器：

```powershell
& .\.venv-ocr\Scripts\python.exe scripts/extract-layout-blocks.py
& .\.venv-ocr\Scripts\python.exe scripts/extract-layout-blocks.py --path 43_Superalloy_TextMining_npjCompMat_2022.pdf --force
```

它按 `data/catalog-inventory.json` 串行处理论文，输出到被 Git 忽略的 `data/private-drafts/layout/{PDF哈希前16位}.json`，并生成 `manifest.json`。已有且哈希一致的结果会复用；`--force` 重新提取，`--path` 可只处理指定的相对路径，`--limit N` 可试跑前 N 篇。每个文本块含 `sourcePdfSha256`、从 1 开始的 `pdfPage`、`readingOrder`、以 PDF 页面左上角为原点且单位为点的 `bbox`，以及原始文本、栏位和质量提示。图像页、表格、公式及混合排版仍需对照 PDF 核对。版面块是机器抽取的候选段落，尚不是已校对的翻译或讲解。

正文提取只为逐篇阅读和核对提供页码索引，不会自动生成翻译或讲解。知识库的介绍、译名和解读需对照对应论文核实，再写入网页目录；未经核对的提取文本不应标为“精读完成”。

`scripts/codex-reading-drafts.py` 可以调用当前 Codex 账号，为指定论文生成双语精读草稿。推荐 `--layout` 使用版面段落候选，输出到被 Git 忽略的 `data/private-drafts/codex-layout-generated/`：

```powershell
py scripts/codex-reading-drafts.py --path 43_Superalloy_TextMining_npjCompMat_2022.pdf --layout --workers 1 --group-size 8
```

脚本按 PDF 哈希和文本块 ID 断点续跑。`scripts/run-library-reading-drafts.py --layout --workers 1` 可逐篇处理全库。网页可导入单个或多个 JSON，也可选择 `codex-layout-generated` 文件夹批量载入；本地草稿显示原文、译文、讲解、待核对问题及完成块数，不上传、不随公开仓库发布。PDF 文字层可能有双栏错序、图表遗漏和 OCR 问题，草稿状态始终标为“待核对译注”，不能当作完成的全文精读。

## 笔记与评论

笔记、划词批注、自定义标签和评论保存在使用者当前浏览器的 `localStorage` 中。它们不会自动写入 GitHub，也不会跨设备同步。页面顶部可导出 JSON 备份，并在另一个浏览器中合并导入。评论是个人阅读记录；站点目前没有公共讨论或账号系统。

## 来源与再使用

NeuSym-RAG 和 ChatExtract 原文按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 使用；署名、出处及改编说明见 [ATTRIBUTION.md](ATTRIBUTION.md)。宋斯涵硕士论文的原文由南京大学提供，本站仅链接学校 PDF 并编写导读，没有在仓库中放置该论文全文或全文译文。新增论文时，应先确认其转载和翻译许可。
