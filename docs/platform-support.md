# Platform Support Matrix

Updated 2026-12-30. Generation, compilation and office finalization are separate capabilities. See the [four-stage verification](verification-2026-12-29.md) and [earlier template checks](verification-2026-12-18.md) for commands and limits.

| Platform | DOCX | LaTeX PDF | Typst PDF |
|---|---|---|---|
| macOS (tested host) | Python packaging passed. LibreOffice verified built-in contents previews and preserved comments in a separate DOCX/PDF revision. Update fields and save in Word/WPS for final delivery. | Built-in six-page template compiled and source snapshot rebuilt; PDF reviewed | Built-in six-page template compiled and source snapshot rebuilt; PDF reviewed |
| Windows 10 x64 | Four-page sample exported via LibreOffice, Word COM and WPS Writer in separate trials. Chrome review and final delivery exercised. | Six-page XeLaTeX template via TinyTeX 2026 and Yinshui | Six-page Typst 0.15.1 template with SimSun and SimHei |
| Linux/WSL | Python route exists; no execution evidence in this update | Not run in this update | Not run in this update |

## Windows PowerShell

Run the following commands from the skill root. The installer searches for Python 3.10+ including the Codex runtime and skips Store placeholders. Use `-PythonPath` for a specific interpreter. Follow [the installation guide](../INSTALL.md). The helper installs Python packages in a private environment, tests selected formats, adds missing portable compilers and checks the actual PDF. System-wide LibreOffice via WinGet requires explicit `-AllowSystemInstall`.

```powershell
.\scripts\windows_env.ps1 -Install -Format all
python scripts/check_environment.py --format docx --verify --json
```

Run `.\scripts\windows_env.ps1` in each new terminal, or supply `-Venv` with a different environment directory. The helper sets process-local environment variables only. Existing tool installations on PATH are supported. Optional portable tools under the virtual environment use `typst\typst.exe` (or a pre-existing `Scripts\typst.exe`), `LibreOffice\program\soffice.com` and `tex\TinyTeX\bin\windows`. The DOCX converter also checks standard LibreOffice installations in Program Files.

On Windows 10 build 19045 with Python 3.12, LibreOffice 26.8.4.1 and Chrome, `tests/setup_browser.cjs` exercised local attachments, page insertion from four to seven pages and recovery after a lost finish receipt. `tests/live_review_browser.cjs` completed four revision rounds in one tab and compared both delivered files with v5. The tests use existing sample material. Word COM also exported four pages in a clean environment without LibreOffice on PATH. A later test with both suites installed found the per-user Word COM registration pointing at WPS. The router skipped that registration, exported four pages using KWPS.Application, and refused a Word-only request. No registry settings were changed. A fresh environment with a Chinese path exported all three fixtures. With system fonts hidden from Typst, the private Noto fallback also passed. See [Windows recovery](../references/windows-runtime.md).

## Local browser review

On macOS, the three editable formats were exported to PDF and exercised in Chrome through revision and final delivery. DOCX export uses LibreOffice. LaTeX and Typst package local compiler inputs in a ZIP and deliver the reviewed PDF separately. The browser uses the bundled assets and a loopback service. The current agent must remain available for revisions. [Setup and recovery](../references/live-review.md)

- PowerShell/COM applies only to Windows; Python generation and native PDF compilation do not require it.
- Check the [font choices and rebuild options](../references/native-templates.md) on the target host. LaTeX prefers Fandol and supports Yinshui. Typst uses the Windows font selection when the router supplies `--input duedone-platform=windows`.
- A detected executable/import is not proof of a completed report. `check_environment.py` reports capabilities, not QA verdicts.
- LibreOffice rendering does not prove Word/WPS appearance and may leave TOC fields stale. Inspect and update in the target office application before claiming finalization.
- The native templates adapt the default DOCX structure and normalized styling. Arbitrary school DOCX templates are not converted losslessly.

PDF/SVG figure insertion was additionally exercised on macOS with PyMuPDF 2.0 and LibreOfficeDev 26.8.0.0.alpha0. Both PDF-input and SVG-input DOCX exports retained vector paths with zero raster instances in the one-page Transformer example. This sample has no TOC and does not settle the earlier field-update limitation. Microsoft Word/WPS and Windows exports remain unverified; clients may use the embedded PNG fallback. See the [actual run and artifacts](verification-2026-10-23.md#transformer-vector-figure-end-to-end-run).

[Commands and limits](../references/output-formats.md) · [Template mapping](../references/native-templates.md) · [Earlier September review](review-and-repair-2026-09-11.md)
