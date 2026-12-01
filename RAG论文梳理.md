# 本地 RAG 相关论文梳理

基于 `D:/桌面/ai4s/参考论文` 中的 PDF 与 `paper-knowledge-lab` 目录生成。共筛出 **91** 条相关文件；其中 **54** 条题名明确涉及 RAG、检索增强或科学文献问答，其余为检索、重排、证据抽取等组件研究。题名与摘要的自动编目字段仍需对照 PDF 校对。

## 与文献数据挖掘课题最相关的阅读顺序

| 顺序 | 论文 | 作用 | 阅读重点 |
|---:|---|---|---|
| 1 | NeuSym-RAG：面向 PDF 问答的多视角结构化神经—符号混合检索（2025） | 系统与 PDF 结构 | 同时使用结构化查询、向量检索和页级证据，适合设计 35 表查询与原文回溯。 |
| 2 | 利用检索增强语言模型综合科学文献（2026） | 跨论文综合 | 研究跨论文检索、综合和引用；适合知识库问答层，不能代替字段抽取评测。 |
| 3 | PaperQA：面向科学研究的检索增强生成智能体（2023） | 科学问答基线 | 科学论文检索问答智能体，可作为问答任务及证据引用的对比。 |
| 4 | DAPR：文档感知段落检索基准（2024） | 长文档检索 | DAPR 将文档上下文纳入段落检索，适合测试论文段落切分和召回。 |
| 5 | SEAL：通过结构与元素感知学习改进长篇结构化文档检索（2025） | 结构感知检索 | SEAL 强调长文档结构和元素语义，适合章节、图表、表格联合索引。 |
| 6 | DocReRank：用于训练多模态 RAG 重排序器的单页难负例查询生成（2025） | 多模态重排 | DocReRank 面向文档页面重排，适合含图表的 PDF 检索。 |
| 7 | SciRerankBench：面向大语言模型科学检索增强生成的重排序器基准评测（2026） | 科学检索评测 | SciRerankBench 聚焦科学领域重排器，适合建立领域检索基准。 |
| 8 | SEER：面向检索增强生成的自对齐证据提取（2024） | 证据抽取 | SEER 在检索后压缩和抽取证据，适合减少无关上下文并保留证据片段。 |
| 9 | FaithfulRAG：面向上下文忠实的检索增强生成的事实级冲突建模（2025） | 事实忠实性 | FaithfulRAG 处理检索证据与模型既有知识的冲突，适合设计拒答和冲突标记。 |
| 10 | T2-RAGBench：面向检索增强生成评估的文本与表格基准（2026） | 文本加表格评测 | T2-RAGBench 同时考察文本、表格及检索环节，贴近论文性能表格。 |
| 11 | S2G-RAG：面向迭代检索增强问答的结构化充分性与缺口判断（2026） | 迭代检索控制 | S2G-RAG 显式判断证据是否充分及还缺什么，适合复杂器件条件查询。 |
| 12 | 基于多智能体检索增强推理的测井领域智能问答系统设计与构建（年份待核） | 中文系统论文 | 与领域知识库、多智能体检索推理和软件系统实现直接相关。 |

建议先读 1、4、5、8、10：依次确定 PDF 结构、段落召回、结构检索、证据抽取、文本与表格评测。再读 9、11 设计证据冲突和多步检索；2、3、12 用于问答系统与硕士论文写法。RAG 是检索与解释层；35 表的字段抽取、实体归属和跨论文规范化仍需单独评测。

## 相关硕士学位论文

