<p align="center"><img src="assets/logo.png" width="104" alt="Course Report Writer"></p>

<h1 align="center">Course Report Writer</h1>

<p align="center">A Codex skill for Chinese coursework, lab reports, project reports and literature reviews.</p>
<p align="center"><a href="README.md">简体中文</a> · <a href="#quick-start">Quick start</a> · <a href="#previews">Previews</a> · <a href="#verification">Verification</a> · <a href="#star-history">Star History</a></p>

## Quick start

**Recommended configuration — GPT-6.3 Astra high.** Choose GPT-6.3 Astra in Codex and set reasoning effort to `high`. This is the project's preferred setup for drafting full reports, planning illustrations and checking the final layout. The skill respects your model selection.

Install a fresh copy in the Codex skills directory. If you already have a copy, preserve local edits before updating.

```sh
git clone https://github.com/xyzxyq/docx-course-report-writer.git ~/.codex/skills/docx-course-report-writer
```

Attach the assignment, source material and any instructions, then ask Codex to write the report.

> Use $docx-course-report-writer to write a 3,500-character Chinese report on multisensor fusion from the assignment and lab records. Deliver a PDF.

The skill asks for missing choices before creating or editing a report. It reuses confirmed answers for the same report. Read-only analysis and maintenance skip intake.

| Decision | Options |
|---|---|
| Reference material | An institutional template, rubric, previous report or built-in layout. Identify binding requirements. |
| Editable format | DOCX, LaTeX or Typst. A PDF request still needs an editable source format. |
| Writing style | Formal academic analysis, lab narrative, personal reflection, match a sample or custom instructions. |
| Cover and emblem | Keep the supplied cover, upload the emblem, supply the school’s full name for official lookup or omit the logo. |
| Built-in AI illustrations | Opt in or out. If enabled, confirm a fixed count or explicitly delegate the quantity, and choose whether vector figures are needed. |

For an official logo, the agent verifies the institution and source, saves the local asset and records the source URL. Ambiguous identities and missing assets require clarification. Logos, screenshots and charts from data do not count as AI illustrations. See [intake and logo requirements](references/intake-and-run-record.md).

The [robotics example](examples/robot-path-report/README.md) shows how the agent selects a drawing method for each question. Page 3 of the [report](examples/robot-path-report/report.pdf) uses a generated cutaway rebuilt as [13 editable PowerPoint groups](examples/robot-path-report/robot.pptx). Page 5 uses TikZ directly for exact geometry. With explicit delegation the agent can choose zero AI illustrations. Fixed counts are respected or renegotiated if no suitable subject exists.

All three built-in formats support [numbered code listings](references/code-blocks.md) with editable text, a language label, a light gray background and a separate gutter. See the [rendered listing](docs/previews/latex-code.png) on page 4.

The agent draws useful diagrams and data plots proactively, places them near the first discussion and explains them. Disabling image generation still allows reproducible drawings. Text-only requests take priority. See the [time interval example](docs/sample-report.pdf). See [worked academic prompts in Chinese](references/academic-figure-examples.md). For AI-generated figures requested as vectors, generate first and [rebuild each figure](references/ppt-figure-reconstruction.md) as editable PPTX plus vector PDF by default. Compare the original, reconstruction and final insertion. Direct raster insertion skips reconstruction.

[![Room booking intervals](docs/previews/intervals.png)](examples/sample-report/assets/intervals.pdf)

[Editable PPTX](examples/sample-report/assets/intervals.pptx) · [Figure PDF](examples/sample-report/assets/intervals.pdf) · [Sample DOCX](docs/sample-report.docx). This example reconstructs a diagram based on the test program’s inputs and outputs.

