<p align="center"><img src="assets/logo.png" width="68" alt="Course Report Writer 项目标识"></p>
<h1 align="center">Course Report Writer</h1>
<p align="center"><strong>用实验记录写清结果，按老师批注改稿，交付可编辑的中文课程报告。</strong></p>
<p align="center"><a href="README.en.md">English</a> · <a href="#quick-start">上手</a> · <a href="#feedback">改稿</a> · <a href="#figures">图表</a> · <a href="#demo">版式</a> · <a href="#verification">验证</a></p>

[![会议室预约和机器人路径规划的真实报告页，展示时间轴、结构图、公式、代码和三线表](docs/previews/report-gallery.png)](examples/robot-path-report/report.pdf)

<p align="center">会议室预约　<a href="docs/sample-report.docx">可编辑 Word</a> · <a href="docs/sample-report.pdf">4 页 PDF</a><br>机器人路径　<a href="examples/robot-path-report/robot.pptx">插图 PPTX</a> · <a href="examples/robot-path-report/report.pdf">5 页 PDF</a></p>

这个 Codex 技能最初是为了应付一个学期写不完的课程报告。现在，无论是实验报告、课程论文、项目报告还是文献综述，都可以从一份学校模板、一组测试记录，或者一份老师刚批过的 Word 文档开始。

<p align="center">
  <img src="assets/coursework-overload.jpg" width="44%" alt="我怎么不记得有这么多作业？">
  <img src="assets/coursework-done.jpg" width="39%" alt="我作业写完了">
</p>

- **从头写**　读任务书，按评分细则组织篇幅。用真实数据解释结果，指出哪些结论还缺证据。
- **接着改**　指定小节或批注，保留原稿和未要求修改的内容。只想检查时，也可以让它列出问题和页码。
- **交付可编辑的文件**　保留 Word 文档，或拿到 LaTeX / Typst 源码和 PDF。图表、代码和参考文献可以继续改。

<a id="quick-start"></a>

## 开始使用

首次安装，在终端运行以下命令。已有副本请先保留本地修改。

```sh
git clone https://github.com/xyzxyq/docx-course-report-writer.git ~/.codex/skills/docx-course-report-writer
```

在 Codex 中附上材料，点名 `$docx-course-report-writer`。可以直接试试这两种请求。

> 用 $docx-course-report-writer，根据任务书、实验日志和评分表写一份 3500 字左右的实验报告。用学校 Word 模板，保留封面，正式文风。不用 AI 生图，用实测数据画结果图。重点分析失败用例。

> 用 $docx-course-report-writer，只根据老师的批注修改第 2.2 节，保留其他内容和原批注。给我修改后的 Word、PDF 和改动说明。

新建时只补问缺少的选择。修订现稿时沿用未涉及的设置。**只想看效果？** 下载[带批注的练习稿](examples/feedback/draft.docx)，使用第二条请求。

<details>
<summary>模板、校徽、文风和 AI 插图怎么选？</summary>

- 有学校模板就附上，并说明哪些格式必须遵守。无模板可选内置版式。新建报告只要求 PDF 时，还需确定可编辑源格式。
- 可选正式学术、实验纪实、第一人称心得或沿用样稿。个人经历和实验结果需要材料支持。
- 封面可保留原样、自备校徽、按学校全称从官网核实获取，或不放校徽。[查看校徽与隐私规则](references/intake-and-run-record.md)
- 使用内置 AI 插图需明确授权、最终张数和是否需要矢量版。也可授权按需决定张数。说“先给我看预览”就会等你确认再复现。禁用 AI 生图仍可直接绘制数据图、时间轴或流程图。纯文字要求优先。
- 本项目偏好 GPT-6.3 Astra、推理强度 `high`。沿用你在宿主中选择的模型，复杂任务可以按需启用或关闭[协作](references/multi-agent-workflow.md)。

</details>

<a id="feedback"></a>

## 一条批注，改好一段分析

[4 页预约报告](docs/sample-report.pdf)的第六组测试中，申请时段为 09:30 至 11:30，完整覆盖了 10:00 至 11:00 的已有预约。老师在练习稿上留下了一条批注。

