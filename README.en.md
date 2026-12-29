<p align="center"><img src="assets/logo.png" width="68" alt="DueDone logo"></p>
<h1 align="center">DueDone</h1>
<p align="center"><em>Due today? Already done. 😎</em></p>
<p align="center"><strong>Turn assignments, lab records and instructor feedback into editable reports in Chinese.</strong></p>
<p align="center"><a href="README.md">中文</a> · <a href="#quick-start">Start</a> · <a href="#feedback">Edit</a> · <a href="#figures">Figures</a> · <a href="#demo">Layout</a> · <a href="#verification">QA</a></p>

[![Pages from two reports showing a timeline, an illustrated robot, equations, code and a results table](docs/previews/report-gallery.png)](examples/robot-path-report/report.pdf)

<p align="center">Room booking　<a href="docs/sample-report.docx">DOCX</a> · <a href="docs/sample-report.pdf">4-page PDF</a><br>Robot routing　<a href="examples/robot-path-report/robot.pptx">PPTX</a> · <a href="examples/robot-path-report/report.pdf">5-page PDF</a></p>

This Codex skill began with a semester's worth of course reports. Use it for lab reports, term papers, project write-ups and literature reviews. Start with a university template, a set of test results or an annotated Word document.

<p align="center">
  <img src="assets/coursework-overload.jpg" width="44%" alt="How did I end up with this much homework?">
  <img src="assets/coursework-done.jpg" width="39%" alt="I finished my homework!">
</p>

- **Draft from evidence.** Map the rubric to sections, explain results with actual data and flag claims that need more evidence.
- **Revise a specific passage.** Target a section or a comment and keep the original. For a review, ask for issues and page references only.
- **Keep editing after delivery.** Choose Word or a LaTeX or Typst project with a PDF. Keep the sources for diagrams, code and references.

<a id="quick-start"></a>

## Get started

For a fresh installation, run this in a terminal.

```sh
git clone https://github.com/xyzxyq/DueDone.git ~/.codex/skills/duedone
```

**Upgrading?** Back up local edits first. If the `duedone` folder doesn’t exist, rename `~/.codex/skills/docx-course-report-writer` to `duedone`. Run `git pull --ff-only` inside it for a Git clone, or update a manual installation with the new files.

Attach your materials in Codex and mention `$duedone`. Try either prompt.

> Use $duedone to write a formal Chinese lab report of about 3,500 Chinese characters. Follow the assignment, lab log and rubric, keep the university Word cover and focus on failed tests. Plot the recorded results without AI image generation.

> Use $duedone to address the instructor's comment in section 2.2 only. Keep the other sections and the original comment. Return a revised Word document, a PDF and a summary of the change.

The skill asks for missing choices on a new report and reuses unaffected settings on revisions. **Want to try it without your own material?** Download the [annotated exercise](examples/feedback/draft.docx) and use the second prompt.

<details>
<summary>Templates, voice, university emblems and optional AI illustrations</summary>

- Attach the institution's template and identify binding rules, or choose a built-in layout. For a new PDF, also choose the editable source format.
- Choose formal academic prose, a lab narrative, a first-person reflection or the voice of a sample. Supply evidence for personal experiences and results.
- Keep the cover, provide the emblem, give the institution's full name for an official lookup or omit the emblem. See [emblems and privacy](references/intake-and-run-record.md).
- AI illustrations require opt-in, a count or explicit delegation of the count, and a decision on vector output. Ask for a preview to approve before reconstruction. Without AI images the skill can still draw plots, timelines and diagrams directly. A text-only request takes precedence.
- The project's preferred setup is GPT-6.3 Astra with `high` reasoning effort. Your selected model remains in use. [Collaboration](references/multi-agent-workflow.md) is optional.

</details>

<a id="feedback"></a>

## How much can one comment change?

In the sixth test of the [four-page booking report](docs/sample-report.pdf), a request from 09:30 to 11:30 completely covers an existing 10:00 to 11:00 booking. Here is the instructor's comment from the exercise, translated from Chinese.

> Use case six to explain why checking only the endpoints misses a conflict. Show the difference.

**Before**　The paragraph calls the method effective without explaining which rule the test challenges.

[![The original section 2.2 makes a general claim about effectiveness](docs/previews/feedback-draft.png)](examples/feedback/draft.docx)

**After**　Both endpoints fall outside the existing booking, yet the intervals overlap for 60 minutes. This single counterexample explains the need to calculate their intersection.

[![The revised paragraph explains case six and the 60-minute intersection](docs/previews/feedback-revised.png)](examples/feedback/revised.docx)

Only one body paragraph changed. The original file, annotation, tables and images survived. Both LibreOffice exports have four pages, with the first three identical at pixel level. [Annotated PDF](examples/feedback/revised.pdf) · [Inspect the edit](examples/feedback/edits.json) · [Reproduce the change](examples/feedback/README.md)

### Trace each rubric item to evidence

Before drafting, allocate space. After drafting, locate the text, data and explanation for each requirement. This **example** allocates 800 Chinese characters. The check locates evidence and leaves grading to the instructor.

