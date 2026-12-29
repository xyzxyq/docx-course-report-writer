# 课程报告技能四阶段实测 · 2026-12-29

[返回首页](../README.md) · [English overview](../README.en.md) · [试改一条批注](../examples/feedback/README.md) · [平台范围](platform-support.md)

在 macOS 27.4 arm64 本机执行。使用 Python 3.12.16、python-docx 1.2.0、Pillow 13.0.0、pypdfium2 5.13.0、PyMuPDF 1.25.2、LibreOfficeDev 26.8.0.0.alpha0、XeLaTeX（TeX Live 2026）、latexmk 4.88 和 Typst 0.15.1。测试使用示例身份和给定算例，不涉及真实学生评分。

| 阶段 | 在真实文件上做了什么 | 结果和复查入口 |
|---|---|---|
| 一　保护原件和交付文件 | 构造带表格、图片和自定义页脚的 Word 模板，编译含无关文件的两种原生项目，检查缺失、错配的引文 | 封面保留。无明确替换范围的带标题现稿拒绝重建。原生项目只打包用到的源文件。[用例](../tests/test_delivery_safety.py) |
| 二　按评分要求组织分析 | 生成 800 字演示规划，分别读取预约算例 DOCX、PDF 和有缺陷的稿件 | 分配 120、160、200、240、80 字。成稿定位 5/5，弱稿定位 4/5。将解释移到错误小节同样失败。[规划记录](../examples/sample-report/checks.json) |
| 三　核对表、正文和图 | 运行预约与几何计算程序，对照两份 CSV 和成稿，按刻度反查图元 | 预约 7 行、路径 8 行，各 1 处正文数值。核对 SVG 和 PDF 的 8 个数据点。[反查程序](../tests/test_clearance_figure.py) |
| 四　局部修订和图文联动 | 读取真实 Word 批注，按标题和原文改第 2.2 节，另做第 2.3 节独立试写 | 两次各改 1 段。每份 DOCX 的 23 个部件中仅 `word/document.xml` 内容改变。批注保留。[前后对比](../examples/feedback/README.md) |

## 一　模板、来源与打包

- 最初的 6 项问题复现测试在旧实现上均未通过。修复后用带封面表格的模板检查有无目录两条路径。另将封面表格删除，检查程序报告位置变化。自定义文字页脚被保留。强制要求正文从 1 开始时，缺少实际 `PAGE` 域不能靠分节的重编号属性通过。
- 在真实的 LaTeX 和 Typst 小项目旁放入无关文档、旧 PDF、笔记、配置和隐藏文件，最终目录各只包含主文件和用到的子文件。用两个内置模板再试，各打包主文件、代码样式和 `references.bib`，在新目录内生成第二份 PDF。用绝对路径回读原项目的 LaTeX 反例必须拒绝，已有输出文件保持原样。系统字体、工具链和第三方包仍是环境依赖。只编译可信项目，交付前还要查外部路径、授权和隐私。
- [综述](../examples/multiagent-report/README.md)的 Word、LaTeX PDF 和 Typst PDF 均提取到 1 至 14 号引文与文末条目。检查了[记录](../examples/multiagent-report/references-ledger.json)的编号、作者、题名和核验来源字段。本次没有重新检索这 14 篇文献。旧版 Word 样例目录仍待刷新。
- 测试了无对应条目、未引用条目、倒序和超长范围、项目文件混入参考文献、表题和跨文字片段的引文。机器人算例中的坐标区间和代码下标没有触发误报。特殊数学记号和非数字引文仍需人工确认。

## 二　写作与审阅

[预约报告](sample-report.pdf)的第六组用两个端点都在已有预约之外、仍重叠 60 分钟的输入，解释端点规则为什么失效。七组用例都只有单笔请求，无法证明并发写入安全。例子用来检查分析是否回应问题，权重只供演示。没有权重时程序不分配字数。标题、目录、错误小节不能单独证明论证成立。

```sh
python scripts/qa_report.py examples/sample-report/checks.json
python scripts/qa_report.py examples/sample-report/checks.json docs/sample-report.docx
python scripts/qa_report.py examples/sample-report/checks.json docs/sample-report.pdf
```

`located` 表示在指定小节找到登记的证据短语。还要读 `review` 和 `failures`，对照材料逐项判断。它既不预测分数，也不能自动判断事实可靠性或文字质量。

## 三　数据与插图

![按表 3.1 绘制的两条路径净间隙对照](previews/clearance.png)

