# 按教师批注修订一段话

[带批注的原稿](draft.docx) · [修订稿](revised.docx) · [含批注 PDF](revised.pdf) · [修改记录](edits.json) · [原始测试](../sample-report/booking.py)

这是一个虚构的改稿练习。两份 Word 均来自[会议室预约算例](../sample-report/README.md)，批注由示例教师署名。第 2.2 节需要用表 2.1 第六组解释端点判断为何失效。不需要改封面、重跑实验或重写其他章节。

> 请用第六组解释为什么只检查端点会漏判，并说明差异。

**原稿**

![原稿笼统断言方法有效](../../docs/previews/feedback-draft.png)

**修订稿**

![修订稿用覆盖整个时间段的反例解释端点判定失效](../../docs/previews/feedback-revised.png)

申请时间为 09:30 至 11:30，两个端点都在原时段 10:00 至 11:00 之外，实际覆盖了全部 60 分钟。这里足以否定仅检查申请端点的规则，无法据此推断系统正确处理并发写入。

## 在仓库根目录复现

使用 [README 的 Python 依赖](../../README.md#verification)。先列出批注，核对它指向的原句和数据。最后一条命令有意检查问题稿，应返回非零状态，提示第 2.2 节缺少反例分析和数值依据。

```sh
python scripts/revise_docx.py examples/feedback/draft.docx --list-comments
python scripts/qa_report.py examples/sample-report/checks.json examples/feedback/draft.docx
```

修改内容已经写入 `edits.json`，执行时只应用这一次替换。使用新的输出路径。预期修改从零编号的第 33 号段落，关联批注 0，五项证据均能定位，七行表格和一条数值核对通过。

```sh
python scripts/revise_docx.py examples/feedback/draft.docx --intake examples/feedback/edits.json --output output/revised.docx
python scripts/qa_report.py examples/sample-report/checks.json output/revised.docx
python -m unittest discover -s tests -p test_revision.py -v
```

测试逐个对照 DOCX 包部件与正文段落。只有 `word/document.xml` 的目标段落变化，表格、媒体和批注内容保留。脚本不关闭批注、不生成 Word 修订标记。关联上批注后还要读原意见，确认修改解决了实际问题。

## 可选导出

如果接收者也需要看到批注，可用 LibreOffice 的 `ExportNotes` 选项。确认输出目录未有同名文件，导出后在 PDF 阅读器的批注面板核对第 4 页。公开或提交前先检查批注里的姓名和其他信息。

```sh
soffice --headless --convert-to 'pdf:writer_pdf_Export:{"ExportNotes":{"type":"boolean","value":"true"}}' --outdir output/pdf output/revised.docx
python scripts/qa_report.py examples/sample-report/checks.json output/pdf/revised.pdf
```

[修订边界和图文复查](../../references/revision.md) · [本轮实测](../../docs/verification-2026-12-29.md)

## English

Download the annotated draft and ask Codex to address the comment in section 2.2 only. The first evidence check intentionally fails. The edit record replaces one paragraph with a counterexample using the 60-minute overlap. The revised file passes the same checks. The supplied PDF keeps the original note on page four. The script preserves open comments and does not create Word tracked changes.
