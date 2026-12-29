# Figures And Diagrams

Review terminology below refers to the reviewer selected under `multi-agent-workflow.md`. Follow SKILL.md: one full review and the shared stopping criteria.

定量实验图优先用可用的 PlotProof，依据[实验核对](evidence.md)检查原始数值和最终位置。配图前记录统一术语、方法颜色、线型、字号和单位。局部修改按[修订与预览](revision.md)复核受影响图文。要求预览时将未获准图留在工作区。

## 主动识别并完成配图

写提纲时逐节寻找最难用文字理解的关系，直接规划成图。复用现有图像记录，每张只记“段落与问题 → 证据 → 图形 → 预期读法”。用户无需提供图单或指定绘制位置。按需完成绘图、渲染及正文插入，不能以提示词、图位占位符、待画清单或附件代替成品。

| 读者在问什么 | 优先画什么 | 插入位置 |
|---|---|---|
| 请求经过哪些服务，状态在哪里改变 | 从实际接口与调用关系画组件图，必要时单独画失败支路 | 系统设计总述之后、分模块展开之前 |
| 什么条件会触发拒绝或重试 | 同轴时间区间、状态迁移或小型决策树，只选一种最直观的表达 | 提出规则之后、解释边界条件之前 |
| 实验组只改变了什么 | 对齐共同条件，凸显单一差异。真实分组与控制方式来自记录 | 实验设计段之后、报告结果之前 |
| 变化有多大，何时开始偏离 | 从已核实数据绘制对应曲线、分布或差值图，标清单位和范围 | 首次讨论该结果附近，与解释同页优先 |
| 文献间的方法有何不同 | 按已读文献对照概念关系，明确哪些是作者的归纳 | 第一次引出比较维度后 |

**按信息需求画图**。完整技术报告含可核实的关键结构、过程、空间关系或数据趋势时，必须主动制作或选用相应插图。若全篇无图，交付前回看可视化机会，能改善理解就补画。纯文字要求、限定范围的修订或确无适合内容时尊重原约束。没有实测数据就画有依据的结构或机制，不能编造趋势。内容简单时一张清楚的图足够。总图数与 AI 专项数量分别核对。

**插图位置与表达**。先写一句读者应观察的关系并引图号，再放图和正式图题，随后解释关键差异与适用条件。不要复述所有标签。用同一术语串起段落、图和图题。自动浮动后检查阅读顺序、图题同页、跨页留白与编号。除非任务要求，不将关键图集中堆在文末。

**实际尺寸复查**。先缩至正文宽度，遮住图题，检查读者能否辨认主要对象、方向或关键差异。行文为中文时优先中文短标签，保留必要缩写。默认以接近图题的字号设计，缩放后以约 9–10.5 pt 为起点。优先直接标注，减少图例和折返箭头。每条连接线有可见起点、终点与唯一路径。无法一眼追踪就换构图、分组或删去次要层次，禁止继续缩小文字。查灰度、中文字形、边距与边界，任何悬空箭头、遮挡、错连、乱码都要修复并重新插入。

示例见[预约时段的边界判定](../examples/sample-report/report-draft.md)。比较时段是否重合，用对齐的时间轴让读者直接看出交集，避免把几种情况挤进一张流程图。

## 先判断画法

把“最难解释的关系、哪项必须准确、采用的画法”合在原有记录的一行。先检查直接绘制能否完整表达，不能仅根据“学术、复杂、矢量、好看”等字眼决定生图。选择可准确表达、方便改动且代价低的办法。

| 不能丢失的内容 | 首选做法 | 容易选错的例子 |
|---|---|---|
| 实验、实物、界面或特定设备的真实外形 | 原数据绘图，核实的原图、截图、实拍或 CAD | 缺失实测记录时生图补证据 |
| 距离、角度、比例、公式或精确边界 | LaTeX 优先 TikZ，计算图由程序输出，标注跟随坐标 | 两个矩形和一条绕行折线先生成再描摹，近似轮廓改变了间隙 |
| 模块、时序、层级、少数图元组成的对照 | PPTX 原生图元和连接符、TikZ、SVG 或数据驱动布局 | 流程框很多时应拆图或分组，堆叠的复杂度不构成生图理由 |
| 需要理解异形部件、曲面、空间遮挡或内部层次，且目的为概念说明 | 有合适原图先复用。在授权下用内置生图，按矢量选择复现 | 将概念剖面当成某台设备的真实装配图 |