- 在临时副本运行[几何程序](../examples/robot-path-report/latex/experiment.py)，CSV 和表格源码均与仓库版本逐字节一致。重新编译的 [5 页 PDF](../examples/robot-path-report/report.pdf) 与仓库成稿逐页文字一致，144 dpi 渲染逐页像素一致。没有进行实车实验。
- [补充图](../examples/robot-path-report/clearance.pdf)单独展示表 3.1 的结果，没有改动原报告。检查刻度、圆点和方块的横坐标、组别、标签及负号。PDF 未检出位图，检查嵌入字形，另插入 Word 并导出 PDF 检查实际宽度。把一个点平移 2 pt 后，反查按预期失败。
- 故意把 60 分钟改成 0 分钟或 60 秒、删除一行、重复唯一键、交换数字边界、替换 Word 嵌入图、改动图文中的“半小时”，均能触发对应错误。[数据测试](../tests/test_report_evidence.py) · [嵌入图测试](../tests/test_revision.py)
- 用 PyMuPDF 2.3 重建预约报告，两份嵌入图摘要与仓库记录一致。改用 1.25.2 时，程序按预期提示摘要变化。逐一对照发现 SVG 的两处空路径写法不同，PNG 颜色值有细微变化。两版导出的第 3 页均有 111 个绘图对象、无位图，200 dpi 渲染逐像素一致。保留原核验基准，[复核方法](../examples/sample-report/README.md#evidence-checks)适用于转换器或字体变更。
- PDF 需要可提取文字、标题书签和连续表格行。图内语义、漏登记的数字和表格额外行仍需人工复核。

## 四　批注、转换与排版

[带批注的练习稿](../examples/feedback/draft.docx)修改前后均为 4 页。按 144 dpi 比较，前 3 页像素相同。第 4 页修改处及其后排版有变化。[修订 PDF](../examples/feedback/revised.pdf)保留原批注，可在批注面板读取。原件未被覆盖，冲突、标题不唯一或批注指向错误时不交付部分结果。

另将带有不同批注的第 2.3 节交给独立执行者试写。其修改限定在该段，指出七组测试仅验证单笔请求，并提出同时预约时检查成功数、冲突提示和有效记录数，未把建议测试当成已经完成的实验。该独立试用仅覆盖一次批注任务。

验证了 Markdown 预约算例转内置 Word、更新目录并导出，PDF 正文和表格核验通过。另在 Typst 副本将封面题目从 16 pt 调至 18 pt，导出后测得字号相符，6 页文字均不变，第 2 至 6 页像素一致。此处测试的是有明确范围的转换和排版任务。复杂 Word 修订、公式、签名或特殊模板需用原生编辑器处理。

## 完整回归和页面复核

**两套环境分别通过 117 项测试，均无跳过。** 在上述 Python 3.12 环境测试工作目录，另用全新 Python 3.13.13 虚拟环境安装首页列出的依赖，在解压的源码包中复测。后者使用 PyMuPDF 2.3、pypdfium2 5.16.1 和 python-docx 1.2.0。另行运行模板保真脚本和技能结构校验，均通过。

从仓库根目录运行。依赖和三种构建命令见[首页](../README.md#verification)。

```sh
python -m unittest discover -s tests -v
python scripts/test_template_fidelity.py
python scripts/qa_report.py examples/robot-path-report/checks.json examples/robot-path-report/report.pdf
python scripts/qa_references.py examples/multiagent-report/report.docx
```

- 新构建的预约 Word 预览 4 页、内置 LaTeX 和 Typst 样例各 6 页。按 88 dpi 逐页查看封面、目录、正文、图表、代码、引文和页码。未发现空白页。密度检测将 LaTeX 第 2、6 页与 Typst 第 6 页标为接近空白。实际为目录或只有一条文献的独立参考文献页，保留原检测阈值和提示。
- 中英文 README 用本地 Chrome、Marked 和 `github-markdown-css` 5.8.1 模拟显示。320、390、768、1024、1440 像素各测浅色、深色，共 20 组。展开和折叠时均无页面横向溢出，4 张表可完整显示，每版 18 张本地图片均加载，包括恢复的两张作业表情包。代码块保留自身滚动。校验本地资源和导航，未发布至 GitHub，未把在线徽章计入测试。
- 本轮没有在 Windows、Linux、Microsoft Word 或 WPS 上复核。LibreOffice 导出不能证明其他客户端的最终分页。没有调用新的 AI 生图或重新训练模型。
