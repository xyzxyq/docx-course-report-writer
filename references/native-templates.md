# Native report templates

Copy the entire `skill-assets/latex/` or `skill-assets/typst/` directory into the user's report workspace before editing. Replace metadata, instructional sample chapters and sample bibliography with verified report content. Keep the reusable originals unchanged. Existing user-native projects take precedence.

## Mapping from the built-in DOCX

The Word asset's A4 page is approximately 210 × 297 mm with four 25.4 mm margins. Its visible cover contains course, title, college, major, name, student ID, teacher and date. The native templates preserve those fields, a separate automatic TOC, chapter/section hierarchy, figure/table captions, references on a new page and body page 1 after unnumbered front matter. The empty logo placeholder is omitted; add only a supplied/authorized logo.

The legacy Word file has inconsistent style metadata: body style 11 pt/1.25 spacing, normal style 10.5 pt, and instructional text claiming 小四/1.5 spacing. Native body defaults use 10.5 pt, two-character indent and 16/14/12 pt headings. Typst explicitly targets a 17 pt body baseline gap, matching the measured reading rhythm of the LaTeX report; numeric spacing settings are not interchangeable between engines. They are a normalized adaptation, not an exact page-for-page conversion. Long titles/names and font substitutions require fresh page review. A strict school template overrides these defaults.

## Cover and tables

- Default hierarchy is 26 pt course name, 18 pt 课程报告, 16 pt standalone report title. The first Chinese subtitle separator `——` starts a line automatically unless the author already inserted a line break. For an awkward wrap, choose a semantic break (`\\` in LaTeX, `\n` inside the Typst string). Preserve actual names and student IDs in matching order. Recheck the rendered first page for long Latin identifiers and large groups. Use a separate member list when the assignment permits.
- For a [verified logo](intake-and-run-record.md#school-logo) use `\newcommand{\SchoolLogo}{assets/school-logo.png}` in place of the empty definition or set `#let school-logo = "assets/school-logo.png"`. The image fits within 60 × 20 mm. Leave it unset when unused. Do not use the repository logo as a university emblem.
- Put the table caption above the data, with a chapter number. Use black 1.5 pt top/bottom rules, 0.75 pt under the header, no fills. LaTeX uses `booktabs`, Typst uses the included `report-table` function. For a mandated full grid, use a black ruled tabular or plain Typst table. Keep figure captions below figures.
- Replace the illustrative dot plot, its caption and cross-references with figures grounded in the report. The [sample source](../skill-assets/latex/main.tex) contains a bibliography. When no external literature is cited or required remove sample citations, the bibliography block and its dedicated page break and TOC entry. Do the equivalent in Typst.

Keep `report-code.tex` or `report-code.typ` with the main file. See [editable code listings](code-blocks.md) for numbered blocks, file inclusion, wrapping and print checks.

## LaTeX

- Entry: `main.tex`; bibliography: `references.bib`.
- Requires latexmk, XeLaTeX, ctex, Fandol or Yinshui, gbt7714/BibTeX, geometry, caption, graphicx, booktabs, array, Latin Modern, amsmath, amssymb, fvextra, needspace, tcolorbox and hyperref. Check the host before installing packages.
- The template prefers Fandol and falls back to Yinshui with a compatible ctex package. Latin text uses Times New Roman when available, otherwise TeX Gyre Termes. Confirm the fonts and pagination after a change of platform.
- Change the `\Report...` metadata commands. Write native chapters/sections, `\label` / `\ref`, and `\cite{key}`. Use `\bibliographystyle{gbt7714-numerical}` once; that style selects superscript numeric citations. Avoid the obsolete `super` package option, which also inserts a bibliography-style command.
- latexmk handles internal passes for TOC/BibTeX/reference convergence. These are compiler passes, not extra agent review rounds. Do not manually invoke repeated identical builds after convergence.

When a Chinese TikZ node fails at `xeCJK_boundary`, test `align=center` with `minimum width` and explicit line breaks. For `Misplaced \noalign` at a booktabs rule, inline the data rows or move the rule into the same input file and verify row terminators. The template loads `amssymb` for `\varnothing`.

## Typst

For a conversion, map each confirmed caption number to a real label in the new document. When preparing regular prose in Python, use `from report_crossrefs import typst_refs` with `scripts` on the module path, then `typst_refs("如图 1 所示", {"图1": "fig-method"})` for an existing `<fig-method>`. Leave captions, code, existing markup, angles such as “样图 270°” and unmapped numbers alone. Escape literal Typst text separately and check unresolved references after compilation.

- Entry: `main.typ`; bibliography: `references.bib`.
- Check available families with `typst fonts`. The router passes `--input duedone-platform=windows` on Windows so the built-in template selects SimSun and SimHei. Pass this option when rebuilding directly with the Typst CLI on Windows. Other hosts default to Songti SC and Heiti SC. Set the three font variables explicitly if the CJK faces or Times New Roman are unavailable.
- Readability defaults: 10.5 pt body, explicit text edges totaling 1 em plus 6.5 pt leading (17 pt baseline gap), 12.5 pt paragraph spacing, and heading block spacing of 24 pt above / 12 pt below. Bibliography uses 10 pt text with 4 pt leading and 10 pt paragraph spacing. Typst's [leading](https://typst.app/docs/reference/model/par/#parameters-leading) is the gap between text frames, not a line-spacing multiplier. Check actual PDF line distances and title/paragraph separation; fewer pages or absence of clipping does not establish readable density.
- Edit cover variables; use native headings, `@label` and `@bibliography-key`. The built-in `gb-7714-2015-numeric` CSL style provides the citation/bibliography format. Confirm actual typography against the assignment. See the [official bibliography documentation](https://typst.app/docs/reference/model/bibliography/).
- Figure/table counters reset per chapter. Cross-chapter references resolve the heading counter at the target location using the [counter location API](https://typst.app/docs/reference/introspection/counter/), so a table in chapter 2 remains table 2.1 when cited from chapter 3.

## Build and review

Use the commands in output-formats.md with the copied project's root. Deliver PDF plus source snapshot, cited bibliography if applicable and assets. Review compiler output and rendered pages for missing fonts, unresolved labels, cover spillover and citation placement. The included sample is for template validation only; it is not a completed student report or experimental evidence.
