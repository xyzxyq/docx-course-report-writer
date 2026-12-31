<p align="center"><img src="assets/logo.png" width="68" alt="DueDone logo"></p>
<h1 align="center">DueDone</h1>
<p align="center"><em>Due today? Already done. 😎</em></p>
<p align="center"><strong>Turn assignments, lab records and instructor feedback into editable reports in Chinese.</strong></p>
<p align="center"><a href="README.md">中文</a> · <a href="#quick-start">Start</a> · <a href="#review">Review</a> · <a href="#feedback">Edit</a> · <a href="#figures">Figures</a> · <a href="#demo">Layout</a> · <a href="#verification">QA</a></p>

[![Pages from two reports showing a timeline, an illustrated robot, equations, code and a results table](docs/previews/report-gallery.png)](examples/robot-path-report/report.pdf)

<p align="center">Room booking　<a href="docs/sample-report.docx">DOCX</a> · <a href="docs/sample-report.pdf">4-page PDF</a><br>Robot routing　<a href="examples/robot-path-report/robot.pptx">PPTX</a> · <a href="examples/robot-path-report/report.pdf">5-page PDF</a></p>

This Codex skill began with a semester's worth of course reports. Use it for lab reports, term papers, project write-ups and literature reviews. Start with a university template, a set of test results or an annotated Word document.

<p align="center">
  <img src="assets/coursework-overload.jpg" width="44%" alt="How did I end up with this much homework?">
  <img src="assets/coursework-done.jpg" width="39%" alt="I finished my homework!">
</p>

- **Draft from evidence.** Map the rubric to sections, explain results with actual data and flag claims that need more evidence.
- **Revise a specific passage.** Target a section or a comment and keep the original. For a review, ask for issues and page references only.
- **Keep both files.** Choose LaTeX, DOCX or Typst. You get the editable original and the exact PDF you approved.

<a id="quick-start"></a>

## Get started

**Ask your agent to install and verify DueDone.**

> Install https://github.com/xyzxyq/DueDone in my skills directory. Follow INSTALL.md, prepare the isolated environment, install missing dependencies and test the DOCX, Typst and LaTeX samples through PDF rendering. Report the status of each format.

Name one format to limit downloads. A full TeX installation may download several hundred MB. For a manual installation, follow [the installation guide](INSTALL.md) after extracting or cloning and restart Codex to load the skill.

