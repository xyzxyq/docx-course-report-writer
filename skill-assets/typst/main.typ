// Copy this folder and replace metadata/body/references before delivery.
// Use `typst fonts` to check the chosen CJK family; record any substitution.
// When compiling directly on Windows, pass --input duedone-platform=windows.
#let windows = sys.inputs.at("duedone-platform", default: "") == "windows"
#let cjk-font = sys.inputs.at("duedone-body", default: if windows { "SimSun" } else { "Songti SC" })
#let heading-font = sys.inputs.at("duedone-heading", default: if windows { "SimHei" } else { "Heiti SC" })
#let latin-font = sys.inputs.at("duedone-latin", default: "Times New Roman")
#let school-logo = none // Or a verified local path such as "assets/school-logo.png".
#let course = "课程名称"
#let title = "报告题目"
#let college = "学院系别"
#let major = "专业名称"
#let student = "学生姓名"
#let student-id = "学生学号"
#let teacher = "任课教师"
#let date = "提交日期"

#set document(title: title, author: student)
#set page(paper: "a4", margin: 25.4mm, numbering: none)
#set text(font: (latin-font, cjk-font), size: 10.5pt, lang: "zh", top-edge: 0.88em, bottom-edge: -0.12em)
#set par(first-line-indent: (amount: 2em, all: true), leading: 6.5pt, spacing: 12.5pt, justify: true)
#set heading(numbering: (..nums) => {
  let ns = nums.pos()
  if ns.len() == 1 { numbering("第一章", ns.first()) }
  else { ns.map(str).join(".") }
})
#show heading: set block(above: 24pt, below: 12pt)
#show heading: set text(font: (heading-font, cjk-font), weight: "bold")
#show heading.where(level: 1): it => {
  pagebreak(weak: true)
  align(center, text(size: 16pt, it))
}
#show heading.where(level: 2): set text(size: 14pt)
#show heading.where(level: 3): set text(size: 12pt)
#set math.equation(numbering: "(1)")
#set figure.caption(position: bottom)
#show figure.where(kind: table): set figure.caption(position: top)
#set table(stroke: 0.5pt + black, fill: none, inset: (x: 6pt, y: 5pt))
#let report-table(columns: auto, header, ..cells) = table(
  columns: columns, stroke: none, align: center + horizon,
  table.hline(stroke: 1.5pt + black),
  table.header(..header.map(item => strong(item))),
  table.hline(stroke: 0.75pt + black),
  ..cells.pos(),
  table.hline(stroke: 1.5pt + black),
)
#set figure(numbering: n => context {
  numbering("1.1", counter(heading).get().first(), n)
})
// Resolve chapter numbers at the target, including references from later chapters.
#show ref: it => context {
  let el = it.element
  if el != none and el.func() == figure and it.form == "normal" {
    let prefix = if it.supplement == auto { el.supplement }
      else if type(it.supplement) == function { it.supplement(el) }
      else { it.supplement }
    link(el.location(), [#prefix #numbering("1.1", counter(heading).at(el.location()).first(), counter(figure.where(kind: el.kind)).at(el.location()).first())])
  } else { it }
}
#import "report-code.typ": report-code, code-count
// Reset figure and table counters only at numbered body chapters.
#show heading.where(level: 1): it => {
  if it.numbering != none {
    counter(figure.where(kind: image)).update(0)
    counter(figure.where(kind: table)).update(0)
    code-count.update(0)
  }
  it
}

#show raw.where(block: true): it => report-code(it, cjk: cjk-font)

