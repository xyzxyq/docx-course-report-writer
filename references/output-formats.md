# Output Formats And Current Tool Boundaries

Choose the user's output format through `intake-and-run-record.md`, then inspect its template and runtime. A choice is not proof that the host can finalize that format.

## Review and delivery

Choose **one** editable format. All three routes export PDF for review and deliver the editable original with that exact PDF. Use [the local review loop](live-review.md) for a full draft. When the user requests direct delivery, run `python scripts/live_review.py export --source <entry> --output <new-directory> --intake <record>`. Word yields a DOCX and PDF. LaTeX and Typst yield a source ZIP with local compiler inputs and a sibling PDF. The lower-level build commands below remain useful for preparing and checking drafts.

## Current capabilities

- DOCX: existing `build_report.py` generates from its Markdown subset and the supplied/default Word template. `qa_docx_report.py` checks the DOCX package. Field updates and page layout require a verified office-software route; Windows COM exists, macOS can export via available Word/WPS or LibreOffice; verify the chosen renderer's output.
- LaTeX: `route_report_output.py` compiles an existing `.tex` project with latexmk and an explicit engine (default XeLaTeX). Start new reports from `skill-assets/latex/`; it does not convert Markdown into LaTeX.
- Typst: the router compiles an existing `.typ` project. Start new reports from `skill-assets/typst/`; it does not convert Markdown or automatically adapt an arbitrary Word template.
- No Quarto/Pandoc migration is required: the existing DOCX builder and native compilers cover these three authoring routes. This is not a claim that a comparative benchmark was completed.

For native formats the main agent must author or edit the appropriate native source/template first. If a supplied template requires unsupported tooling, use its verified build instructions and record that route; never silently switch LaTeX engines. Keep `.tex`/`.typ`, bibliography, template dependencies and assets in the delivered project.

## Probe only the selected route

On Windows follow [runtime selection and recovery](windows-runtime.md). Add `--verify` to export and render a disposable sample. DOCX defaults to automatic provider selection. Use `--office word`, `--office wps` or `--office libreoffice` to require a specific provider. Check `office_warnings` and verify pagination after a provider change.