Download `DueDone-v*.zip` from the [latest release](https://github.com/xyzxyq/DueDone/releases/latest) and place the extracted `duedone` folder in `~/.codex/skills/`. For easy updates, you can also install with Git.

```sh
git clone https://github.com/xyzxyq/DueDone.git ~/.codex/skills/duedone
```

**The agent checks GitHub on the first use in each conversation.** Git clones follow the official main branch. ZIP installs follow stable releases. If you're offline or have local edits, the agent keeps the installed copy. For older copies without the updater, back up your edits and upgrade manually once. See [updates and recovery](INSTALL.md#updates).

Attach your materials in Codex and mention `$duedone`. Try either prompt.

> Use $duedone to write a formal Chinese lab report of about 3,500 Chinese characters. Follow the assignment, lab log and rubric, keep the university Word cover and focus on failed tests. Plot the recorded results without AI image generation.

> Use $duedone to address the instructor's comment in section 2.2 only. Keep the other sections and the original comment. Return a revised Word document, a PDF and a summary of the change.

DueDone prefills your choices for a new report and keeps unaffected settings when revising an existing one. **Want to try it without your own material?** Download the [annotated exercise](examples/feedback/draft.docx) and use the second prompt.

<details>
<summary>Templates, voice, university emblems and optional AI illustrations</summary>

- Attach the institution's template and identify binding rules, or choose a built-in layout. For a new PDF, also choose the editable source format.
- Choose formal academic prose, a lab narrative, a first-person reflection or the voice of a sample. Supply evidence for personal experiences and results.
- Keep the cover, provide the emblem, give the institution's full name for an official lookup or omit the emblem. See [emblems and privacy](references/intake-and-run-record.md).
- AI illustrations require opt-in, a count or explicit delegation of the count, and a decision on vector output. Ask for a preview to approve before reconstruction. Without AI images the skill can still draw plots, timelines and diagrams directly. A text-only request takes precedence.
- The project's preferred setup is GPT-6.3 Astra with `high` reasoning effort. Your selected model remains in use. [Collaboration](references/multi-agent-workflow.md) is optional.

</details>

<a id="review"></a>

## From the first brief to the final PDF in one tab

Click or press a key to skip the opening animation. Refreshing the session in the same browser skips it automatically. With reduced motion enabled, views switch immediately and the final confirmation stays legible.

**Set up the report.** Drop in the assignment, a template or reference files, or point to files in the project. Choose the source format, writing style and illustration method. You can leave your name and student ID blank. Upload the university emblem or ask the agent to look it up on the university website.

**Describe the layout in words.** Common Chinese instructions such as “正文小四宋体，一级标题三号黑体，1.5 倍行距” produce a sample with heading and body styles. Switch to the cover to check the course and author fields. The agent checks any remaining requirements against the original brief.

[![Report settings with a live sample of three heading levels and body typography](docs/previews/review-setup.png)](docs/previews/review-setup.png)

**Read as the agent writes.** Before the first PDF, each saved draft updates the text, figures, tables and code. Use **提交意见** to flag a change of direction. The agent reads the feedback at the next progress check and must address it before publishing.

A colored glow surrounds the preview while the agent works. The keyboard animation shows activity. When the plan has a known length, the counter shows the current step, such as `Step 3/9`. The glow fades when it’s your turn to review the draft or approve a figure. Drag either divider to resize a pane or double-click to reset. On small screens, use **看样张** to preview the template and **提意见** to give feedback.

[![Draft chapters, booking timeline and feedback in the same workspace](docs/previews/review-drafting.png)](docs/previews/review-drafting.png)

**The first draft opens as a PDF in the same tab.** In the table of contents, click a heading, dotted line or page number to jump to that section. Here the reader jumps to section 2.2, selects the conclusion and boxes the sixth table row to show which evidence to use.

[![DueDone showing page thumbnails, a highlighted conclusion, a boxed table row and two comments](docs/previews/review-comments.png)](docs/previews/review-comments.png)

1. **Mark the spot.** Select text, circle a figure or comment on a page or the whole report. To request a new page, hover between two pages, above the first or below the last.
2. **Confirm your changes.** Click Submit changes, then the red confirmation button. Click elsewhere or press Esc to cancel. After each successful export, the preview updates in place. Keep reading or jump to the changed passage.
3. **Review as many rounds as you need.** Annotation tools return when the new PDF loads. Compare versions, look back at earlier drafts or send another round of comments.
4. **Approve the final version.** Click **定稿** in the top right, check the version, tick the box and click **确认定稿**. Once the preview ends, the agent sends the approved PDF and its editable DOCX or LaTeX / Typst source ZIP in the chat. The ZIP includes the local figures, styles and bibliography used by the compiler. [See the confirmation dialog](docs/previews/review-finish.png).

| Request new pages and confirm | See edits in place |
|:---:|:---:|
| [![Three page insertion requests and the red confirmation button](docs/previews/review-confirm.png)](docs/previews/review-confirm.png) | [![A glow surrounds the live preview, with the revised conclusion on page 4 and submitted notes alongside](docs/previews/review-working.png)](docs/previews/review-working.png) |

| Compare two revisions | Preview an illustration in context |
|:---:|:---:|
| [![The original claim and a revision explaining the sixth test case](docs/previews/review-diff.png)](docs/previews/review-diff.png) | [![An illustration below the chosen paragraph with controls to revise, accept or skip it](docs/previews/review-art.png)](docs/previews/review-art.png) |

**Need an illustration?** Click a paragraph with the image tool and add a description and caption. The default is an AI-generated raster image. You can also request an editable vector reconstruction or choose **LaTeX TikZ or Mermaid** for a diagram with source code. Return to the draft to check the context, then accept the image, request changes or skip it to continue the review.

<details>
<summary>Local setup, direct delivery and recovery</summary>

The viewer listens only on the local machine. The current agent handles revisions and image generation, waiting until you submit or finish. Closing the tab manually leaves the review open. After approval, DueDone verifies both files and tries to close the preview tab. If the browser keeps it open, return to the chat when you see **已定稿**. If your host interrupts the conversation, resume the saved session. To skip the viewer, ask for direct delivery of both files.

Install the [Python dependencies](#verification) and configure a DOCX exporter, then run the example from the repository root. The standalone command returns the submitted comments. Use `$duedone` in an agent conversation for automatic revisions.

```sh
python scripts/live_review.py start --source examples/feedback/draft.docx --session output/review --output output/final --wait --watch
```

[Review workflow, architecture and recovery commands](references/live-review.md)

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

For [Windows PowerShell](docs/platform-support.md#windows-powershell), run `.\scripts\windows_env.ps1 -Install -Format all` once from the skill root, then `.\scripts\windows_env.ps1` in new terminals. Test the full sample export with `python scripts/check_environment.py --format docx --verify --json`.

```sh
python -m pip check
python scripts/qa_report.py examples/sample-report/checks.json docs/sample-report.docx
python scripts/qa_report.py examples/robot-path-report/checks.json examples/robot-path-report/report.pdf
```

Expect five rubric items, seven table rows and one numeric statement in the first report. Expect two items, eight rows and one statement in the second. Both `failures` arrays should be empty. Replace `docs/sample-report.docx` with `examples/feedback/draft.docx` to see the missing counterexample flagged.

<details>
<summary>Build all three examples, refresh the contents and run the tests</summary>

Run from the repository root with fresh output paths. Standalone demos skip the questionnaire. During a writing task, the agent maintains a [choice record](references/intake-and-run-record.md). Replace sample content and identity fields before submission.

```sh
python scripts/route_report_output.py --format docx --draft examples/sample-report/report-draft.md --root examples/sample-report --course "软件开发实践" --title "会议室预约系统的时段冲突判定" --output output/report.docx
python scripts/live_review.py export --source output/report.docx --output output/word
python scripts/live_review.py export --source skill-assets/latex/main.tex --output output/latex
python scripts/live_review.py export --source skill-assets/typst/main.typ --output output/typst
python -m unittest discover -s tests -v
```

Each `export` command creates a directory containing the editable source and its PDF. DOCX export requires Chinese fonts and LibreOffice or an automated Windows Word or WPS Writer installation. For reports using the built-in cover and automatic contents page, DueDone checks headings, page references and footers in a working copy on each revision. Verify complex fields and pagination in the target Word or WPS application. Check for skipped compiler tests if tools are missing.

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