- **Rainbow RAG**｜2024｜Delft University of Technology 硕士学位论文｜`10_Wang_2024_Rainbow_RAG_Contract_Review.pdf`
- **Leveraging LLMs for Enhanced Drug Discovery: Extracting Insights from Patents and Scientific Documents**｜2026｜Universität Hamburg 硕士学位论文｜`12_Pokharel_2026_LLMs_Drug_Discovery_Extraction.pdf`
- **面向长尾医学场景的检索增强方法研究及辅助诊断平台**｜2026｜上海大学硕士学位论文｜`15_刘茂林_2026_面向长尾医学场景的检索增强方法研究及辅助诊断平台.pdf`
- **基于动态建模的自适应检索增强生成方法研究**｜2026｜南京大学硕士学位论文｜`22_NJU_Li_2026_Adaptive_RAG.pdf`
- **基于多智能体检索增强推理的测井领域智能问答系统设计与构建**｜年份待核｜中国石油大学（北京）硕士学位论文｜`基于多智能体检索增强推理的测井领域智能问答系统设计与构建_张翕凯.pdf`
- **基于检索增强生成的多智能体协作模型设计与评估**｜年份待核｜华中师范大学硕士学位论文｜`基于检索增强生成的多智能体协作模型设计与评估_白志创.pdf`
- **知识图谱驱动的大语言模型检索增强生成问答系统研究**｜年份待核｜北京邮电大学硕士学位论文｜`知识图谱驱动的大语言模型检索增强生成问答系统研究_郭震雨.pdf`

## 全量相关文件

分类依据：`RET`/`GEN` 文件夹与其余系统、基准、应用；其中部分论文只研究 RAG 的某一组件，不能直接当作完整 RAG 系统。

### 系统、基准与领域应用（27）

