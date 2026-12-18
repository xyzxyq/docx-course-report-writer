---
name: docx-course-report-writer
description: 撰写、修改或检查中文课程报告、实验报告、项目报告、课程论文和文献综述。支持 DOCX、LaTeX、Typst 及 PDF 成品。生成或修改前必须先确认模板、格式、写作风格、封面校徽和内置 AI 插图选择，启用时还要确认数量与矢量需求。
---

# Course Report Writer

## 先询问，等回答

**创建或修改报告时，第一步必须向用户询问本份报告尚未明确的选项。先问再写，发出问题不等于得到回答。** 只读评审、纯环境检查和维护本技能不触发问卷。沿用本份报告已确认的答案，不跨报告搬用姓名、校徽或生图授权。

用宿主的问答工具一次收集缺项，工具不可用就用短文本。先看用户已给的材料，附带任务书、字数、课程名和封面信息只补问必要缺口。

1. **参考模板**　有学校模板、评分要求或可供参考的报告吗？支持文件、链接、沿用现稿或使用内置模板。确认哪些要求必须照做。
2. **交付格式**　DOCX 便于 Word/WPS 协作但分页可能变化，LaTeX 适合公式与引用但需编译，Typst 预览快但模板兼容性有限。后两者交付可编辑源码和 PDF。只有 PDF 要求或附件扩展名时仍需确认源格式。
3. **内容风格**　正式学术、实验纪实、第一人称课程心得、沿用样稿或自定义？按选择调整叙述视角、论证和细节密度。
4. **学校与校徽**　是否保留原封面、自备校徽、提供学校全称由我从官网查找并插入，或不加校徽？无封面则跳过。已有正式模板优先保留，不重复放徽。
5. **内置 AI 生图**　根据材料先给一句建议，再问是否启用内置生图。说明哪部分值得生图，哪些图将直接绘制。关闭则跳过下一项。
6. **仅启用时，两个必答项**　最终插入几张 AI 示意图（正整数，或明确授权按需决定）？**需要矢量图吗？** 需要时先生成，再高保真复现为可编辑 PPTX 并导出矢量图插入报告。也可指定其他矢量格式。不需要则直接插入审核通过的位图。

**必答项未齐就等待**。可只读检查材料，禁止起草、改稿、生图、派发写作和构建。预选、沉默、工具返回“已发送”均不算回答。缺失只追问缺项。按[交互与记录](references/intake-and-run-record.md)在交付源码目录外记录选择，通过 `python scripts/report_intake.py <record.json>` 后开始。使用构建路由时传入同一 `--intake`。用户改主意时更新对应选项并复查依赖项。

## 自主完成

- **主动发现缺口**。从任务书推导评分点、结构、所需证据和验收方法。核查模板版本、匿名要求、篇幅、引用要求与编译条件。已知学校且选择官网校徽时主动检索、核实、下载、插入并记录来源，按[校徽规则](references/intake-and-run-record.md#school-logo)处理。不要让用户代做可验证的查找。
- **按需选工具**。仅加载本次有用的检索、写作、绘图或[专项流程](references/workflow.md)。复杂报告确需协作时遵循[协作设置](references/multi-agent-workflow.md)，首次说明实际可用配置。小改动直接做。禁止重复计划、嵌套委派和重复全篇审查。
- **按证据写作**。按题目和评分权重分配篇幅。用具体问题、方法、结果与局限组织内容，区分观察与推断，不编造个人经历、实验或截图。复用原始数据，排版修复不重跑实验。长任务脱离会话运行并保留日志。
- **主动配图并插入**。写完整报告时同步规划图文，主动找出最值得画的关系，自己选图、绘制、插入和复核，不等用户逐图指定。项目报告优先解释系统边界、数据流或关键分支，实验报告优先画真实结果与对照。正文先引出问题和图号，图放在首次讲解附近，图后说明读图所得。遵循[选图与版面检查](references/figures-and-diagrams.md)。禁用内置生图仍应自主绘制有用的程序图或数据图。遵守纯文字、总图数与局部修改范围，不凑数。
- **按格式构建**。先复制用户模板，保护已有内容。DOCX 参照[模板保真](references/template-fidelity.md)与[中文样式](references/chinese-docx-style.md)。无模板时用内置封面。LaTeX / Typst 复制[对应原生项目](references/native-templates.md)。使用[构建与导出命令](references/output-formats.md)。默认一页封面，课程名比“课程报告”大，题目独立换行，姓名学号逐一对应。自动目录独页，正文页码从 1 开始，有参考文献时另起页。数据表默认用黑色三线表，表题居上、图题居下。需要全框时使用黑色网格，不使用蓝底。明确的学校要求优先。

## 文献与插图

**项目文件严禁列入参考文献。** 源码、README、配置、测试日志、截图、内部说明和会话记录只作核验依据。正文直接说明实现与验证结果，路径、行号留在工作记录。只列正文实际引用且核实过的外部文献。没有外部引文且无强制要求时省略整章、目录项和分页。不得用项目材料或无关论文凑数。详见[项目报告示例](references/source-quality.md#project-evidence)。

For cited claims, keep a [Reference Metadata Ledger](references/source-quality.md) before drafting. Verify author, title, date, source type, DOI or canonical URL. Do not invent reference metadata. Match central claims to passages or raw results, check units and calculations. Unless specified otherwise use GB/T 7714-2015, superscript bracketed numeric citations and template-consistent reference list typography. Use native citation engines where available.

**先判断画法，再调用工具**。逐图问“直接画会丢失什么信息？”数据和界面用真实记录。坐标、几何、流程、时序、拓扑可由规则描述时直接用 TikZ、PPTX 原生对象或程序绘图。即使已启用生图也不要为这种图多做一次生成与描摹。仅在复杂形态、空间遮挡、剖面等有明确增益时，将授权用在[概念插图](references/academic-figure-examples.md)。混合任务逐图分配，精确标尺与结果独立绘制。固定张数缺合适题材时先说明和协商，按需授权可零张。遵守用户点名的画法。

生成前按已选文风、段落和证据写[每图提示词](references/ai-image-prompting.md)。需要矢量时[分组重建](references/ppt-figure-reconstruction.md)，对照原稿、真实导出和最终页面。代码用[可编辑代码块](references/code-blocks.md)，核对引用、缩进、换行与分页。

Use knowledge-structure-driven information architecture for generated figures. Map named modules, directional relationships and a visible text plan. Direct insertion needs readable final text labels in one-pass text-to-image output. Faulty labels must be regenerated or resolved with the user.

## 验收与纠错

在允许配图的范围内，若关键机制仍难理解或图在成品中难读，先补画或重排。按[验收清单](references/report-qa-checklist.md)检查真实成品。DOCX 先检查结构，再更新目录域并导出。使用内置封面且只有 LibreOffice 时，优先运行 `scripts/preview_docx.py`，核对目录页码和正文。原生格式检查最终编译日志与源码复建。用 `scripts/render_pdf_review_pages.py` 渲染，检查首页、目录页码、图文和引用。首次完整构建逐页查看，缩略图只用于定位。修复后复验受影响内容及后续分页。

验证失败时按[审阅流程](references/actor-critic-loop.md)定位原因并集中修复。有新证据就继续，尊重用户预算，不原样空转。反复出现的缺陷参考 [history-derived experience](references/experience-lessons.md)。交付成品、可编辑源文件和必要资源，说明实际验证范围与未通过项。自查与独立审查分开表述。
