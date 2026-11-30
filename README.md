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

添加论文时，在 `papers.json` 增加一个对象。必需字段包括 `id`、原文和译文标题、作者、年份、来源、类型、标签、`paperUrl`、`pdfUrl`、简介，以及章节列表。每个章节可包含若干 `{id,page,original,translation,explanation}` 段落。`id` 在全站内应保持稳定，因为笔记会按论文 ID 和段落 ID 关联。

更新目录后运行 `node scripts/validate-papers.mjs`，检查元数据、段落 ID、来源页码、PDF 路径与许可字段。

论文页的“原文全文”显示 PDF；“逐段精读”显示已经核对的双语段落与讲解。新论文可以先登记元数据和章节导读，再逐步完善段落内容。首批内容包括 ACL 论文 NeuSym-RAG、Nature Communications 论文 ChatExtract，以及南京大学命名实体识别硕士论文。NeuSym-RAG 已整理主文 51 个段落单元；图表、附录和参考文献仍由 PDF 阅读。前两篇提供许可允许的 PDF 副本与双语精读内容；南京大学论文提供学校原文入口和章节导读。各论文页明确标注当前精读段落数，未收录的段落仍可在原文 PDF 中阅读。

本地 `参考论文` 文件夹中的其余 PDF 已统一编入目录，作为“待精读”条目。点击网页左侧“连接本地论文文件夹”并选择该目录，浏览器会在本机打开对应 PDF；文件不会上传到网站。未确认转载许可的 PDF 不随公开 GitHub 仓库发布。题录由本地 PDF 和已有索引批量整理，缺失或未校对字段在网页上明确标记。**目录收录不等于已经完成全文翻译与逐段讲解。**

## 笔记与评论

笔记、划词批注、自定义标签和评论保存在使用者当前浏览器的 `localStorage` 中。它们不会自动写入 GitHub，也不会跨设备同步。页面顶部可导出 JSON 备份，并在另一个浏览器中合并导入。评论是个人阅读记录；站点目前没有公共讨论或账号系统。

## 来源与再使用

NeuSym-RAG 和 ChatExtract 原文按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 使用；署名、出处及改编说明见 [ATTRIBUTION.md](ATTRIBUTION.md)。宋斯涵硕士论文的原文由南京大学提供，本站仅链接学校 PDF 并编写导读，没有在仓库中放置该论文全文或全文译文。新增论文时，应先确认其转载和翻译许可。