| 原题 | 年份 | 来源 | 关联 | 本地相对路径 |
|---|---:|---|---|---|
| Leveraging LLMs for Enhanced Drug Discovery: Extracting Insights from Patents and Scientific Documents | 2026 | Universität Hamburg 硕士学位论文 | 相关组件/应用 | `12_Pokharel_2026_LLMs_Drug_Discovery_Extraction.pdf` |
| 面向长尾医学场景的检索增强方法研究及辅助诊断平台 | 2026 | 上海大学硕士学位论文 | RAG 主题 | `15_刘茂林_2026_面向长尾医学场景的检索增强方法研究及辅助诊断平台.pdf` |
| 基于动态建模的自适应检索增强生成方法研究 | 2026 | 南京大学硕士学位论文 | RAG 主题 | `22_NJU_Li_2026_Adaptive_RAG.pdf` |
| Synthesizing scientific literature with retrieval-augmented language models | 2026 | Nature, 2026 | RAG 主题 | `34_OpenScholar_Nature_2026.pdf` |
| When the Correct Law Still Fails: A Diagnostic Benchmark for Law-in-Force Retrieval in Versioned Legal RAG | 2026 | ACL | RAG 主题 | `多智能体协作与问答_补充阅读_20261130/AACL2026_AuthorityFirst.pdf` |
| Benchmarking LLM’s Capability in Reasoning over Conﬂicting Web References | 2026 | ACL | 相关组件/应用 | `近五年顶会顶刊_20261130/RAG_2026_ACL_ConfRAG.pdf` |
| S2G-RAG: Structured Sufficiency and Gap Judging for Iterative Retrieval-Augmented QA | 2026 | ACL | RAG 主题 | `近五年顶会顶刊_20261130/RAG_2026_ACL_S2GRAG.pdf` |
| Utility-Oriented Visual Evidence Selection for Multimodal Retrieval-Augmented Generation Weiqing Luo♦ Zongye Hu♦ Xiao Wang ♦ | 2026 | ACL | RAG 主题 | `近五年顶会顶刊_20261130/RAG_2026_ACL_VisualUtility.pdf` |
| COUNTERFACTUAL REASONING FOR RETRIEVAL-AUGMENTED GENERATION | 2026 | ICLR | RAG 主题 | `近五年顶会顶刊_20261130/RAG_2026_ICLR_CFRAG.pdf` |
| NeuSym-RAG: Hybrid Neural Symbolic Retrieval with Multiview Structuring for PDF Question Answering | 2025 | ACL 2025 主会长文（Proceedings of the 63rd Annual Meeting of the Association for Computational Linguistics, Volume 1） | RAG 主题 | `NeuSym-RAG_ACL2025.pdf` |
| Shifting from Ranking to Set Selection for Retrieval Augmented Generation | 2025 | ACL | RAG 主题 | `近五年顶会顶刊_20261130/RAG_2025_ACL_SetR.pdf` |
| MMDOCIR: Benchmarking Multimodal Retrieval for Long Documents | 2025 | EMNLP | 相关组件/应用 | `近五年顶会顶刊_20261130/RAG_2025_EMNLP_MMDocIR.pdf` |
| SUFFICIENT CONTEXT: A NEW LENS ON RETRIEVAL AUGMENTED GENERATION SYSTEMS | 2025 | ICLR | RAG 主题 | `近五年顶会顶刊_20261130/RAG_2025_ICLR_SufficientContext.pdf` |
| IFIR: A Comprehensive Benchmark for Evaluating Instruction-Following in Expert-Domain Information Retrieval Tingyu Song♣ Guo Gan♢ Mingsheng Shang♡♣ Yilun Zhao♠ | 2025 | ACL | 相关组件/应用 | `近五年顶会顶刊_20261130/RAG_2025_NAACL_IFIR.pdf` |
| TANQ: An Open Domain Dataset of Table Answered Questions | 2025 | ACL | 相关组件/应用 | `近五年顶会顶刊_20261130/RAG_2025_TACL_TANQ.pdf` |
| Rainbow RAG | 2024 | Delft University of Technology 硕士学位论文 | RAG 主题 | `10_Wang_2024_Rainbow_RAG_Contract_Review.pdf` |
| BERGEN: A Benchmarking Library for Retrieval-Augmented Generation | 2024 | EMNLP | RAG 主题 | `35_BERGEN_EMNLP_Findings_2024.pdf` |
| Adaptive Question Answering: Enhancing Language Model Proficiency for Addressing Knowledge Conflicts with Source Citations | 2024 | EMNLP | 相关组件/应用 | `近五年顶会顶刊_20261130/RAG_2024_EMNLP_AdaptiveQA.pdf` |
| EXPERTQA | 2024 | ACL | 相关组件/应用 | `近五年顶会顶刊_20261130/RAG_2024_NAACL_ExpertQA.pdf` |
| PaperQA: Retrieval-Augmented Generative Agent for Scientific Research | 2023 | arXiv:2312.07559, 2023 | RAG 主题 | `36_PaperQA_2023_preprint.pdf` |
| Tree of Clarifications: Answering Ambiguous Questions with Retrieval-Augmented Large Language Models | 2023 | EMNLP | RAG 主题 | `多智能体协作与问答_补充阅读_20261130/EMNLP2023_TreeClarifications.pdf` |
| Retrieve-and-Sample: Document-level Event Argument Extraction via Hybrid Retrieval Augmentation | 2023 | ACL | RAG 主题 | `开题重设计_百篇增读/01_数据挖掘与多智能体/IE_2023_ACL_2023.acl-long.17.pdf` |
| Enabling Large Language Models to Generate Text with Citations Tianyu Gao Howard Yen Jiatong Yu Danqi Chen | 2023 | EMNLP | 相关组件/应用 | `近五年顶会顶刊_20261130/RAG_2023_EMNLP_ALCE.pdf` |
| MuRAG: Multimodal Retrieval-Augmented Generator for Open Question Answering over Images and Text | 2022 | EMNLP | RAG 主题 | `近五年顶会顶刊_20261130/RAG_2022_EMNLP_MuRAG.pdf` |
| 基于多智能体检索增强推理的测井领域智能问答系统设计与构建 | 待核 | 中国石油大学（北京）硕士学位论文 | RAG 主题 | `基于多智能体检索增强推理的测井领域智能问答系统设计与构建_张翕凯.pdf` |
| 基于检索增强生成的多智能体协作模型设计与评估 | 待核 | 华中师范大学硕士学位论文 | RAG 主题 | `基于检索增强生成的多智能体协作模型设计与评估_白志创.pdf` |
| 知识图谱驱动的大语言模型检索增强生成问答系统研究 | 待核 | 北京邮电大学硕士学位论文 | RAG 主题 | `知识图谱驱动的大语言模型检索增强生成问答系统研究_郭震雨.pdf` |

### 检索与重排组件（34）