> 请用第六组解释为什么只检查端点会漏判，并说明差异。

**修改前**　读者只能看到“有效”，看不出哪条规则经受了检验。

[![修改前的第 2.2 节只笼统评价方法有效](docs/previews/feedback-draft.png)](examples/feedback/draft.docx)

**修改后**　两个端点均落在已有预约之外，实际重叠却有 60 分钟。这一组输入就能说明为什么要计算交集。

[![修改后的第 2.2 节解释了第六组反例和交集时长](docs/previews/feedback-revised.png)](examples/feedback/revised.docx)

这次只改了一个正文段落。原文件、批注、表格和图片都保留了。LibreOffice 导出前后均为 4 页，前 3 页像素一致。[带批注的 PDF](examples/feedback/revised.pdf) · [对照修改记录](examples/feedback/edits.json) · [复现这次改稿](examples/feedback/README.md)

### 从评分要求找到正文证据

同一份报告可以检查两遍。写之前分配篇幅，写完再找每项要求对应的文字、数据和解释。下表使用**演示权重**分配 800 字，定位结果不代表教师评分。

| 要求 | 字数 | 成稿中如何回答 |
|---|---:|---|
| 边界定义 | 120 | `1.1` 为什么前一场结束时，下一场可以开始？ |
| 计算方法 | 160 | `1.2` 如何区分无效输入与零重叠？ |
| 实验对照 | 200 | `2.1` 同一笔原始预约，七组申请分别得到什么结果？ |
| 反例分析 | 240 | `2.2` 哪一组会让端点判断失效？ |
| 适用条件 | 80 | `2.3` 这些测试能说明并发写入安全吗？ |

[查看演示评分表](examples/sample-report/checks.json) · [运行七组用例](examples/sample-report/booking.py) · [核对结果 CSV](examples/sample-report/results.csv) · [不同报告怎么写](references/report-archetypes.md)

<a id="figures"></a>

## 同一篇报告，三种画法

[《室内移动机器人的路径规划》](examples/robot-path-report/report.pdf)只有 5 页。读者先要看懂机器人的结构，再判断机身能否穿过货架，最后权衡绕行的代价。

### 先看结构，保留可编辑部件

| 概念原稿 | 可编辑 PPTX |
|:---:|:---:|
| [<img src="examples/robot-path-report/reference.png" width="320" alt="机器人剖面概念原稿">](examples/robot-path-report/reference.png) | [<img src="docs/previews/robot.png" width="320" alt="机器人部件和标注的实际导出">](examples/robot-path-report/robot.pptx) |

图 1.1 用 13 组原生对象重建，保留轮组遮挡、机身层次和四处标注。你可以在 PPTX 里改文字和部件颜色。结构示意不作为实物尺寸依据。

[实际提示词](examples/robot-path-report/prompt.txt) · [可编辑 PPTX](examples/robot-path-report/robot.pptx) · [矢量 PDF](examples/robot-path-report/latex/figures/robot.pdf) · [复现过程](examples/robot-path-report/README.md)

### 再看路径，坐标决定轮廓

<p align="center"><a href="examples/robot-path-report/latex/figures/routes.tex"><img src="docs/previews/routes.png" width="620" alt="按原始坐标绘制的直行路径、绕行路径与障碍物膨胀区域"></a></p>

灰块为货架，橙色虚线圈出考虑机身半径后中心不能进入的区域。图 3.1 直接由 [TikZ 坐标](examples/robot-path-report/latex/figures/routes.tex)绘制。

### 最后看数据，差一厘米会怎样？

<p align="center"><a href="examples/robot-path-report/clearance.pdf"><img src="docs/previews/clearance.png" width="690" alt="四个机身半径下，直行与绕行净间隙的配对图，直行在 0.30 米时触及零线"></a></p>

半径从 0.29 m 增至 0.30 m，直行的净间隙从 1 cm 变为零。按本算例的接触判定规则，直行已不可通过。绕行仍有 0.733 m 的间隙，但要多走约 3.003 m。