| Goal | Chars | Question |
|---|---:|---|
| Rule | 120 | `1.1` May two bookings touch? |
| Logic | 160 | `1.2` Is zero overlap a valid result? |
| Tests | 200 | `2.1` What changes across seven requests? |
| Failure | 240 | `2.2` When does the endpoint rule fail? |
| Limits | 80 | `2.3` Were concurrent writes tested? |

[Sample rubric](examples/sample-report/checks.json) · [Run the seven cases](examples/sample-report/booking.py) · [Results CSV](examples/sample-report/results.csv) · [Writing by report type](references/report-archetypes.md)

<a id="figures"></a>

## One report, three ways to draw

The [five-page robotics report](examples/robot-path-report/report.pdf) shows how the robot is built, asks whether it can fit between shelves and weighs the cost of a detour. Each question calls for a different kind of figure.

### Show the structure and keep the parts editable

| Concept | Editable PPTX |
|:---:|:---:|
| [<img src="examples/robot-path-report/reference.png" width="320" alt="Original cutaway concept">](examples/robot-path-report/reference.png) | [<img src="docs/previews/robot.png" width="320" alt="Export of the editable robot and labels">](examples/robot-path-report/robot.pptx) |

Figure 1.1 uses 13 groups of shapes to preserve the wheel occlusion, body layers and four labels. Edit the text and colors in PowerPoint. The drawing illustrates structure and carries no dimensional claims.

[Original prompt](examples/robot-path-report/prompt.txt) · [Editable PPTX](examples/robot-path-report/robot.pptx) · [Vector PDF](examples/robot-path-report/latex/figures/robot.pdf) · [Reconstruction notes](examples/robot-path-report/README.md)

### Draw the routes from coordinates

<p align="center"><a href="examples/robot-path-report/latex/figures/routes.tex"><img src="docs/previews/routes.png" width="620" alt="Straight path and detour with the obstacle region expanded by the robot radius"></a></p>

Gray blocks represent shelves. Orange dashed outlines mark the area that the center of the robot must avoid once its radius is taken into account. Figure 3.1 comes directly from [TikZ coordinates](examples/robot-path-report/latex/figures/routes.tex).

### What difference does one centimeter make?

<p align="center"><a href="examples/robot-path-report/clearance.pdf"><img src="docs/previews/clearance.png" width="690" alt="Paired clearances at four radii, with the straight path reaching zero at a radius of 0.30 m"></a></p>

Increasing the radius from 0.29 m to 0.30 m reduces straight-path clearance from 1 cm to zero. Contact counts as a collision in this example. The detour leaves 0.733 m of clearance and adds about 3.003 m to the trip.

This supplementary plot uses Table 3.1. Recompute the eight points from the CSV, then check their positions against the axis ticks. These values come from geometry calculations. No physical robot was tested. The skill prefers PlotProof for experimental plots when available.

[Source CSV](examples/robot-path-report/latex/results.csv) · [Editable SVG](examples/robot-path-report/clearance.svg) · [Vector PDF](examples/robot-path-report/clearance.pdf) · [Plotting code](examples/robot-path-report/clearance.py) · [Independent check](tests/test_clearance_figure.py)

<a id="previews"></a>
<a id="demo"></a>

## Choose a layout

<div align="center">

| Word | LaTeX | Typst |
|:---:|:---:|:---:|
| [<img src="docs/previews/docx-cover.png" width="180" alt="Word team cover">](docs/previews/docx-cover.png) | [<img src="docs/previews/latex-cover.png" width="180" alt="LaTeX team cover">](docs/previews/latex-cover.png) | [<img src="docs/previews/typst-cover.png" width="180" alt="Typst team cover">](docs/previews/typst-cover.png) |
| [Table](docs/previews/docx-table.png) | [Table](docs/previews/latex-table.png) | [Table](docs/previews/typst-table.png) |

</div>

- **[Word / WPS](references/template-fidelity.md)** for institutional DOCX templates and collaboration. The skill inspects the cover, headers, footers and replaceable region on a copy. Check complex revisions and final pagination in the target application.
- **[LaTeX](skill-assets/latex/main.tex)** for equations, cross-references and longer papers. The default toolchain uses XeLaTeX, latexmk and BibTeX.
- **[Typst](skill-assets/typst/main.typ)** for rapid previews. Use a CLI with JSON dependency output and fonts for Chinese and English.

All three built-in layouts support long titles, multiple authors, a separate contents page, body numbering from page one, black three-rule tables and [editable code](references/code-blocks.md). Institutional instructions take priority. The native builds use compiler records to collect source files and rebuild the PDF in a clean directory.

<p align="center"><a href="examples/robot-path-report/latex/projection.py"><img src="docs/previews/latex-code.png" width="600" alt="Editable Python on page four, with caption, language, line numbers and Chinese comments"></a></p>

### Compare the same passage across formats

The [multi-agent literature review](examples/multiagent-report/README.md) uses the same text and 14 sources in each format. Open a preview to compare spacing, paragraphs and citations. The historical Word sample still needs its table of contents refreshed.