**Keep project files out of the bibliography.** Source code, configuration, logs, screenshots and README files support implementation checks. Keep paths in working notes. List only verified external works cited in the text. Omit the entire section if none are used or required. See [examples](references/source-quality.md#project-evidence).

## Previews

These renders use a long Chinese title and three fictitious students. Click an image to enlarge it.

| LaTeX | Typst | DOCX |
|:---:|:---:|:---:|
| [![LaTeX cover](docs/previews/latex-cover.png)](docs/previews/latex-cover.png) | [![Typst cover](docs/previews/typst-cover.png)](docs/previews/typst-cover.png) | [![DOCX cover](docs/previews/docx-cover.png)](docs/previews/docx-cover.png) |
| [![LaTeX table](docs/previews/latex-table.png)](docs/previews/latex-table.png) | [![Typst table](docs/previews/typst-table.png)](docs/previews/typst-table.png) | [![DOCX table](docs/previews/docx-table.png)](docs/previews/docx-table.png) |

The course name uses 26 pt, the report type 18 pt and the title 16 pt. Subtitles beginning with a Chinese double dash start on a new line. The cover and contents have no visible body page numbers. Body numbering starts at 1.

Black three-line tables have 1.5 pt outer rules and a 0.75 pt header rule, following the [Guangxi Medical University thesis guidelines](https://yjs.gxmu.edu.cn/tzxw/tzgg/P020220527598139251134.pdf#page=12). Put captions above tables and below figures. Black full grids are available when required. Mandatory institutional specifications take priority.

| Format | Best fit | Requirements and delivery |
|---|---|---|
| [DOCX](references/chinese-docx-style.md) | Collaboration and school Word templates | Python and python-docx. Verify the editable document in the target office application. |
| [LaTeX](skill-assets/latex/main.tex) | Equations, citations and long documents | XeLaTeX, latexmk, BibTeX and CJK packages. Deliver the source project and PDF. |
| [Typst](skill-assets/typst/main.typ) | Quick previews and concise markup | Typst CLI and matching fonts. Deliver the source project and PDF. |

The agent copies supplied templates before editing. Adapting a Word template to another format may require layout changes. See [template fidelity](references/template-fidelity.md) and [native templates](references/native-templates.md).

## Writing and review

1. Match requirements to evidence. Separate observations from interpretations. Verify claims and citations against original sources. The default citation format is GB/T 7714-2015.
2. Use only the tools the task needs. [Collaboration](references/multi-agent-workflow.md) is configurable. AI illustrations can explain concepts but cannot replace experimental evidence.
3. Build and inspect the actual output. Check pagination, contents, captions, references and source completeness. Fix confirmed problems, recheck affected pages and disclose outstanding checks.

## Verification

Use Python 3.10+ and the tools for the selected format. From the repository root, run the following to exercise the available tests.

```sh
python -m pip install python-docx Pillow pypdfium2 PyMuPDF
python -m unittest discover -s tests -v
```

During skill use, the agent records explicit choices, checks them using [report_intake.py](scripts/report_intake.py) and passes the same record to the router. Standalone CLI smoke tests remain noninteractive. Replace all example metadata and content before submission.

```sh
python scripts/route_report_output.py --format latex --source skill-assets/latex/main.tex --output output/latex.pdf
python scripts/route_report_output.py --format typst --source skill-assets/typst/main.typ --output output/typst.pdf
python scripts/route_report_output.py --format docx --draft examples/sample-report/report-draft.md --root examples/sample-report --course "Software Engineering" --title "Room booking conflicts" --output output/report.docx
python scripts/preview_docx.py output/report.docx output/checked
```

The preview helper needs LibreOffice and Chinese fonts. It works on fresh DOCX builds with the built-in cover and automatic contents. It fills a copy’s TOC cache from the PDF outline, checks visible body footers and exports again to verify page numbers. Word and WPS still need their own rendering checks.

[Validation notes](docs/verification-2026-12-18.md) · [Build commands](references/output-formats.md) · [Windows Word fields](references/windows-word-fields.md) · [QA checklist](references/report-qa-checklist.md) · [Platform support](docs/platform-support.md)

<details>
<summary>Earlier reports and illustration samples</summary>

- [Multi-agent literature review](examples/multiagent-report/README.md) with three formats, ledger and figures. Its historical DOCX preview has an unrefreshed TOC.
- [Deep learning report PDF](docs/deep-learning-architecture-report-demo.pdf) and [DOCX](docs/deep-learning-architecture-report-demo.docx)
- [Attention diagram](docs/ai-prompting-one-pass-attention-demo.png), [training diagram](docs/ai-prompting-training-flow-demo.png) and [TikZ source](docs/tikz-chinese-training-flow-demo.tex)

The previews above reflect the current templates.

</details>

## Star History

[![Workflow status](https://github.com/xyzxyq/docx-course-report-writer/actions/workflows/star-history.yml/badge.svg)](https://github.com/xyzxyq/docx-course-report-writer/actions/workflows/star-history.yml)
[![GitHub Stars](https://img.shields.io/github/stars/xyzxyq/docx-course-report-writer?style=flat)](https://github.com/xyzxyq/docx-course-report-writer/stargazers)

[![Star History](docs/star-history.svg)](https://www.star-history.com/#xyzxyq/docx-course-report-writer&Date)

The [workflow](.github/workflows/star-history.yml) is scheduled daily at 00:17 UTC and supports manual runs. The official chart can lag due to scheduling or upstream caching. The [GitHub snapshot](docs/star-history.json) groups current stargazers by star date, so removed stars affect past totals. The snapshot timestamp changes only when the data changes. Invalid charts and incomplete snapshots prevent a commit. For a stale local chart, compare the Actions status and branch revision.