这是根据表 3.1 补绘的结果图。可以从 CSV 复算八个点，再用图中刻度反查坐标。数值来自几何计算，未进行实车测试。环境中有 PlotProof 时优先用于实验结果图。

[原始 CSV](examples/robot-path-report/latex/results.csv) · [可编辑 SVG](examples/robot-path-report/clearance.svg) · [矢量 PDF](examples/robot-path-report/clearance.pdf) · [绘图源码](examples/robot-path-report/clearance.py) · [独立核验](tests/test_clearance_figure.py)

<a id="previews"></a>
<a id="demo"></a>

## 三种版式，按交付要求选

<div align="center">

| Word | LaTeX | Typst |
|:---:|:---:|:---:|
| [<img src="docs/previews/docx-cover.png" width="180" alt="Word 多人封面">](docs/previews/docx-cover.png) | [<img src="docs/previews/latex-cover.png" width="180" alt="LaTeX 多人封面">](docs/previews/latex-cover.png) | [<img src="docs/previews/typst-cover.png" width="180" alt="Typst 多人封面">](docs/previews/typst-cover.png) |
| [三线表](docs/previews/docx-table.png) | [三线表](docs/previews/latex-table.png) | [三线表](docs/previews/typst-table.png) |

</div>

- **[Word / WPS](references/template-fidelity.md)**　适合学校指定 DOCX 和多人协作。先复制模板，识别封面表格、页眉页脚和可替换范围。复杂修订及最终分页在目标软件中检查。
- **[LaTeX](skill-assets/latex/main.tex)**　适合公式、编号、交叉引用和较长的课程论文。默认 XeLaTeX、latexmk、BibTeX。
- **[Typst](skill-assets/typst/main.typ)**　适合快速预览和迭代。需支持 JSON 依赖清单的 Typst CLI 及中英文字体。

三种内置版式都支持长题目、多人署名、独立目录、正文从第 1 页开始、黑色三线表和[可编辑代码块](references/code-blocks.md)。明确的学校要求优先。LaTeX 和 Typst 会用编译器记录筛选源码，在新目录复建后交付 PDF。

<p align="center"><a href="examples/robot-path-report/latex/projection.py"><img src="docs/previews/latex-code.png" width="600" alt="报告第 4 页的可编辑 Python 代码，含题名、语言、行号和中文注释"></a></p>

### 同一段综述，三种实际排版

[多智能体协作研究综述](examples/multiagent-report/README.md)在三种格式下使用相同的正文和 14 条参考文献。点击预览打开相应文件，比较段落、行距和引文。历史 Word 样例的目录仍需更新。

| Word | LaTeX | Typst |
|:---:|:---:|:---:|
| [<img src="examples/multiagent-report/previews/docx-body.png" width="210" alt="综述的 Word 正文">](examples/multiagent-report/report.docx) | [<img src="examples/multiagent-report/previews/latex-body.png" width="210" alt="综述的 LaTeX 正文">](examples/multiagent-report/report-latex.pdf) | [<img src="examples/multiagent-report/previews/typst-body.png" width="210" alt="综述的 Typst 正文">](examples/multiagent-report/report-typst.pdf) |

[核对 14 条引文](examples/multiagent-report/references-ledger.json) · [编辑协作结构图](examples/multiagent-report/figures/collaboration.pptx) · [LaTeX 源码](examples/multiagent-report/latex/main.tex) · [Typst 源码](examples/multiagent-report/typst/main.typ)

<details>
<summary>更多成稿、引文和版式细节</summary>