// Keep the title outside the metadata grid. Use a newline for an intentional break.
#align(center)[
  #set par(first-line-indent: 0pt, justify: false, spacing: 0pt, leading: 8pt)
  #if school-logo == none {
    v(25mm)
  } else {
    image(school-logo, width: 60mm, height: 20mm, fit: "contain")
    v(6mm)
  }
  #text(font: heading-font, size: 26pt, weight: "bold")[《#course》]
  #v(9mm)
  #text(font: heading-font, size: 18pt)[课程报告]
  #v(16mm)
  #text(font: heading-font, size: 16pt, if title.contains("\n") {
    title
  } else {
    title.replace("——", "\n——", count: 1)
  })
  #v(10mm)
  #v(1fr)
  #set text(size: 13pt)
  #set par(leading: 6pt)
  #grid(
    columns: (24mm, 94mm),
    row-gutter: 6mm,
    align: (left + horizon, center + horizon),
    ..(("学院系别", college), ("专业名称", major), ("学生姓名", student),
       ("学生学号", student-id), ("任课教师", teacher)).map(row => (
      row.first(),
      block(width: 100%, inset: (bottom: 1.5mm), stroke: (bottom: 0.45pt))[#row.last()],
    )).flatten()
  )
  #v(1fr)
  #text(size: 12pt)[#date]
  #v(12mm)
]
#pagebreak()
#[
  #set par(first-line-indent: 0pt, spacing: 6pt)
  #show outline.entry.where(level: 1): set text(weight: "bold")
  #outline(title: [目 录], depth: 3)
]
#pagebreak()
#set page(numbering: "1", number-align: center)
#counter(page).update(1)

= 研究目的
本文为课程报告模板示例。正式报告应说明研究问题、任务要求和评价标准，所有结果须有可核验的来源。
== 任务与范围
围绕课程要求组织正文，区分已观察结果、解释和待验证假设。在线技术文档可作为工具使用说明的来源@typst-docs。

= 方法与结果
== 方法说明
公式示例：
$ macron(x) = 1/n sum_(i=1)^n x_i $ <eq-mean>
@eq-mean 给出算术平均值。@fig-mean 用两组示例数据说明，平均值相同时，观测值的分布仍可能不同。

// Demonstration values only. Replace the entire figure with verified report content.
#figure(
  block(width: 134mm, height: 40mm, {
    set text(size: 10pt)
    let at(x, y, body) = place(top + left, dx: x * 1mm, dy: y * 1mm, body)
    at(0, 9.5, [甲组])
    at(0, 21.5, [乙组])
    at(54, 1, block(width: 40mm, align(center, [均值 $= 5$])))
    at(74, 7, line(end: (0mm, 26mm), stroke: (thickness: 0.5pt, dash: "dashed")))
    at(22, 33, line(length: 104mm, stroke: 0.5pt))
    for i in range(9) {
      let x = 22 + 13 * i
      at(x, 32, line(end: (0mm, 2mm), stroke: 0.5pt))
      at(x - 3, 35, block(width: 6mm, align(center, str(i + 1))))
      if i in (3, 4, 5) { at(x - 1.25, 10.25, circle(radius: 1.25mm, fill: black)) }
      if i in (0, 4, 8) { at(x - 1.25, 22.25, circle(radius: 1.25mm, fill: black)) }
    }
  }),
  kind: image, supplement: [图], caption: [相同均值下两组示例数据的分布],
) <fig-mean>
甲组为 4、5、6，乙组为 1、5、9。两组均值都为 5，乙组的极差为 8，是甲组的四倍。
#figure(
  report-table(columns: (30%, 52%), ([项目], [记录要求]),
    [输入], [保留数据来源], [输出], [保存实际结果],
  ),
  supplement: [表], caption: [证据记录要求],
) <tab-evidence>

= 讨论与结论
以下代码计算每组观测的极差，供核对前文的比较结果。
#report-code(title: [计算样本极差], language: "Python", cjk: cjk-font,
  ```python
  def spread(values):
      if not values:
          raise ValueError("样本不能为空")
      return max(values) - min(values)
  ```
)
结合实际结果说明限制，避免将模板示例作为实验结论。@tab-evidence 仅展示记录结构。

#pagebreak()
#show bibliography: set text(size: 10pt)
#show bibliography: set par(leading: 4pt, spacing: 10pt)
#bibliography("references.bib", title: [参考文献], style: "gb-7714-2015-numeric")