Use Python 3.10+ with `python-docx>=1.2` for Word documents and comments, Pillow for image operations, pypdfium2 for PDF checks and PyMuPDF for paired export, review pages and vector insertion. The [README](../README.md#verification) includes a setup command. Do not assume `python` and `python3` resolve to the same environment.

```sh
python scripts/check_environment.py --format docx --require docx --json
python scripts/check_environment.py --format latex --require latex --json
python scripts/check_environment.py --format typst --require typst --json
```

Inspect the selected route’s `review_dependencies` as well as its build status. A probe confirms imports/command responsiveness only. It does not verify fonts, bibliography packages, Word automation, Linux/WSL distribution readiness or end-to-end rendering. The LaTeX probe describes the default latexmk/XeLaTeX path; custom engines need their own check.

## Report choices and DOCX

Use the [intake record](intake-and-run-record.md) for skill work. Outside the skill, low-level CLI and test commands remain noninteractive. Set the record and output paths outside the source snapshot.

```sh
python scripts/report_intake.py work/answers.json
python scripts/route_report_output.py --intake work/answers.json --format docx --draft work/body.md --refs work/references.md --root work --course "课程名" --title "题目" --output output/report.docx
python scripts/qa_docx_report.py --docx output/report.docx --require-toc --require-cover --require-body-page-start-1
```

To cite external works, place `{{REFERENCES}}` on its own line and supply `--refs` with the verified bibliography. With no external citations, omit `--refs` and `{{REFERENCES}}`. Keep local file evidence out of the reference list. See [source rules](source-quality.md#project-evidence). For a supplied cover pass `--template`. An approved replaceable sample **suffix** also needs `--sample-start "第一章 示例"` during build and fidelity QA. For a local change to an existing document use [scoped revision](revision.md). Follow [template fidelity](template-fidelity.md). For the built-in cover, `--school-logo` takes a verified local PNG/JPEG. Use `--table-style grid` only for black full borders. For centered chapter-numbered captions put `表题：标题文字` immediately above the Markdown table. For [editable code](code-blocks.md), add `代码题：标题文字` above a fenced block and specify the language in the fence. Body-table counts exclude the built-in metadata and code layout tables. Logo images are excluded from body figure counts.

## Start a native report

Copy `skill-assets/latex/` or `skill-assets/typst/` into a new report project; edit `main.tex` / `main.typ` and `references.bib`. See `native-templates.md` for cover fields, fonts and template mapping. Preserve existing projects instead of overwriting them.

## Native project compilation

```sh
python scripts/route_report_output.py --intake work/answers.json --format latex --source reports/main.tex --project-root reports --output output/report.pdf
python scripts/route_report_output.py --intake work/answers.json --format typst --source reports/main.typ --project-root reports --output output/report.pdf
```

- `--format` is required; missing format is an error, never an implicit DOCX choice. The legacy DOCX-only builder retains its original interface.
- `--project-root` defaults to the source file's parent. Set it to include required sibling assets/templates; relative paths keep their project structure. Keep outputs outside the source subtree where possible.
- `--latex-engine xelatex|lualatex|pdflatex` is explicit, default `xelatex`; there is no silent fallback to a different engine. All LaTeX routes require latexmk.
- `--timeout` is a positive number of seconds, default 300.
- `--output` must have the correct extension: `.pdf` for native formats, `.docx` for DOCX. It is not silently renamed.
- Existing output files require `--force`. Builds happen in a fresh temporary workspace; failed builds preserve previous output. No pre-existing source-named output folder is deleted.
- The router collects actual inputs with Typst `--deps` (JSON input list) or TeX `.fls` plus latexmk's bibliography records. Use a trusted project with relative paths. Hidden files, the selected intake record, common private key files and prior output directories are excluded. Symlinks are rejected. The build fails if an input resolves back into the original project tree or to the intake record. Standard LaTeX builds disable rc files and shell escape. Special toolchains need their own verified route.
- The router copies only local compiler inputs into a new project, builds again there and publishes the second PDF and `<stem>-sources-*` directory. Both compilations must succeed with the same local inputs. The timeout applies per compilation. Check the dependency list manually for intentionally read private data, absolute paths and licensed assets. System fonts, external packages and tools are not bundled. Document versions and supply separately requested editable originals (e.g. PPTX) outside the compile tree. Keep the sibling log private because it can include local paths.
- Compilation must create a fresh PDF. Success means compiled, not reviewed. Font, reference, semantic and page checks still follow.

The existing DOCX CLI remains available with all its original template flags. The new router offers a common subset; do not assume it supports every legacy option. DOCX router output remains pending office field/layout verification until the office export is checked.

## Vector illustrations

When the user requests vector illustrations, [reconstruct after generation](ppt-figure-reconstruction.md). Preserve native editable PPTX plus exported PDF unless another vector format was requested. The DOCX builder accepts single-page PDF and self-contained static SVG figure paths with the optional PyMuPDF dependency; it embeds SVG plus a PNG compatibility preview. Keep those paths in the authoritative draft. Verify the actual report export because a client may use the preview. Do not claim object-level Word editing or vector preservation from the PDF extension alone.

## Authoritative source and experiment results

Record the authoritative source: native project, DOCX draft/template, or a selected publication tool's source. Fix that source and rebuild. Never patch a generated `.typ`/`.tex` and later overwrite it from unchanged Markdown.

Run long experiments independently and save data/logs. Rebuilding a report for layout changes reads saved results and must not relaunch training. Missing inputs are blockers, not grounds to invent results.

## Final checks

- DOCX: template fidelity, styles/fields, actual field update/export and page review; if unavailable, state pending finalization.
- LaTeX/Typst: compiler log, unresolved citations/labels, missing glyphs, source/assets, clean rebuild, and PDF pages.
- All: validated facts/references, no placeholders, readable diagrams, per-page review using `render_pdf_review_pages.py`, one final-build review under `multi-agent-workflow.md`, then apply SKILL.md's stopping criteria.

Word-specific rules apply only to DOCX. There is no mandatory TikZ figure count. Native formats use native template mechanisms and do not require Word or the integrated DOCX cover.

## LibreOffice preview with checked TOC page numbers

For a fresh or revised DOCX using the built-in cover, DueDone automatic TOC and body numbering, use `python scripts/preview_docx.py output/report.docx output/checked`. Requires python-docx, pypdfium2, installed Chinese fonts and an available DOCX exporter (`--soffice <path>` to select a LibreOffice executable). Use a new output directory. The tool removes matching incomplete font subsets from the bundled template in the working copy. It checks the exported cover for mixed Chinese fonts on the same heading line and checks the built-in TOC against PDF outline destinations and body footers. For custom templates, preserve their font definitions and inspect the exported pages. A confirmed setup record supplies DOCX cover metadata to the build route. Use `--template` and `--school-logo` only after verifying the actual files. It preserves the input, refreshes changed headings or page numbers in a copy and exports again to verify convergence. Review both outputs. On macOS the helper uses Homebrew fontconfig if available and no FONTCONFIG_FILE is set. Missing glyphs, mismatched TOC entries, missing headings or stale results must be resolved before delivery.

This narrow helper does not update arbitrary Office fields or custom templates. For those use the target application's field update and export. Do not claim Word/WPS fidelity from a LibreOffice preview.

## macOS DOCX finalization

Python generation and package QA do not require PowerShell. With LibreOffice already installed, use its executable (commonly `/Applications/LibreOffice.app/Contents/MacOS/soffice`, or `soffice` on PATH):

```sh
soffice --headless --convert-to pdf --outdir output/pdf output/report.docx
python scripts/render_pdf_review_pages.py --pdf output/pdf/report.pdf --out-dir output/review
```

Use a new output directory so a stale PDF cannot be mistaken for this export; inspect the exit status, fresh PDF, TOC and page numbers. This exports a PDF but does **not** establish that cached fields inside the delivered DOCX were updated. For a final editable Word/WPS document, update/save its fields in that application and validate there. A LibreOffice-rendered PDF proves only LibreOffice appearance. Windows Word uses `update_word_fields.ps1`; do not run COM on macOS. A missing office application leaves DOCX field/layout finalization pending, while native PDF routes remain independent of Office.