| 原题 | 年份 | 来源 | 关联 | 本地相对路径 |
|---|---:|---|---|---|
| COSMOS: Connectivity-Oriented Submodular Maximization for Optimal Subgraph Retrieval | 2026 | ACL | 相关组件/应用 | `开题重设计_百篇增读/02_RAG/RET_2026_ACL_2026.acl-long.1662.pdf` |
| STEM: Structure-Tracing Evidence Mining for Knowledge Graphs-Driven Retrieval-Augmented Generation | 2026 | ACL | RAG 主题 | `开题重设计_百篇增读/02_RAG/RET_2026_ACL_2026.acl-long.329.pdf` |
| PROBE: Prospective Retrieval with Oracle-Based End-Goal Distillation for Multi-Hop Question Answering | 2026 | EMNLP | 相关组件/应用 | `开题重设计_百篇增读/02_RAG/RET_2026_EMNLP_2026.emnlp-main.1379.pdf` |
| Beyond Static Retrieval: Opportunities and Pitfalls of Iterative Retrieval in GraphRAG | 2026 | EMNLP | 相关组件/应用 | `开题重设计_百篇增读/02_RAG/RET_2026_EMNLP_2026.emnlp-main.1897.pdf` |
| Subtraction Gets You More: Gap-Aware Retrieval for Multimodal Multi-Hop QA Sunah O Jay-Yoon Lee * | 2026 | EMNLP | 相关组件/应用 | `开题重设计_百篇增读/02_RAG/RET_2026_EMNLP_2026.emnlp-main.2132.pdf` |
| PEARL: Front-Loading Relational Chains for Multi-Hop Table Retrieval Subeen Ho Hyeongu Kang SeongKu Kang Susik Yoon Computer Science and Engineering | 2026 | EMNLP | 相关组件/应用 | `开题重设计_百篇增读/02_RAG/RET_2026_EMNLP_2026.emnlp-main.2549.pdf` |
| SciRerankBench: Benchmarking Rerankers Towards Scientific Retrieval-Augmented Generation with LLMs | 2026 | EMNLP | RAG 主题 | `开题重设计_百篇增读/02_RAG/RET_2026_EMNLP_2026.emnlp-main.2613.pdf` |
| SPLADE-COVER: Coverage-Aware Representations for Learned Sparse Retrieval | 2026 | EMNLP | 相关组件/应用 | `开题重设计_百篇增读/02_RAG/RET_2026_EMNLP_2026.emnlp-main.2695.pdf` |
| OntologyBench: Can Dense Retrieval Satisfy Structured Biomedical Constraints? | 2026 | EMNLP | 相关组件/应用 | `开题重设计_百篇增读/02_RAG/RET_2026_EMNLP_2026.emnlp-main.595.pdf` |
| Retriever Portfolios: A Principled Approach to Adaptive RAG | 2026 | ICML | RAG 主题 | `开题重设计_百篇增读/02_RAG/RET_2026_ICML_stouras26a.pdf` |
| Less is More: Compact Clue Selection for Efficient Retrieval-Augmented Generation Reasoning | 2026 | WWW | RAG 主题 | `开题重设计_百篇增读/02_RAG/RET_2026_WWW_compselect.pdf` |
| ReSCORE: Label-free Iterative Retriever Training for Multi-hop Question Answering with Relevance-Consistency Supervision | 2025 | ACL | 相关组件/应用 | `开题重设计_百篇增读/02_RAG/RET_2025_ACL_2025.acl-long.16.pdf` |
| Gumbel Reranking: Differentiable End-to-End Reranker Optimization | 2025 | ACL | 相关组件/应用 | `开题重设计_百篇增读/02_RAG/RET_2025_ACL_2025.acl-long.354.pdf` |
| HYBGRAG: Hybrid Retrieval-Augmented Generation on Textual and Relational Knowledge Bases | 2025 | ACL | RAG 主题 | `开题重设计_百篇增读/02_RAG/RET_2025_ACL_2025.acl-long.43.pdf` |
| Collapse of Dense Retrievers: | 2025 | ACL | 相关组件/应用 | `开题重设计_百篇增读/02_RAG/RET_2025_ACL_2025.acl-long.447.pdf` |
| RaDeR: Reasoning-aware Dense Retrieval Models | 2025 | EMNLP | 相关组件/应用 | `开题重设计_百篇增读/02_RAG/RET_2025_EMNLP_2025.emnlp-main.1011.pdf` |
| SEAL: Structure and Element Aware Learning to Improve Long Structured Document Retrieval | 2025 | EMNLP | 相关组件/应用 | `开题重设计_百篇增读/02_RAG/RET_2025_EMNLP_2025.emnlp-main.429.pdf` |
| DocReRank: Single-Page Hard Negative Query Generation for Training Multi-Modal RAG Rerankers | 2025 | EMNLP | RAG 主题 | `开题重设计_百篇增读/02_RAG/RET_2025_EMNLP_2025.emnlp-main.436.pdf` |
| LOGICOL: Logically-Informed Contrastive Learning for Set-based Dense Retrieval | 2025 | EMNLP | 相关组件/应用 | `开题重设计_百篇增读/02_RAG/RET_2025_EMNLP_2025.emnlp-main.608.pdf` |
| Knowledge Graph-Guided Retrieval Augmented Generation Xiangrong Zhu♣ Yuexiang Xie♡ Yi Liu♣ Yaliang Li♡ Wei Hu♣ | 2025 | ACL | RAG 主题 | `开题重设计_百篇增读/02_RAG/RET_2025_NAACL_2025.naacl-long.449.pdf` |
| DAPR: A Benchmark on Document-Aware Passage Retrieval | 2024 | ACL | 相关组件/应用 | `开题重设计_百篇增读/02_RAG/RET_2024_ACL_2024.acl-long.236.pdf` |
| PAIRDISTILL: Pairwise Relevance Distillation for Dense Retrieval Chao-Wei Huang Yun-Nung Chen | 2024 | EMNLP | 相关组件/应用 | `开题重设计_百篇增读/02_RAG/RET_2024_EMNLP_2024.emnlp-main.1013.pdf` |
| EfficientRAG: Efficient Retriever for Multi-Hop Question Answering | 2024 | EMNLP | 相关组件/应用 | `开题重设计_百篇增读/02_RAG/RET_2024_EMNLP_2024.emnlp-main.199.pdf` |
| End-to-End Beam Retrieval for Multi-Hop Question Answering Jiahao Zhang† Haiyang Zhang†* Dongmei Zhang† Yong Liu‡ Shen Huang‡ | 2024 | ACL | 相关组件/应用 | `开题重设计_百篇增读/02_RAG/RET_2024_NAACL_2024.naacl-long.96.pdf` |
| G-Retriever: Retrieval-Augmented Generation for Textual Graph Understanding and Question Answering | 2024 | NeurIPS | RAG 主题 | `开题重设计_百篇增读/02_RAG/RET_2024_NeurIPS_gretriever.pdf` |
| A Setwise Approach for Effective and Highly Efficient Zero-shot Ranking with Large Language Models | 2024 | SIGIR | 相关组件/应用 | `开题重设计_百篇增读/02_RAG/RET_2024_SIGIR_setwise.pdf` |
| On Complementarity Objectives for Hybrid Retrieval | 2023 | ACL | 相关组件/应用 | `开题重设计_百篇增读/02_RAG/RET_2023_ACL_2023.acl-long.746.pdf` |
| Few-shot Reranking for Multi-hop QA via Language Model Prompting | 2023 | ACL | 相关组件/应用 | `开题重设计_百篇增读/02_RAG/RET_2023_ACL_2023.acl-long.885.pdf` |
| Finding the Law: Enhancing Statutory Article Retrieval via Graph Neural Networks Antoine Louis Gijs van Dijck Gerasimos Spanakis | 2023 | ACL | 相关组件/应用 | `开题重设计_百篇增读/02_RAG/RET_2023_EACL_2023.eacl-main.203.pdf` |
| UDAPDR: Unsupervised Domain Adaptation via LLM Prompting and Distillation of Rerankers | 2023 | EMNLP | 相关组件/应用 | `开题重设计_百篇增读/02_RAG/RET_2023_EMNLP_2023.emnlp-main.693.pdf` |
| Hyperlink-induced Pre-training for Passage Retrieval in Open-domain Question Answering | 2022 | ACL | 相关组件/应用 | `开题重设计_百篇增读/02_RAG/RET_2022_ACL_2022.acl-long.493.pdf` |
| Natural Logic-guided Autoregressive Multi-hop Document Retrieval for Fact Verification | 2022 | EMNLP | 相关组件/应用 | `开题重设计_百篇增读/02_RAG/RET_2022_EMNLP_2022.emnlp-main.411.pdf` |
| COCO-DR: Combating Distribution Shifts in Zero-Shot Dense Retrieval | 2022 | EMNLP | 相关组件/应用 | `开题重设计_百篇增读/02_RAG/RET_2022_EMNLP_2022.emnlp-main.95.pdf` |
| Collective Relevance Labeling for Passage Retrieval | 2022 | ACL | 相关组件/应用 | `开题重设计_百篇增读/02_RAG/RET_2022_NAACL_2022.naacl-main.305.pdf` |