**同篇可以混用。** [机器人实测](../examples/robot-path-report/README.md)中，读者需要辨认雷达、控制板和轮组的遮挡关系，用概念剖视图。换成“圆盘能否通过货架”这个问题，形状、尺寸和临界相切都已知，直接按坐标绘图。复杂底图上的数值、公式或测量标记由可核验数据生成，和概念图分开排，避免让模型猜。

初问时主动建议合适的图种与数量。已启用 AI 也要逐图判断。按需授权只画足以解释问题的图。数量固定时先在全文找真正需要形态表达的问题，无法满足就提出具体调整并等待该项答复，同时完成独立部分。用户点名要求工具试验时遵从并交代适用边界。没有必要为 DOCX 或 Typst 的简单插图安装 TeX。

## Data Plot Semantics

For data plots, identify the question, variables, units, grouping and sample size before choosing a chart. Use saved data and existing plotting tools; this does not add a mandatory EDA pipeline or a new approval step.

- Show variation or individual observations when an aggregate would hide information needed for the comparison, especially with small samples. Connect points only when their order/continuity has meaning; explain axis transformations or truncation that could change interpretation.
- Define error bars/bands in the caption (for example SD, SEM or a stated confidence interval), the sample size and what counts as an independent observation. Identify tests/corrections only when significance is actually reported; never invent uncertainty or significance from summary values alone.
- Use distinguishable colors plus labels, markers or line styles where needed. Check labels, legends and intervals at the final insertion size; a grayscale preview is useful when print use or color-only encoding makes it relevant.

Choose conventions that suit the assignment and evidence; no universal journal-size preset or blanket chart-type ban applies. These checks share the existing review and repair budget.

## Real Experiment Screenshot Rules

Use these rules when screenshots are evidence:

- Run the program or command for real before capturing.
- If the user asks for real screenshots, capture an actual visible terminal/application window. Do not substitute a log-rendered image or screenshot-like render.
- Save raw logs or terminal output separately.
- Keep raw screenshots when possible, then create annotated copies for the report.
- Crop to the useful area but retain enough command/result context to prove what was run.
- For terminal screenshots, include visible command context: prompt/current directory when useful, exact command, key output, and verification line.
- For browser screenshots, capture the actual rendered page or target region after the intended content is visible, then inspect the screenshot before using it.
- If a server and client are both part of the proof, capture each role separately when needed.
- Log-rendered images may be used only when acceptable for the task, and must be labeled as rendered logs, not screenshots.

## Red Box Annotation Rules

For highlighted experiment results:

- Use red boxes to mark key proof regions.
- Add a short red text label for each box.
- Keep each label within 10 Chinese characters.
- Use transparent label background unless the user explicitly requests a filled label.
- Keep labels inside image bounds and avoid covering the evidence text.
- If the user wants a human-marked look, use mild deterministic jitter: uneven padding, slight line movement, and small line-width variation.

## When AI Image Generation Is Appropriate

Use [intake](intake-and-run-record.md). Only for suitable subjects with explicit opt-in, a count choice and a vector choice, load [AI prompting](ai-image-prompting.md) and use the available image tool. Pick a concrete mechanism or comparison grounded in a report paragraph. Plan once in the figure ledger. Real data, interface captures and school logos remain separate.

For direct insertion use the accepted, fully labelled raster without overlays. For requested vectors generate first, then [reconstruct and compare](ppt-figure-reconstruction.md). Include a single chapter-numbered caption in the report identifying conceptual artwork as a schematic. Check for hallucinated labels, directions, values and logos at insertion size. Respect fixed counts or report actual use under delegated selection. Do not silently substitute other artwork.

## Captions And Provenance Placement

Every image inserted into the final report needs a formal figure caption immediately below the image. Use chapter-scoped numbering: `图<chapter>.<index> 标题`. Reset the second number when the chapter changes, and keep captions consistent with the chapter number after heading renumbering.

Do not place raw provenance lines such as `图片来源：Codex image tool 生成；AI-generated, non-evidence...` below figures in the report body by default. They make the report look like a draft and compete with the formal caption. Put source/provenance details in `image-attributions.md`, or the figure ledger. Only render visible source lines when the user, template, publisher, or assignment explicitly requires them.

Also keep production-process claims out of report-visible content. A figure, caption, nearby paragraph, or table cell should not explain itself by naming source encoding, drawing languages, compilers, rendering engines, image-generation tools, prompt mechanics, screenshot scripts, or QA scripts. Those details are useful engineering evidence, but they belong in the run record, figure ledger, source comments, or attribution sidecar. The report-visible page should explain the subject matter, not the toolchain used to create the page.

