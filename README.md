<p align="center"><img src="assets/logo.png" width="80" alt="Course Report Writer"></p>

<h1 align="center">Course Report Writer</h1>

<p align="center">把任务书、课程材料和实验记录整理成可编辑、可核验的中文报告。</p>
<p align="center"><a href="README.en.md">English</a> · <a href="#quick-start">快速开始</a> · <a href="#demo">封面与表格</a> · <a href="#verification">验证范围</a> · <a href="#star-history">Star History</a></p>

这个 Codex 技能最初是为了应付一个学期写不完的课程报告。现在支持实验报告、课程论文、项目报告与文献综述。可以沿用老师给的模板，也可以从内置 DOCX、LaTeX 或 Typst 模板开始。

<a id="quick-start"></a>

## 快速开始

**推荐使用 GPT-6.3 Astra high。** 在 Codex 中选择 GPT-6.3 Astra，推理强度设为 `high`。这是本项目编写完整报告、设计插图和复核排版时的首选配置。技能会沿用你选定的模型。

首次安装时，将本仓库放入 Codex 的技能目录。已经安装过的用户请先保留本地修改，再更新现有副本。

```sh
git clone https://github.com/xyzxyq/docx-course-report-writer.git ~/.codex/skills/docx-course-report-writer
```

在 Codex 中输入下面的请求，并附上可用的材料。

> 使用 $docx-course-report-writer，根据任务书和实验记录完成《智能系统分析与设计》课程报告。正文约 3500 字，需要 PDF。请先确认模板和写作要求。

### 动笔前会问什么

技能会先读已提供的材料，集中询问本份报告尚未确定的选项。必答项缺失时等待回复，修改同一份报告时只补问变化或缺失的部分。只读审查和维护技能无需填问卷。

| 要确认的事项 | 可以怎样回答 |
|---|---|
| 参考模板与要求 | 上传学校模板、评分细则、参考报告，或选内置模板。注明哪些要求必须遵守 |
| 交付格式 | Word 文档、LaTeX 或 Typst。只指定 PDF 时还会确认可编辑源格式 |
| 内容表述风格 | 正式学术、实验纪实、第一人称课程心得、沿用样稿或自定义 |
| 封面与校徽 | 沿用原封面、自备校徽、提供学校全称从官网获取，或不使用校徽 |
| 内置 AI 示意图 | 选择是否使用。启用后确认张数和矢量需求。可指定张数或明确授权按需决定 |

也可以在第一条消息中给齐要求，省去往返。

> 用内置 LaTeX 模板，正式学术风格，不放校徽。用内置生图做 2 张方法示意图，需要可编辑的矢量版，按 PPTX 复现。交付 PDF 和完整源码包。

选择官网校徽后，智能体会核实学校、校区和官方来源，下载到本地并记录出处。遇到同名学校、身份不明或素材不可用时会补问。已有合规校徽时不重复插入。校徽、实测曲线、原始截图均不计入 AI 示意图配额。详见[启动与校徽规则](references/intake-and-run-record.md)。

<a id="demo"></a>

## 三种格式的实际输出

三种封面均采用长题目和三人署名，姓名和学号为示例。点击封面或「三线表」查看原图。

<div align="center">

| LaTeX | Typst | DOCX |
|:---:|:---:|:---:|
| [<img src="docs/previews/latex-cover.png" width="168" alt="LaTeX 封面">](docs/previews/latex-cover.png) | [<img src="docs/previews/typst-cover.png" width="168" alt="Typst 封面">](docs/previews/typst-cover.png) | [<img src="docs/previews/docx-cover.png" width="168" alt="DOCX 封面">](docs/previews/docx-cover.png) |
| [三线表](docs/previews/latex-table.png) | [三线表](docs/previews/typst-table.png) | [三线表](docs/previews/docx-table.png) |

</div>

内置封面将**课程名称设为 26 pt**，“课程报告”为 18 pt，具体题目为 16 pt。长题目独立换行，副标题从破折号处另起一行。校徽等比缩放，封面和目录不显示正文页码。

