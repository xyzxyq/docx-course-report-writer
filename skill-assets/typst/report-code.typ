// Apply only to block code. The caller supplies its current heading and CJK fonts.
#let code-count = counter("report-code")
#let report-code(body, title: none, language: none, cjk: "Songti SC") = {
  let label = if language != none { language } else { body.lang }
  let lines = body.text.replace("\r\n", "\n").replace("\t", "    ").split("\n")
  let mono = ("DejaVu Sans Mono", cjk)
  show raw: set text(size: 9.5pt, font: mono)
  code-count.step()
  set par(first-line-indent: 0pt, justify: false, spacing: 0pt, leading: 4pt)
  block(width: 100%, sticky: true, above: 9pt, below: 4pt)[
    #strong[代码 #context [#counter(heading).get().first().#code-count.display()]]
    #if title != none { h(0.6em); title }
    #h(1fr)
    #if label != none { text(size: 9pt, fill: luma(76), label) }
  ]
  block(width: 100%, breakable: true, fill: luma(250),
    stroke: (top: 0.75pt + luma(50), bottom: 0.5pt + luma(100)),
    inset: (y: 5pt), above: 0pt, below: 8pt,
    grid(
      columns: (9mm, 1fr), inset: (x: 3mm, y: 1.8pt),
      align: (right + top, left + top),
      grid.vline(x: 1, stroke: .45pt + luma(198)),
      ..lines.enumerate().map(((i, s)) => (
        text(size: 8pt, fill: luma(100), str(i + 1)),
        text(size: 9.5pt, font: mono, fill: luma(22),
          if s == "" { h(1pt) } else {
            // Break only for display. Keep source lines and copied text free of hidden marks.
            layout(size => {
              let token(s) = raw(s, block: false, lang: none)
              let cells = s.clusters()
              let rows = ()
              let start = 0
              while start < cells.len() {
                let end = calc.min(start + 120, cells.len())
                let lo = start + 1
                while lo < end {
                  let mid = calc.ceil((lo + end) / 2)
                  if measure(token(cells.slice(start, mid).join())).width <= size.width {
                    lo = mid
                  } else { end = mid - 1 }
                }
                rows.push(token(cells.slice(start, lo).join()))
                start = lo
              }
              rows.join(linebreak())
            })
          }),
      )).flatten()
    )
  )
}