## TikZ Guidance

TikZ is recommended for clean, reproducible diagrams when the report needs:

- flowcharts
- route maps
- architecture-like structures
- layered concept diagrams

Use TikZ when it helps maintain the diagram; no fixed tool priority overrides the task or available environment. Python remains appropriate for Matplotlib/Seaborn charts, image grids, confusion matrices from real data, or other data-derived figures.

If TikZ is used:

1. Keep the `.tex` source.
2. Render to `.pdf`.
3. Preserve vector PDF for LaTeX. For DOCX use the builder’s PDF/SVG route. For Typst use a compatible vector export. Verify vector preservation when required.
4. Inspect the rendered image before insertion.
5. Inspect the final PDF after insertion.

## Windows Chinese Encoding For Figures

Chinese text on Windows can fail in two separate ways: Chinese paths may be decoded incorrectly, and Chinese labels inside figures may become mojibake even when the file path is ASCII-safe. Treat both as rendering defects.

When a TikZ, LaTeX, Python, SVG, or plotting source contains Chinese labels, titles, legends, captions, or node text:

- write a UTF-8 source file first, then execute the compiler or interpreter from that file
- do not pipe Chinese source code through a PowerShell pipeline, here-string, or command argument if the content will be parsed by LaTeX, Python, or another drawing tool
- use XeLaTeX for TikZ sources that contain Chinese text
- set an explicit CJK font, preferably a Windows font such as `Microsoft YaHei`, `SimSun`, or `Noto Sans CJK SC` when available
- for Python plots, set an explicit Chinese-capable font before drawing text
- keep Chinese labels short and manually wrapped
- inspect the rendered figure, not just the source, before inserting it into DOCX/PDF

If Chinese labels inside figures still render as boxes, question marks, missing glyphs, or mojibake, stop and fix the source encoding or font selection. Do not accept the figure and do not explain it away in the caption.

For report-scale TikZ, the default should be conservative and spacious:

- prefer one main reading direction: left-to-right or top-to-bottom
- use explicit node dimensions such as `text width`, `minimum width`, `minimum height`, `inner sep`, and `align=center`
- wrap long Chinese labels manually; avoid forcing paragraph-length text into a small node
- keep module names short and move explanations to captions or nearby prose
- use `node distance`, grid/layer alignment, or fixed coordinates so boxes do not drift into arrows
- prefer orthogonal routing with `|-`, `-|`, `out/in`, or named intermediate coordinates
- use `shorten >=` and `shorten <=` so arrowheads do not hide under node borders
- avoid diagonal arrows unless the relation cannot be shown orthogonally
- split dense pipelines, timelines, and multi-lane systems into multiple figures before arrows become tangled

For report-scale TikZ, also check:

- arrows use explicit anchors such as `node.east -- node.west`, `north`, `south`, or orthogonal routes instead of vague diagonal lines
- arrowheads remain visible after DOCX/PDF scaling
- node spacing is large enough that arrows do not hide behind boxes
- labels do not touch node borders, arrow shafts, arrowheads, legends, or captions
- labels remain fully inside their boxes after PDF/PNG conversion and DOCX scaling
- no text is clipped, squeezed, overprinted, or placed on top of another visual element
- every edge label, if used, has enough white space and does not sit directly on the arrow line
- timeline arrows point to the intended event/card
- swimlanes, layers, and long pipelines are split or routed when a single dense diagram becomes confusing
- no factual label, score, or final-result statement in `.tex` is stale after the user corrects the report facts

User feedback such as "arrows are messy", "layout is confusing", or "the TOC/figure is gone" is a failed visual QA test. Fix the source generator or TikZ source, regenerate every derived asset, and inspect the final report page.

## Strict TikZ And Diagram Acceptance Gate

A diagram is not acceptable if any of the following is true in the rendered image or final PDF page:

- an arrow crosses through a node, text label, caption, legend, or important evidence region
- an arrowhead is hidden by a node border, outside the crop, too small to see, or points to the wrong object
- two or more arrows overlap closely enough that the reader cannot distinguish their paths
- a text label touches or overlaps a box border, arrow, arrowhead, icon, legend, or another label
- a node contains too much text for its width and the line breaks look cramped or unbalanced
- a label is visually detached from the module it describes
- dense crossings make the graph look clever but harder to read
- the diagram only looks acceptable in the source editor but becomes cramped after DOCX/PDF scaling