正文表格使用白底黑色三线表，表题居上，图题居下。顶线和底线 1.5 pt、表头分隔线 0.75 pt，参考[广西医科大学论文规范](https://yjs.gxmu.edu.cn/tzxw/tzgg/P020220527598139251134.pdf#page=12)。需要完整边框时可指定黑色网格。学校强制规范优先。

### 选择合适的交付格式

| 格式 | 适用场景与交付要求 |
|---|---|
| [DOCX](references/chinese-docx-style.md) | 适合 Word/WPS 协作或套用学校模板。用 Python 和 python-docx 生成可编辑文档，在目标软件中更新域并核对分页。 |
| [LaTeX](skill-assets/latex/main.tex) | 适合公式、交叉引用和长篇论文。需要 XeLaTeX、latexmk、BibTeX 和中文 TeX 包。交付 PDF 和源码。 |
| [Typst](skill-assets/typst/main.typ) | 适合快速编译和预览。需要 Typst CLI 和匹配的中英文字体。交付 PDF 和源码。 |

Word 模板无法自动无损转换到其他格式。用户提供的文件先复制再编辑。需要适配时，先确认学校要求与允许调整的范围。参见[模板保真](references/template-fidelity.md)和[原生模板配置](references/native-templates.md)。

## 插图与项目报告

智能体会主动找出值得画的关系，绘制、插入并解释插图。例如[预约系统样例](docs/sample-report.pdf)用时间轴展示相邻时段和重叠时段的差别。关闭内置生图仍可绘制程序图和真实数据图。可指定纯文字或限制总图数。

**先判断画法。** 精确几何、时间轴和模块关系直接用 TikZ、PPTX 原生形状或程序绘制。复杂部件的遮挡和内部构造适合在授权后生成概念插图。若用户明确授权按需决定，全部适合直接画时可以零次生图。指定张数时先匹配合适的题材，有冲突先说明。参见[选型与提示词示例](references/academic-figure-examples.md)。

### 《智能系统分析与设计》实测

[5 页报告](examples/robot-path-report/report.pdf)的图 1.1 用内置生图解释机器人内部结构，再用 13 组原生对象复现。图 3.1 用 TikZ 按货架和折线路径的坐标直接绘制。可对照[原稿、实际提示词与复建方法](examples/robot-path-report/README.md)、[可编辑 PPTX](examples/robot-path-report/robot.pptx)和[矢量 PDF](examples/robot-path-report/latex/figures/robot.pdf)。

<p align="center">
  <a href="docs/previews/robot.png"><img src="docs/previews/robot.png" width="384" alt="机器人结构图的 PPTX 导出"></a>
</p>

### 代码块排版

三种内置格式都支持[正式代码块](references/code-blocks.md)。题名与语言置顶，按章编号，浅灰底和细线区分正文。源行有行号，自动折行不重复编号。[示例报告第 4 页](examples/robot-path-report/report.pdf)直接引用算例运行时使用的 Python 文件。

<p align="center">
  <a href="docs/previews/latex-code.png"><img src="docs/previews/latex-code.png" width="560" alt="LaTeX 代码 2.1"></a>
</p>

### 会议室预约时段对比

<p align="center">
  <a href="docs/previews/intervals.png"><img src="docs/previews/intervals.png" width="512" alt="预约时段对比图"></a>
</p>

[可编辑 PPTX](examples/sample-report/assets/intervals.pptx) · [单图 PDF](examples/sample-report/assets/intervals.pdf) · [示例报告 DOCX](docs/sample-report.docx)。此图基于示例程序的输入和返回值绘制，演示原生对象重建与矢量插入。

内置生图需要矢量版时，先生成参考图，再逐张[高保真重建](references/ppt-figure-reconstruction.md)。推荐交付可编辑 PPTX 与矢量 PDF，也可指定 SVG 等格式。按同尺寸对照原图、复现图和实际报告，检查文字、箭头、布局与矢量保留情况。选择位图时直接插入审核通过的原图。

**本项目的文件不进参考文献。** 源码、README、配置和日志用于核验实现与结果，路径和行号留在工作记录。文末只列正文实际引用并核实的外部文献。没有外部引文且无强制要求时省略整章。见[正反例与检查方法](references/source-quality.md#project-evidence)。

## 写作与交付检查

1. 对照任务书整理评分点、可用证据和缺口。实验结果来自真实记录，观点和推断分别表述。引文核对原始出处，默认采用 GB/T 7714-2015。
2. 只使用与任务相关的工具。复杂报告可按需分工，允许关闭[协作](references/multi-agent-workflow.md)。未启用 AI 生图时仍可使用实测曲线和已有插图。
3. 构建后检查实际渲染页面，重点核对封面、目录与正文页码、图表、公式和引文。修复后复验受影响的部分。没有通过的检查单独说明。

<a id="verification"></a>

## 本地运行与验证

脚本使用 Python 3.10+。只需安装所选格式的依赖。以下为仓库根目录下的测试命令。

```sh
python -m pip install python-docx Pillow pypdfium2 PyMuPDF
python -m unittest discover -s tests -v
```

在技能流程中，智能体记录已确认的选择，运行 [report_intake.py](scripts/report_intake.py) 并将同一记录传给构建路由。用户无需手写 JSON。独立的底层命令仍可用于无交互测试。下面的命令仅编译示例，提交前必须替换元数据、正文和样例材料。

```sh
python scripts/route_report_output.py --format latex --source skill-assets/latex/main.tex --output output/latex.pdf
python scripts/route_report_output.py --format typst --source skill-assets/typst/main.typ --output output/typst.pdf
python scripts/route_report_output.py --format docx --draft examples/sample-report/report-draft.md --root examples/sample-report --course "软件开发实践" --title "会议室预约系统的时段冲突判定" --output output/report.docx
python scripts/preview_docx.py output/report.docx output/checked
```

最后一条命令需要 LibreOffice 和中文字体，仅处理新生成、包含内置封面和自动目录的 DOCX。它在新目录中创建副本，根据 PDF 大纲与正文页脚回填目录，再导出验证。原文件保持不变。Word/WPS 的实际外观仍需在目标软件中检查。

[测试记录](docs/verification-2026-12-18.md) · [环境与导出命令](references/output-formats.md) · [Windows Word 更新域](references/windows-word-fields.md) · [验收清单](references/report-qa-checklist.md) · [平台支持](docs/platform-support.md)

<details>
<summary>旧版完整报告与插图案例</summary>

- [多智能体协作研究综述](examples/multiagent-report/README.md)包含三种格式、原始文献清单和可编辑插图。旧版 DOCX 预览的目录仍待更新。
- [深度学习课程报告 PDF](docs/deep-learning-architecture-report-demo.pdf) · [可编辑 DOCX](docs/deep-learning-architecture-report-demo.docx)
- [AI 架构示意图](docs/ai-prompting-one-pass-attention-demo.png) · [训练流程示意图](docs/ai-prompting-training-flow-demo.png) · [TikZ 源码](docs/tikz-chinese-training-flow-demo.tex)

这些是历史样例。当前封面和表格以本页上方预览为准。

</details>

## Star History

<p align="center">
  <a href="https://github.com/xyzxyq/docx-course-report-writer/actions/workflows/star-history.yml"><img src="https://github.com/xyzxyq/docx-course-report-writer/actions/workflows/star-history.yml/badge.svg" alt="定时任务状态"></a>
  <a href="https://github.com/xyzxyq/docx-course-report-writer/stargazers"><img src="https://img.shields.io/github/stars/xyzxyq/docx-course-report-writer?style=flat" alt="GitHub Stars"></a>
</p>

<p align="center">
  <a href="https://www.star-history.com/#xyzxyq/docx-course-report-writer&amp;Date"><img src="docs/star-history.svg" width="480" alt="Star History"></a>
</p>

[工作流](.github/workflows/star-history.yml)计划每天北京时间 08:17 运行，也支持手动触发。图来自 Star History，可能存在调度和缓存延迟。[GitHub 数据快照](docs/star-history.json)按当前保留星标的用户的加星日期汇总，取消星标会改变过去的数据，快照时间只在数据变化时刷新。图表校验失败或记录数不符时不提交。若本地仍显示旧图，先对照上方 Actions 状态与本地分支版本。
