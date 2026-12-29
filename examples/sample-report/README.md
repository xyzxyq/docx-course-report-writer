# Sample Report Fixture

This project report explains interval overlap using an aligned timeline. Run `python examples/sample-report/booking.py` to verify the seven independent cases. The example uses fictional test inputs. Install python-docx and PyMuPDF for the DOCX build. [Editable PPTX](assets/intervals.pptx) is the source for the [inserted vector PDF](assets/intervals.pdf). The [initial design](assets/intervals-reference.tex) can be rendered independently with `xelatex intervals-reference.tex`. Export an edited slide as a single-page PDF before rebuilding the DOCX. Compare the actual rendered page at insertion size.

## Build

From the repository root:

```powershell
New-Item -ItemType Directory -Force output

python scripts\build_report.py `
  --draft examples\sample-report\report-draft.md `
  --output output\sample-report.docx `
  --root examples\sample-report
```

This uses `skill-assets/default-course-report-template.docx` when no `--template` is provided. Pass `--template path\to\user-template.docx` to use a user-supplied template, or `--no-default-template` only when intentionally building from a blank document.

## Check

```powershell
python scripts\qa_docx_report.py `
  --docx output\sample-report.docx `
  --require-toc `
  --min-images 1 `
  --min-tables 1 `
  --min-heading1 1 `
  --stale-term '100%' `
  --stale-term '100.0%' `
  --stale-term '100.00%' `
  --json
```

On Windows with Microsoft Word installed:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass `
  -File scripts\update_word_fields.ps1 `
  -DocxPath output\sample-report.docx `
  -ExportPdf `
  -PdfOutPath output\sample-report.pdf `
  -UseAsciiTemp
```

The sample uses only project evidence. Its bibliography is omitted. The empty `references.md` keeps older build commands working. Use `{{REFERENCES}}` and `--refs` together only for cited external works. The checked copy in `docs/` uses sample metadata and the LibreOffice preview workflow.

## Evidence checks

[The demonstration rubric](checks.json) allocates 800 Chinese characters across five criteria. These weights are for this example only. Run the planner, then check both built artifacts. The CSV contains the seven rows printed by the program. The sixth row is also checked against the discussion of a booking covering the entire reserved hour.

```sh
python scripts/qa_report.py examples/sample-report/checks.json
python scripts/qa_report.py examples/sample-report/checks.json docs/sample-report.docx
python scripts/qa_report.py examples/sample-report/checks.json docs/sample-report.pdf
```

A text match locates evidence. Inspect the reasoning and the actual rendered pages separately.

The embedded SVG and fallback PNG in the checked DOCX match a rebuild with PyMuPDF 2.3. Other versions may change bytes. PyMuPDF 1.25.2 produced different digests here even though page 3 of the exported PDF matched at 200 dpi. Compare the original drawing, embedded images and actual exported page before recording new `figures[].embedded` values in your own copy of the check record. Keep the repository baseline intact. See the [comparison](../../docs/verification-2026-12-29.md).