Required repair order:

1. Increase whitespace: larger canvas, larger `node distance`, larger nodes, shorter labels.
2. Route arrows explicitly: anchors, orthogonal paths, intermediate coordinates, `shorten >=`, and `shorten <=`.
3. Move explanatory text out of nodes into captions, side notes, or a table.
4. Split the diagram by chapter, phase, lane, or abstraction level.
5. If two source-level revisions still fail, discard the crowded layout and rebuild a simpler diagram from scratch.

Do not accept a diagram by saying "the meaning is still understandable." The standard is readable, accurate, and visually clean at the final report size.

## Mandatory Review And Revise Stage

Every generated flowchart, pipeline, architecture diagram, timeline, mechanism figure, or process illustration must pass a final Review And Revise stage after rendering and before insertion or delivery. This applies to TikZ, Mermaid, SVG, Matplotlib annotations, one-pass AI-generated visuals, screenshots with arrows, and any other method used to draw process-like graphics.

Arrow audit checklist:

- each arrow starts from the intended source module and ends at the intended target module
- arrowheads are visible and not hidden by node borders, labels, or image cropping
- arrows do not cross through unrelated boxes, text, legends, captions, screenshots, or important evidence
- unavoidable crossings are rerouted, separated, labeled, or the diagram is split into smaller figures
- arrow direction is visually obvious after final DOCX/PDF scaling
- timeline arrows point to the matching time point/event card
- swimlane arrows stay in the correct lane unless an intentional cross-lane transition is clearly shown
- node spacing is increased when arrowheads or line segments become cramped

Text-layout audit checklist:

- every label stays inside its intended node or label area
- no label touches a node border unless the design intentionally uses a borderless label
- no label overlaps an arrow, icon, legend, figure border, caption, or another label
- Chinese labels are manually wrapped when needed and remain balanced
- font size is large enough after DOCX/PDF scaling
- node padding is large enough that text does not look squeezed
- explanatory prose is moved out of boxes when it makes the box crowded
- visible figure text does not contain production-process claims about encoding, drawing tools, generation tools, renderers, prompts, or QA mechanics

Revision rule: if any arrow or label weakens clarity or aesthetics, revise the source layout and regenerate. Do not deliver with a note saying the reader can infer the direction or tolerate the overlap.

## Data Plot And Result Figure Rules

When improving experiment-result analysis:

- derive plots from real logs, CSVs, prediction files, submission records, or verified metrics
- save the extracted data table next to the plot when possible
- keep final, intermediate, probe/debug, and server-submission scores in separate series or clearly labeled rows
- do not invent confusion matrices or per-class accuracy when labels are unavailable
- scan plot titles, legends, CSV labels, captions, TikZ sources, DOCX text, and PDF text for obsolete scores
- if the user corrects a score, rebuild all dependent figures and rerun text scans for forbidden values

## External Source Screenshot Rules

Do not trust a web screenshot because the URL is authoritative. Inspect the visible content:

- If it shows the intended official page/article/table, it can be used with source attribution.
- If it shows 403, CAPTCHA, login prompts, cookie-blocking overlays, blank pages, or unrelated redirects, it is not valid evidence.
- If it captures the wrong tab, stale browser state, loading skeleton, or an error overlay, retake it after navigating and waiting for the intended content.
- When access is blocked, use a source-backed metadata card, DOI/PubMed/official-title table, or manually verified citation record instead of inserting the broken page.

## Paper Figure Crop Rules

- Prefer open-access PDF or high-quality publisher images when available.
- Keep enough surrounding context that labels and arrows still make sense.
- Remove unrelated surrounding body text where possible.
- Record:
  - source title
  - page number
  - DOI or canonical URL
  - whether the figure was cropped or otherwise prepared

Do not redraw a paper's method logic unless the user explicitly wants a simplified interpretation figure.

## Per-Figure QA

For every figure, check three stages:

1. Source-stage QA
   - Is the original asset readable?
   - Are key labels, arrows, or panels intact?
2. Pre-insertion QA
   - Is the crop or render clean?
   - Is the file sharp enough for DOCX?
   - Is the format appropriate?
3. Final-document QA
   - Is the figure large enough in PDF?
   - Are labels readable without excessive zoom?
   - Do caption and source lines remain visually associated?
   - Does the figure actually help in the chapter where it appears?
