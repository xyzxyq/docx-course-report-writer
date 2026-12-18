# 正文代码块

展示读者需要核查的最小完整逻辑，例如边界判定、目标函数或异常处理。先用一句话引出代码编号和问题，之后解释关键分支和至少一个输入结果。优先从实际运行的短源文件引用。伪代码标明身份，未运行时不宣称验证通过。不要展示密钥、用户名、绝对路径或无关上下文。

## 内置格式

题行在上，左侧为章内独立编号及短标题，右侧为语言。正文约 9.5 pt 等宽字配中文回退字体，浅灰底、深色细横线、浅灰行号分隔线。禁止用截图、深色终端面板或大面积彩色高亮。行号对应源行，含空行。过长语句优先在语法允许处合理折行，视觉续行不增加行号。学校指定格式优先。

### LaTeX

保留 `report-code.tex`。使用 `fvextra`、`needspace`、`tcolorbox`，不需要 shell escape。文件引用和内联写法任选其一。可选标签直接传给环境或命令，避免引用到章号。

```tex
代码\,\ref{code:distance}计算点到线段的距离。
\ReportCodeFile[code:distance]{点到线段的最小距离}{Python}{projection.py}

\begin{ReportCode}[code:margin]{判断通行条件}{Python}
def traversable(gap, radius):
    return gap - radius > 1e-9
\end{ReportCode}
```

按相对路径提供所有被引源文件。长文件提取与原文一致的函数片段，核对缩进和行号。在 [LaTeX 示例](../examples/robot-path-report/latex/main.tex)中，代码 2.1 直接引用算例执行的模块。

### DOCX

`build_report.py` 支持独立行的 `代码题：`，紧接带语言的围栏。每行由行号和代码两格构成，短块尽量同页，长块按行分页。布局表不计入数据表数量。省略题名和语言时保留编号。行内代码与正文分开处理。

````markdown
代码题：判断通行条件
```python
def traversable(gap, radius):
    return gap - radius > 1e-9
```
````

### Typst

保留 `report-code.typ` 和模板的导入、按章重置规则。普通块级围栏自动排版，需要题名时使用下列函数。优先选本机可用的中英文等宽字体，缺字时检查 `mono` 和 `cjk-font`。

````typ
#report-code(title: [判断通行条件], language: "Python", cjk: cjk-font,
  ```python
  def traversable(gap, radius):
      return gap - radius > 1e-9
  ```
)
````

## 验收

导出后查看题行、首尾、缩进、空行、引号、下划线、中文注释、长标识符和跨页处。核对最长一行的尾部与运行源文件一致。标题不得孤悬，续页不从 1 重新编号。可提取到字符仍可能看不见，实际查看行号和语言名。行号引用要在最终版复核。源码保留可直接运行的原始文本。