| Word | LaTeX | Typst |
|:---:|:---:|:---:|
| [<img src="examples/multiagent-report/previews/docx-body.png" width="210" alt="Review text in Word">](examples/multiagent-report/report.docx) | [<img src="examples/multiagent-report/previews/latex-body.png" width="210" alt="Review text in LaTeX">](examples/multiagent-report/report-latex.pdf) | [<img src="examples/multiagent-report/previews/typst-body.png" width="210" alt="Review text in Typst">](examples/multiagent-report/report-typst.pdf) |

[Inspect the 14 entries](examples/multiagent-report/references-ledger.json) · [Edit the diagram](examples/multiagent-report/figures/collaboration.pptx) · [LaTeX source](examples/multiagent-report/latex/main.tex) · [Typst source](examples/multiagent-report/typst/main.typ)

<details>
<summary>More reports, citations and typography</summary>

- [Booking timeline](docs/previews/intervals.png) · [PPTX](examples/sample-report/assets/intervals.pptx) · [Vector PDF](examples/sample-report/assets/intervals.pdf) · [Draft](examples/sample-report/report-draft.md)
- [Deep learning PDF](docs/deep-learning-architecture-report-demo.pdf) · [DOCX](docs/deep-learning-architecture-report-demo.docx) · [Attention diagram](docs/ai-prompting-one-pass-attention-demo.png) · [Training diagram](docs/ai-prompting-training-flow-demo.png) · [TikZ source](docs/tikz-chinese-training-flow-demo.tex)
- Built-in covers use 26 pt for the course, 18 pt for the report type and 16 pt for the title. Three-rule tables use 1.5 pt outer rules and a 0.75 pt heading rule, following [Guangxi Medical University's guidance](https://yjs.gxmu.edu.cn/tzxw/tzgg/P020220527598139251134.pdf#page=12). A black grid is also available.
- Default citations follow GB/T 7714-2015 numeric order. Verify external sources against the claims they support. Keep project code, logs and screenshots as evidence. Omit an unrequired bibliography when there are no external citations. See [source quality](references/source-quality.md).

</details>

<a id="verification"></a>

## Run the checks

Use Python 3.10+. After the dependencies are installed, both checks read local artifacts without network access, image generation or a model call.

```sh
python -m pip install "python-docx>=1.2" Pillow pypdfium2 PyMuPDF
python scripts/qa_report.py examples/sample-report/checks.json docs/sample-report.docx
python scripts/qa_report.py examples/robot-path-report/checks.json examples/robot-path-report/report.pdf
```

Expect five rubric items, seven table rows and one numeric statement in the first report. Expect two items, eight rows and one statement in the second. Both `failures` arrays should be empty. Replace `docs/sample-report.docx` with `examples/feedback/draft.docx` to see the missing counterexample flagged.

<details>
<summary>Build all three examples, refresh the contents and run the tests</summary>

Run from the repository root with fresh output paths. Standalone demos skip the questionnaire. During a writing task, the agent maintains a [choice record](references/intake-and-run-record.md). Replace sample content and identity fields before submission.

```sh
python scripts/route_report_output.py --format docx --draft examples/sample-report/report-draft.md --root examples/sample-report --course "软件开发实践" --title "会议室预约系统的时段冲突判定" --output output/report.docx
python scripts/preview_docx.py output/report.docx output/checked
python scripts/route_report_output.py --format latex --source skill-assets/latex/main.tex --output output/latex.pdf
python scripts/route_report_output.py --format typst --source skill-assets/typst/main.typ --output output/typst.pdf
python -m unittest discover -s tests -v
```

The DOCX preview requires LibreOffice and Chinese fonts. Use it only for a new report with a built-in cover and an automatic contents page. It fills a copy, checks the PDF outline and verifies footer numbering. Pagination can differ in Word or WPS. Check for skipped compiler tests if tools are missing.

</details>

[Latest verification](docs/verification-2026-12-29.md) · [Template and figure tests](docs/verification-2026-12-18.md) · [Build commands](references/output-formats.md) · [Refresh fields in Windows Word](references/windows-word-fields.md) · [Review checklist](references/report-qa-checklist.md) · [Platform support](docs/platform-support.md)

## Star History

<p align="center">
  <a href="https://github.com/xyzxyq/DueDone/actions/workflows/star-history.yml"><img src="https://github.com/xyzxyq/DueDone/actions/workflows/star-history.yml/badge.svg" alt="Workflow status"></a>
  <a href="https://github.com/xyzxyq/DueDone/stargazers"><img src="https://img.shields.io/github/stars/xyzxyq/DueDone?style=flat" alt="GitHub Stars"></a>
</p>

<p align="center">
  <a href="https://www.star-history.com/#xyzxyq/DueDone&amp;Date"><img src="docs/star-history.svg" width="480" alt="Star History"></a>
</p>

The [workflow](.github/workflows/star-history.yml) is scheduled daily at 00:17 UTC and supports manual runs. The official chart can lag due to scheduling or upstream caching. The [GitHub snapshot](docs/star-history.json) groups current stargazers by star date, so removed stars affect past totals. The snapshot timestamp changes only when the data changes. Invalid charts and incomplete snapshots prevent a commit. For a stale local chart, compare the Actions status and branch revision.