### 生成、证据与可信性（30）

| 原题 | 年份 | 来源 | 关联 | 本地相对路径 |
|---|---:|---|---|---|
| : Benchmarking Multimodal Retrieval Augmented Generation on Chart-based Documents | 2026 | ACL | RAG 主题 | `开题重设计_百篇增读/02_RAG/GEN_2026_ACL_2026.acl-long.1164.pdf` |
| Stable-RAG: Mitigating Retrieval-Permutation-Induced Hallucinations in Retrieval-Augmented Generation | 2026 | ACL | RAG 主题 | `开题重设计_百篇增读/02_RAG/GEN_2026_ACL_2026.acl-long.1188.pdf` |
| T2-RAGBench: Text-and-Table Benchmark for Evaluating Retrieval-Augmented Generation | 2026 | ACL | RAG 主题 | `开题重设计_百篇增读/02_RAG/GEN_2026_EACL_2026.eacl-long.8.pdf` |
| Concise and Sufficient Sub-Sentence Citations for Retrieval-Augmented Generation | 2026 | EMNLP | RAG 主题 | `开题重设计_百篇增读/02_RAG/GEN_2026_EMNLP_2026.emnlp-main.1082.pdf` |
| Beyond Static Grounding: Behavioral Contracts for Trustworthy Retrieval-Augmented Generation | 2026 | EMNLP | RAG 主题 | `开题重设计_百篇增读/02_RAG/GEN_2026_EMNLP_2026.emnlp-main.1494.pdf` |
| Lost at the End: Primacy Bias in Multimodal Retrieval-Augmented Question Answering | 2026 | EMNLP | RAG 主题 | `开题重设计_百篇增读/02_RAG/GEN_2026_EMNLP_2026.emnlp-main.1906.pdf` |
| Beyond Epistemic Collapse: Disagreement-Aware Scientiﬁc Retrieval-Augmented Generation | 2026 | EMNLP | RAG 主题 | `开题重设计_百篇增读/02_RAG/GEN_2026_EMNLP_2026.emnlp-main.2421.pdf` |
| FaithfulRAG: Fact-Level Conflict Modeling for Context-Faithful Retrieval-Augmented Generation | 2025 | ACL | RAG 主题 | `开题重设计_百篇增读/02_RAG/GEN_2025_ACL_2025.acl-long.1062.pdf` |
| VISA: Retrieval Augmented Generation with Visual Source Attribution | 2025 | ACL | RAG 主题 | `开题重设计_百篇增读/02_RAG/GEN_2025_ACL_2025.acl-long.1456.pdf` |
| HOH: A Dynamic Benchmark for Evaluating the Impact of Outdated Information on Retrieval-Augmented Generation | 2025 | ACL | RAG 主题 | `开题重设计_百篇增读/02_RAG/GEN_2025_ACL_2025.acl-long.301.pdf` |
| Adaptive Retrieval without Self-Knowledge? Bringing Uncertainty Back Home | 2025 | ACL | 相关组件/应用 | `开题重设计_百篇增读/02_RAG/GEN_2025_ACL_2025.acl-long.319.pdf` |
| Unanswerability Evaluation for Retrieval Augmented Generation | 2025 | ACL | RAG 主题 | `开题重设计_百篇增读/02_RAG/GEN_2025_ACL_2025.acl-long.415.pdf` |
| A Reality Check on Context Utilisation for Retrieval-Augmented Generation Lovisa Hagström | 2025 | ACL | RAG 主题 | `开题重设计_百篇增读/02_RAG/GEN_2025_ACL_2025.acl-long.968.pdf` |
| Stronger Baselines for Retrieval-Augmented Generation with Long-Context Language Models Alex Laitenberger and Christopher D. Manning and Nelson F. Liu | 2025 | EMNLP | RAG 主题 | `开题重设计_百篇增读/02_RAG/GEN_2025_EMNLP_2025.emnlp-main.1656.pdf` |
| Retrieval-Augmented Generation with Estimation of Source Reliability | 2025 | EMNLP | RAG 主题 | `开题重设计_百篇增读/02_RAG/GEN_2025_EMNLP_2025.emnlp-main.1738.pdf` |
| Diversify-verify-adapt: Efficient and Robust Retrieval-Augmented Ambiguous Question Answering | 2025 | ACL | RAG 主题 | `开题重设计_百篇增读/02_RAG/GEN_2025_NAACL_2025.naacl-long.56.pdf` |
| Training Language Models to Generate Text with Citations via Fine-grained Rewards | 2024 | ACL | 相关组件/应用 | `开题重设计_百篇增读/02_RAG/GEN_2024_ACL_2024.acl-long.161.pdf` |
| Generate-then-Ground in Retrieval-Augmented Generation for Multi-hop Question Answering | 2024 | ACL | RAG 主题 | `开题重设计_百篇增读/02_RAG/GEN_2024_ACL_2024.acl-long.397.pdf` |
| Enhancing Noise Robustness of Retrieval-Augmented Language Models with Adaptive Adversarial Training | 2024 | ACL | RAG 主题 | `开题重设计_百篇增读/02_RAG/GEN_2024_ACL_2024.acl-long.540.pdf` |
| RAGTruth: A Hallucination Corpus for Developing Trustworthy Retrieval-Augmented Language Models | 2024 | ACL | RAG 主题 | `开题重设计_百篇增读/02_RAG/GEN_2024_ACL_2024.acl-long.585.pdf` |
| An Information Bottleneck Perspective for Effective Noise Filtering on Retrieval-Augmented Generation | 2024 | ACL | RAG 主题 | `开题重设计_百篇增读/02_RAG/GEN_2024_ACL_2024.acl-long.59.pdf` |
| Learning to Generate Answers with Citations via Factual Consistency Models | 2024 | ACL | 相关组件/应用 | `开题重设计_百篇增读/02_RAG/GEN_2024_ACL_2024.acl-long.641.pdf` |
| DRAGIN: Dynamic Retrieval Augmented Generation based on the Information Needs of Large Language Models | 2024 | ACL | RAG 主题 | `开题重设计_百篇增读/02_RAG/GEN_2024_ACL_2024.acl-long.702.pdf` |
| SEER: Self-Aligned Evidence Extraction for Retrieval-Augmented Generation | 2024 | EMNLP | RAG 主题 | `开题重设计_百篇增读/02_RAG/GEN_2024_EMNLP_2024.emnlp-main.178.pdf` |
| RAG-QA Arena: Evaluating Domain Robustness for Long-Form Retrieval-Augmented Question Answering | 2024 | EMNLP | RAG 主题 | `开题重设计_百篇增读/02_RAG/GEN_2024_EMNLP_2024.emnlp-main.249.pdf` |
| Model Internals-based Answer Attribution for Trustworthy Retrieval-Augmented Generation | 2024 | EMNLP | RAG 主题 | `开题重设计_百篇增读/02_RAG/GEN_2024_EMNLP_2024.emnlp-main.347.pdf` |
| Synchronous Faithfulness Monitoring for Trustworthy Retrieval-Augmented Generation | 2024 | EMNLP | RAG 主题 | `开题重设计_百篇增读/02_RAG/GEN_2024_EMNLP_2024.emnlp-main.527.pdf` |
| Chain-of-Note: Enhancing Robustness in Retrieval-Augmented Language Models | 2024 | EMNLP | RAG 主题 | `开题重设计_百篇增读/02_RAG/GEN_2024_EMNLP_2024.emnlp-main.813.pdf` |
| TRAQ: Trustworthy Retrieval Augmented Question Answering via Conformal Prediction | 2024 | ACL | RAG 主题 | `开题重设计_百篇增读/02_RAG/GEN_2024_NAACL_2024.naacl-long.210.pdf` |
| PlanRAG: A Plan-then-Retrieval Augmented Generation for Generative Large Language Models as Decision Makers | 2024 | ACL | RAG 主题 | `开题重设计_百篇增读/02_RAG/GEN_2024_NAACL_2024.naacl-long.364.pdf` |