- [预约时间轴](docs/previews/intervals.png) · [PPTX](examples/sample-report/assets/intervals.pptx) · [矢量 PDF](examples/sample-report/assets/intervals.pdf) · [报告草稿](examples/sample-report/report-draft.md)
- [深度学习报告 PDF](docs/deep-learning-architecture-report-demo.pdf) · [DOCX](docs/deep-learning-architecture-report-demo.docx) · [注意力示意图](docs/ai-prompting-one-pass-attention-demo.png) · [训练流程图](docs/ai-prompting-training-flow-demo.png) · [TikZ 源码](docs/tikz-chinese-training-flow-demo.tex)
- 内置封面课程名 26 pt、报告类型 18 pt、题目 16 pt。三线表顶线和底线 1.5 pt、表头分隔线 0.75 pt，参考[广西医科大学论文规范](https://yjs.gxmu.edu.cn/tzxw/tzgg/P020220527598139251134.pdf#page=12)。支持黑色全框表。
- 默认按 GB/T 7714-2015 处理数字顺序引文，核对外部来源和正文论断。项目源码、测试日志和截图只作核验依据。没有外部引文且无强制要求时省略文献章。[文献规则](references/source-quality.md)

</details>

<a id="verification"></a>

## 自己跑一次验证

使用 Python 3.10+。安装依赖后，下面两条检查命令直接读取仓库成稿，无需联网、生图或调用模型。

```sh
python -m pip install "python-docx>=1.2" Pillow pypdfium2 PyMuPDF
python scripts/qa_report.py examples/sample-report/checks.json docs/sample-report.docx
python scripts/qa_report.py examples/robot-path-report/checks.json examples/robot-path-report/report.pdf
```

第一份样例应定位 5 个评分项、7 行表格和 1 条正文数值，第二份应定位 2 个评分项、8 行表格和 1 条正文数值。两次输出的 `failures` 都应为空。可将第一条检查的输入换成 `examples/feedback/draft.docx`，观察缺失的反例分析。

<details>
<summary>构建三种样例、更新目录与运行测试</summary>

从仓库根目录执行。使用新输出路径，独立命令不需要填写问卷。正式使用时由智能体维护[工作记录](references/intake-and-run-record.md)，样例内容和身份信息需替换。

```sh
python scripts/route_report_output.py --format docx --draft examples/sample-report/report-draft.md --root examples/sample-report --course "软件开发实践" --title "会议室预约系统的时段冲突判定" --output output/report.docx
python scripts/preview_docx.py output/report.docx output/checked
python scripts/route_report_output.py --format latex --source skill-assets/latex/main.tex --output output/latex.pdf
python scripts/route_report_output.py --format typst --source skill-assets/typst/main.typ --output output/typst.pdf
python -m unittest discover -s tests -v
```

预览命令只适用于内置封面和自动目录的新建 DOCX，需要 LibreOffice 和中文字体。它在副本中回填目录，复核 PDF 大纲和页脚。LibreOffice 无法证明 Word/WPS 分页一致。没有相应编译器时请留意测试跳过项。

</details>

[本轮实测](docs/verification-2026-12-29.md) · [模板与插图实测](docs/verification-2026-12-18.md) · [构建命令](references/output-formats.md) · [Windows Word 更新域](references/windows-word-fields.md) · [验收清单](references/report-qa-checklist.md) · [平台支持](docs/platform-support.md)

## Star History

<p align="center">
  <a href="https://github.com/xyzxyq/docx-course-report-writer/actions/workflows/star-history.yml"><img src="https://github.com/xyzxyq/docx-course-report-writer/actions/workflows/star-history.yml/badge.svg" alt="定时任务状态"></a>
  <a href="https://github.com/xyzxyq/docx-course-report-writer/stargazers"><img src="https://img.shields.io/github/stars/xyzxyq/docx-course-report-writer?style=flat" alt="GitHub Stars"></a>
</p>

<p align="center">
  <a href="https://www.star-history.com/#xyzxyq/docx-course-report-writer&amp;Date"><img src="docs/star-history.svg" width="480" alt="Star History"></a>
</p>

[工作流](.github/workflows/star-history.yml)计划每天北京时间 08:17 运行，也支持手动触发。图来自 Star History，可能存在调度和缓存延迟。[GitHub 数据快照](docs/star-history.json)按当前保留星标的用户的加星日期汇总，取消星标会改变过去的数据，快照时间只在数据变化时刷新。图表校验失败或记录数不符时不提交。若本地仍显示旧图，先对照上方 Actions 状态与本地分支版本。
